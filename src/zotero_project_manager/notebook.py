"""Upload exported attachments through the personal Gemini Notebook REST API."""

from __future__ import annotations

import hashlib
import http.client
import json
import mimetypes
import os
import re
import shutil
import subprocess
import sys
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO
from urllib.parse import urlencode

from .manifest import load_workspace_manifest, safe_manifest_destination

MAX_BYTES = 200 * 1024 * 1024
NOTEBOOK_NAME = re.compile(r"notebooks/[a-zA-Z0-9_-]+")
FILE_TYPES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    ".odt": "application/vnd.oasis.opendocument.text",
    ".epub": "application/epub+zip",
    ".rtf": "application/rtf",
    ".hwp": "application/x-hwp",
    ".hwpx": "application/hwp+zip",
    ".csv": "text/csv",
    ".txt": "text/plain",
    ".md": "text/markdown",
    ".markdown": "text/markdown",
    ".3gp": "video/3gpp",
    ".3g2": "video/3gpp2",
}


class NotebookError(Exception):
    """An upload could not be completed."""


class _RateLimited(NotebookError):
    def __init__(self, message: str, delay: float) -> None:
        super().__init__(message)
        self.delay = delay


@dataclass(frozen=True)
class Attachment:
    relative: str
    mime: str


def attachments(workspace: Path, report: Callable[[str], None]) -> Iterator[Attachment]:
    """Select active, supported manifest attachments from either exporter."""

    manifest = load_workspace_manifest(workspace)
    if manifest is None:
        raise NotebookError(f"Expected an exported ZPM workspace at {workspace}")
    seen = set()
    for item in manifest.items:
        relative = item.destination_path
        if item.state != "active" or relative in seen:
            continue
        seen.add(relative)
        path = safe_manifest_destination(workspace, relative)
        if path is None or any(p.startswith(".") for p in Path(relative).parts):
            raise NotebookError(f"Unsafe attachment path in manifest: {relative}")
        mime = FILE_TYPES.get(path.suffix.lower())
        if not mime:
            guessed, encoding = mimetypes.guess_type(path.name)
            mime = guessed if not encoding else None
        if not mime or (
            mime not in FILE_TYPES.values()
            and not mime.startswith(("audio/", "image/"))
        ):
            report(f"Skipped {relative} (unsupported file type)")
        elif not path.is_file():
            report(f"Skipped {relative} (missing file)")
        elif path.stat().st_size > MAX_BYTES:
            report(f"Skipped {relative} (over 200 MiB)")
        else:
            yield Attachment(relative, mime)


