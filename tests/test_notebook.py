import io
import json
from urllib.parse import parse_qs, urlsplit

import pytest
from typer.testing import CliRunner

from zotero_project_manager import notebook
from zotero_project_manager.cli import app
from zotero_project_manager.manifest import Manifest, ManifestEntry, write_manifest


def workspace_with(tmp_path, *names):
    workspace = tmp_path / "export"
    items = [
        ManifestEntry("root", "item", f"key{i}", "/unrelated", name, 0, 0)
        for i, name in enumerate(names)
    ]
    write_manifest(
        workspace / ".zpm/manifest.json",
        Manifest.create(collection_key="root", collection_name="Test", items=items),
    )
    return workspace


def test_export_to_upload_preview(tmp_path, zotero_fixture, monkeypatch):
    runner = CliRunner()
    result = runner.invoke(
        app,
        [
            "export",
            "My-AI",
            "--output",
            str(tmp_path),
            "--database",
            str(zotero_fixture.database),
            "--annotations",
        ],
    )
    assert result.exit_code == 0, result.output
    workspace = tmp_path / "My-AI"
    (workspace / "private.pdf").write_bytes(b"unmanaged")
    monkeypatch.setattr(
        notebook.NotebookClient, "_access_token", lambda _: pytest.fail("network")
    )
    result = runner.invoke(app, ["notebook-upload", str(workspace), "--dry-run"])
    assert result.exit_code == 0, result.output
    assert "2 eligible attachment(s)" in result.output
    assert "Books/" in result.output and ".pdf" in result.output
    assert all(name not in result.output for name in ["private.pdf", ".zpm", ".md"])


@pytest.mark.parametrize("name", ["../secret.pdf", ".zpm/report.pdf"])
def test_unsafe_manifest_rejected(tmp_path, name):
    workspace = workspace_with(tmp_path, name)
    with pytest.raises(notebook.NotebookError, match="Unsafe"):
        list(notebook.attachments(workspace, print))


def test_upload_filters(tmp_path, monkeypatch):
    workspace = workspace_with(tmp_path, "missing.pdf", "app.exe", "large.PDF", "ok.md")
    (workspace / "large.PDF").write_bytes(b"12345")
    (workspace / "ok.md").write_bytes(b"123")
    monkeypatch.setattr(notebook, "MAX_BYTES", 4)
    messages = []
    assert list(notebook.attachments(workspace, messages.append)) == [
        notebook.Attachment("ok.md", "text/markdown")
    ]
    assert len(messages) == 3


def test_create_upload_poll_and_resume(tmp_path, monkeypatch):
    workspace = workspace_with(tmp_path, "A & B.pdf")
    (workspace / "A & B.pdf").write_bytes(b"%PDF-test")
    monkeypatch.setattr(
        notebook.NotebookClient, "_access_token", lambda _: "test-token"
    )
    monkeypatch.setattr(notebook.time, "sleep", lambda _: None)
    remote = {}
    writes = []

    class Connection:
        def __init__(self, host, timeout):
            assert host == "notebook.googleapis.com"

        def request(self, method, path, body, headers):
            assert headers["Authorization"] == "Bearer test-token"
            assert headers["x-goog-user-project"] == "my-project"
            path, query = urlsplit(path).path, parse_qs(urlsplit(path).query)
            if method == "POST":
                writes.append(path)
            if path == "/v1/notebooks":
                assert json.loads(body)["displayName"] == "My papers"
                self.data = {"name": "notebooks/test"}
            elif path == "/v1/notebooks/test/sources":
                if remote and "pageToken" not in query:
                    self.data = {"nextPageToken": "a+b"}
                else:
                    self.data = {"sources": list(remote.values())}
            elif path == "/upload/v1/notebooks/test/sources:upload":
                assert query["uploadType"] == ["media"]
                assert headers["Content-Type"] == "application/pdf"
                assert int(headers["Content-Length"]) == len(b"%PDF-test")
                assert body.read() == b"%PDF-test"
                name = query["source.displayName"][0]
                assert name.startswith("A & B.pdf [")
                remote[name] = {
                    "displayName": name,
                    "name": "notebooks/test/sources/1",
                    "state": "PROCESSING",
                }
                self.data = {"source": remote[name]}
            else:
                assert method == "GET" and path == "/v1/notebooks/test/sources/1"
                self.data = next(iter(remote.values()))
                self.data["state"] = "ACTIVE"

        def getresponse(self):
            response = io.BytesIO(json.dumps(self.data).encode())
            response.status = 200
            return response

        def close(self):
            pass

    monkeypatch.setattr(notebook.http.client, "HTTPSConnection", Connection)
    args = ["notebook-upload", str(workspace), "--project", "my-project"]
    first = CliRunner().invoke(app, [*args, "--create", "My papers"])
    assert first.exit_code == 0, first.exception
    assert "--notebook notebooks/test" in first.output
    resumed = CliRunner().invoke(app, [*args, "--notebook", "notebooks/test"])
    assert resumed.exit_code == 0, resumed.exception
    assert "Already submitted" in resumed.output
    assert writes == ["/v1/notebooks", "/upload/v1/notebooks/test/sources:upload"]