class NotebookClient:
    """Send authenticated requests to Google's fixed Notebook API host."""

    def __init__(self, project: str) -> None:
        self.project = project
        self.token = ""
        self.refresh_at = 0.0
        self.next_upload = 0.0

    def _access_token(self) -> str:
        if not self.token or time.monotonic() >= self.refresh_at:
            gcloud = shutil.which("gcloud")
            if not gcloud and sys.platform == "darwin":
                # Finder-launched Zotero often inherits only the system PATH.
                directories = ["/opt/homebrew/bin", "/usr/local/bin",
                               str(Path.home() / "google-cloud-sdk/bin")]
                gcloud = shutil.which("gcloud", path=os.pathsep.join(directories))
            if not gcloud:
                raise NotebookError(
                    "Install the Google Cloud CLI and authenticate with the notebook scope."
                )
            result = subprocess.run(
                [
                    gcloud,
                    "auth",
                    "application-default",
                    "print-access-token",
                    "--quiet",
                ],
                check=False,
                capture_output=True,
                text=True,
                timeout=60,
            )
            if result.returncode or not result.stdout.strip():
                raise NotebookError(
                    "Could not obtain a gcloud ADC token. See the README authentication steps."
                )
            self.token = result.stdout.strip()
            self.refresh_at = time.monotonic() + 45 * 60
        return self.token

    def request(
        self,
        method: str,
        path: str,
        body: bytes | BinaryIO | None = None,
        mime: str = "application/json",
        size: int | None = None,
    ) -> dict:
        """Issue one request and surface the API error message on failure."""

        headers = {
            "Authorization": f"Bearer {self._access_token()}",
            "x-goog-user-project": self.project,
            "Content-Type": mime,
        }
        if size is not None:
            headers["Content-Length"] = str(size)
        conn = http.client.HTTPSConnection("notebook.googleapis.com", timeout=120)
        try:
            conn.request(method, path, body, headers)
            response = conn.getresponse()
            raw = response.read()
        finally:
            conn.close()
        try:
            data = json.loads(raw)
        except (ValueError, UnicodeError) as exc:
            raise NotebookError(
                f"Unexpected response from Google (HTTP {response.status})."
            ) from exc
        if not isinstance(data, dict):
            raise NotebookError(
                f"Unexpected response from Google (HTTP {response.status})."
            )
        if response.status >= 300:
            error = data.get("error", {})
            message = f"Google HTTP {response.status}: {error.get('message') or response.reason}"
            if response.status == 429:
                for detail in error.get("details", []):
                    match = re.fullmatch(
                        r"([0-9]+(?:\.[0-9]+)?)s", detail.get("retryDelay", "")
                    )
                    if match:
                        raise _RateLimited(
                            f"{message} (retry after {match[0]})", float(match[1])
                        )
            raise NotebookError(message)
        return data

    def create(self, title: str) -> str:
        """Create a notebook and return its reusable resource name."""

        result = self.request(
            "POST", "/v1/notebooks", json.dumps({"displayName": title}).encode()
        )
        name = result.get("name", "")
        if not NOTEBOOK_NAME.fullmatch(name):
            raise NotebookError("Google returned an unexpected notebook name.")
        return name

    def _list(self, path: str, field: str, **params: str) -> Iterator[dict]:
        query = {"pageSize": "100", **params}
        while True:
            page = self.request("GET", f"{path}?{urlencode(query)}")
            yield from page.get(field, [])
            if not page.get("nextPageToken"):
                return
            query["pageToken"] = page["nextPageToken"]

    def for_folder(self, title: str) -> str:
        """Reuse the unique owned notebook with the export folder's exact name."""
        notebooks = self._list("/v1/notebooks", "notebooks", filter="notebook.is_owner = true")
        matches = [item["name"] for item in notebooks if item.get("displayName") == title]
        if not matches:
            return self.create(title)
        if len(matches) > 1:
            raise NotebookError(
                f'Multiple notebooks are named "{title}". Rename the duplicates in Gemini '
                "or select a notebook explicitly with --notebook notebooks/ID."
            )
        if not NOTEBOOK_NAME.fullmatch(matches[0]):
            raise NotebookError("Google returned an unexpected notebook name.")
        return matches[0]

    def sources(self, notebook: str) -> dict[str, dict]:
        """Index all existing sources by their display names."""
        sources = self._list(f"/v1/{notebook}/sources", "sources")
        return {source["displayName"]: source for source in sources}

    def upload(
        self, notebook: str, name: str, handle: BinaryIO, mime: str, size: int
    ) -> dict:
        """Stream one attachment, pacing upload starts to the per-user limit."""

        query = urlencode({"uploadType": "media", "source.displayName": name})
        endpoint = f"/upload/v1/{notebook}/sources:upload?{query}"
        retries = 0
        while True:
            delay = self.next_upload - time.monotonic()
            if delay > 0:
                time.sleep(delay)
            self.next_upload = time.monotonic() + 3.1
            handle.seek(0)
            try:
                response = self.request("POST", endpoint, handle, mime, size)
            except _RateLimited as exc:
                if retries == 2 or exc.delay > 120:
                    raise
                retries += 1
                self.next_upload = max(self.next_upload, time.monotonic() + exc.delay)
                continue
            source = response.get("source")
            if not isinstance(source, dict):
                raise NotebookError(
                    "Google did not return the uploaded source. Check the destination notebook."
                )
            return source

    def wait_for_source(self, notebook: str, source: dict) -> None:
        """Wait for asynchronous ingestion, preserving accepted sources on timeout."""

        name = source.get("name", "")
        if not re.fullmatch(re.escape(notebook) + r"/sources/[a-zA-Z0-9_-]+", name):
            raise NotebookError("Google returned an unexpected source name.")
        deadline = time.monotonic() + 120
        while source.get("state") == "PROCESSING" and time.monotonic() < deadline:
            time.sleep(2)
            source = self.request("GET", f"/v1/{name}")
        if source.get("state") != "ACTIVE":
            raise NotebookError(
                f"{name} is {source.get('state', 'unknown')}. Check it in Gemini Notebook."
            )


def upload_workspace(
    workspace: Path,
    files: list[Attachment],
    client: NotebookClient,
    notebook: str,
    report: Callable[[str], None],
) -> None:
    """Resume by matching source names containing an attachment content fingerprint."""

    existing = client.sources(notebook)
    for item in files:
        path = safe_manifest_destination(workspace, item.relative)
        if path is None or not path.is_file():
            raise NotebookError(f"Attachment path changed: {item.relative}")
        with path.open("rb") as handle:
            size = os.fstat(handle.fileno()).st_size
            if size > MAX_BYTES:
                raise NotebookError(f"Attachment now exceeds 200 MiB: {item.relative}")
            digest = hashlib.file_digest(handle, "sha256").hexdigest()[:16]
            name = f"{item.relative[:480]} [{digest}]"
            source = existing.get(name)
            if source is None:
                report(f"Uploading {item.relative}")
                source = client.upload(notebook, name, handle, item.mime, size)
                existing[name] = source
            else:
                report(f"Already submitted {item.relative}")
        client.wait_for_source(notebook, source)
        report(f"Ready {item.relative}")