def test_failed_ingestion_is_reported():
    client = notebook.NotebookClient("project")
    with pytest.raises(notebook.NotebookError, match="FAILED"):
        client.wait_for_source(
            "notebooks/test", {"name": "notebooks/test/sources/1", "state": "FAILED"}
        )


def test_upload_rewinds_stream_after_rate_limit(monkeypatch):
    client = notebook.NotebookClient("project")
    attempts = []
    delays = []

    def request(method, path, handle, mime, size):
        attempts.append(handle.read())
        if len(attempts) == 1:
            raise notebook._RateLimited("rate limited", 12)
        return {"source": {"state": "PROCESSING"}}

    monkeypatch.setattr(client, "request", request)
    monkeypatch.setattr(notebook.time, "monotonic", lambda: 100)
    monkeypatch.setattr(notebook.time, "sleep", delays.append)
    client.upload("notebooks/test", "paper", io.BytesIO(b"test"), "application/pdf", 4)
    assert attempts == [b"test", b"test"]
    assert delays == [12]


def test_folder_destination_create_and_reuse_across_pages(tmp_path, monkeypatch):
    workspace = workspace_with(tmp_path, "one.pdf")
    (workspace / "one.pdf").write_bytes(b"%PDF")
    owned = []
    destinations = []

    def request(self, method, path, body=None):
        url = urlsplit(path)
        assert url.path == "/v1/notebooks"
        if method == "POST":
            assert json.loads(body) == {"displayName": workspace.name}
            result = {"displayName": workspace.name, "name": "notebooks/folder"}
            owned.append(result)
            return result
        query = parse_qs(url.query)
        assert query["filter"] == ["notebook.is_owner = true"]
        if query.get("pageToken") == ["next+page"]:
            return {"notebooks": owned}
        return {"notebooks": [{"name": "notebooks/other", "displayName": "Test"}],
                "nextPageToken": "next+page"}

    monkeypatch.setattr(notebook.NotebookClient, "request", request)
    monkeypatch.setattr("zotero_project_manager.cli.upload_workspace",
                        lambda ws, files, client, dest, report: destinations.append(dest))
    args = ["notebook-upload", "--project", "project", "--", str(workspace)]
    for _ in range(2):
        result = CliRunner().invoke(app, args)
        assert result.exit_code == 0, result.output
        assert f"Gemini Notebook: {workspace.name}" in result.output
    assert len(owned) == 1
    assert destinations == ["notebooks/folder", "notebooks/folder"]
    owned.append({"displayName": workspace.name, "name": "notebooks/duplicate"})
    result = CliRunner().invoke(app, args)
    assert result.exit_code == 1
    assert "Multiple notebooks" in result.output
    assert len(destinations) == 2
