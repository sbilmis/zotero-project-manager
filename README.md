# Zotero Project Manager (ZPM)

Turn a Zotero collection into a folder of PDFs on your computer. ZPM copies your papers and keeps their subcollections together. You can also export your highlights and notes, or send the papers to a personal Gemini notebook.

## Export your first collection

For a local export, all you need is the Zotero plugin.

1. **Install the plugin.** Download the `.xpi` file under **Assets** in the [latest release](https://github.com/sbilmis/zotero-project-manager/releases/latest). In Zotero 9 or 10.0.x, choose **Tools → Plugins → gear → Install Plugin From File…** and select the file.
2. **Pick a collection.** In Zotero’s left sidebar, right-click a collection with downloaded PDFs and choose **ZPM → Export → Collection**.
3. **Choose where to save it.** For example, export a collection named *Reading list* to your *Documents* folder. Open `Documents/Reading list/` to find your PDFs. Repeat the export when you add papers.

**Want your highlights too?** Choose **Collection + Annotations** in the same menu. ZPM includes your annotations and child notes as Markdown files.

**Using Gemini Notebook?** Complete the one-time setup, then choose **ZPM → Export → Export to Gemini Notebook**. [Gemini setup](#upload-an-exported-collection-to-gemini-notebook) · [Share your notebook](docs/PLUGIN-QUICKSTART.md#share-a-gemini-notebook)

[Plugin guide](docs/PLUGIN-QUICKSTART.md) · [Copy links into your notes](docs/QUICKSTART.md) · [Release history](#release-history)

## Release history

| Release | Date | What changed |
| --- | --- | --- |
| [1.5.1](https://github.com/sbilmis/zotero-project-manager/releases/tag/v1.5.1) | Dec 4, 2026 | The Gemini upload popup gives long filenames more space and adjusts its height as they wrap. |
| [1.5.0](https://github.com/sbilmis/zotero-project-manager/releases/tag/v1.5.0) | Dec 4, 2026 | Export a collection to a personal Gemini notebook from Zotero or the CLI. Repeat exports reuse the folder’s notebook and skip files already uploaded. |
| [1.4.1](https://github.com/sbilmis/zotero-project-manager/releases/tag/v1.4.1) | Sep 29, 2026 | Fixed link copying from saved PDF annotations and made missing attachments easier to identify in export results. |
| [1.4.0](https://github.com/sbilmis/zotero-project-manager/releases/tag/v1.4.0) | Sep 29, 2026 | Added multi-collection export in Zotero 10. Each selected root collection gets its own folder. |

[All GitHub releases and downloads](https://github.com/sbilmis/zotero-project-manager/releases) · [Full changelog](CHANGELOG.md)

## Upload an exported collection to Gemini Notebook

<details>
<summary>Set up Google access and upload a collection</summary>

Google’s public preview supports personal Google Accounts, including the free tier. Workspace accounts require a separate enterprise API.
Sign in to Gemini Notebook once with that account. Choose a Google Cloud project,
install the Google Cloud CLI, then enable the API and grant the notebook scope.
[Google quickstart](https://developers.google.com/notebook/docs/quickstart)

```bash
export GOOGLE_CLOUD_PROJECT="your-project-id"
gcloud services enable notebook.googleapis.com --project="$GOOGLE_CLOUD_PROJECT"
gcloud auth application-default login \
  --scopes="https://www.googleapis.com/auth/cloud-platform,https://www.googleapis.com/auth/notebook"
```

In Zotero, open **ZPM → Settings → Gemini Notebook**. Enter the
Cloud project ID.
Install ZPM CLI **1.5.0 or newer** on the same computer. To install the exact
CLI from the GitHub release, run the following (add `--force` after `install`
to replace an existing pipx installation).

```bash
pipx install https://github.com/sbilmis/zotero-project-manager/releases/download/v1.5.0/zotero_project_manager-1.5.0-py3-none-any.whl
zpm notebook-upload --help
```

If Zotero cannot find `zpm`, enter its absolute path in **ZPM CLI path**.
Use `command -v zpm` on macOS/Linux or `where.exe zpm` on Windows to find it. The CLI needs access to
`gcloud` and the local account authorization. If the default Google consent
flow is blocked, use a Desktop OAuth client for your project and authorize
with `gcloud auth application-default login --client-id-file=…` and the scopes
above. [Google authentication guide](https://developers.google.com/notebook/docs/authentication)

Right-click a collection and choose **ZPM → Export → Export to Gemini Notebook**.
The plugin exports to the usual workspace first and sends eligible attachments
to an owned notebook with the exact export folder name. ZPM creates it if needed.
Folders with the same name use the same notebook across computers. If multiple
owned notebooks have that title, rename the duplicates or use the CLI with an explicit notebook ID. If the upload stops, the local workspace is
available and you can retry the same menu action. Ordinary local exports only
write to the workspace.

Preview the attachments in an
existing ZPM export, then upload to a new notebook or use an existing notebook ID.

```bash
zpm notebook-upload ~/ResearchProjects/My-AI --dry-run
# Create or reuse My-AI, as the Zotero menu does.
zpm notebook-upload ~/ResearchProjects/My-AI
zpm notebook-upload ~/ResearchProjects/My-AI --create "My AI papers"
# Use the resource name printed by the first upload to resume or add papers later.
zpm notebook-upload ~/ResearchProjects/My-AI --notebook notebooks/YOUR_NOTEBOOK_ID
```

Each eligible attachment becomes one source. ZPM reads active entries in the
export manifest, including files in subcollections. Generated annotation sidecars,
bookkeeping, and unrelated files stay local. The dry run lists eligible files
without signing in. Google accepts PDFs, Markdown, and other supported attachments
up to 200 MiB each, with 20 upload starts per minute per user. A free notebook
holds up to 50 sources. [Supported files](https://developers.google.com/notebook/docs/sources)
· [Account quotas](https://developers.google.com/notebook/docs/rate-limits)

The command prints the destination before uploading and reports each source as
ready after Google finishes processing it. Run one batch per destination at a time.
To resume an interrupted batch, use the same `--notebook` resource name.
ZPM matches source titles by relative filename and content fingerprint. A changed
file or a renamed source can produce another source. If Google reports a failed
source, review it in the notebook and remove it before retrying the same file.
Each use of `--create` requests a fresh notebook.

</details>

## Guides and reference

<details>
<summary>Zotero menus, export options, and note links</summary>

## Choose an interface

| Capability | Zotero plugin | Python CLI |
| --- | --- | --- |
| PDFs and optional non-PDF attachments | Yes | Yes |
| Metadata, annotations, notes, and cached annotation images | Yes | Yes |
| Recursive hierarchy, filename presets, and three annotation layouts | Yes | Yes |
| Incremental SHA-256 synchronization and legacy workspace migration | Yes | Yes |
| Multiple root collections in one operation | Zotero 10 with ZPM 1.4.0+ | Yes |
| Upload exported attachments to a personal Gemini Notebook | Export to Gemini Notebook (requires CLI 1.5.0+) | `notebook-upload` |
| Dry-run, status, pruning, full verification, and workspace adoption | No | Yes |
| Diagnostics, named projects, saved configuration, and automation | No | Yes |
| Runs without Python or direct SQLite access | Local exports and links | No |

Both interfaces produce the same managed workspace format. The plugin stays focused
and conservative; the CLI provides explicit administrative controls.

## Zotero plugin

Follow the [plugin quick start](docs/PLUGIN-QUICKSTART.md) for installation,
your first export, repeat exports, link copying, and settings.

ZPM **1.5.1** supports Zotero 9 and 10.0.x. Right-click a collection and choose
**ZPM → Export → Export to Gemini Notebook** to add eligible attachments to a
personal notebook named after the export folder. The first upload requires Google
authorization and the ZPM CLI. [Setup](#upload-an-exported-collection-to-gemini-notebook)
· [1.5.0 release notes](docs/releases/1.5.0.md)

Local folder exports run inside Zotero and do not require Python, Homebrew, pipx, or an
executable path. Exports create and update local workspaces without launching
other apps. The separate **Export to Gemini Notebook** action also uploads the attachments.

Download the XPI from the [latest GitHub release](https://github.com/sbilmis/zotero-project-manager/releases/latest),
then open **Zotero → Tools → Plugins → gear menu → Install Plugin From File…**.
Existing installations can be upgraded in place.

Menu names below use **ZPM** starting with **1.3.1**. Versions through
**1.3.0** display **Zotero Project Manager** instead.

Right-click a collection to use:

```text
ZPM
    Copy Link → Org / Markdown / Zotero URI
    Export → Collection / Collection + Annotations / Export to Gemini Notebook
    Settings…
```

You can export any subcollection directly: its workspace contains that
subcollection and its descendants, without its parent or siblings. In Zotero 10,
ZPM 1.4.0 also exports several selected collections to separate workspaces under
one destination. If a parent and a child are both selected, the child is included
under the parent once. See the [plugin quick start](docs/PLUGIN-QUICKSTART.md#2-export-your-first-collection).

Settings control:

- the default export folder;
- whether non-PDF attachments such as `README.md`, text, images, and data are included;
- attachment filename ordering;
- `separate`, `sidecar`, or `bundle` annotation layout.

The first export asks for a destination if no valid default exists. Zotero can install
future releases automatically when **Update Add-ons Automatically** is enabled in the
Plugins gear menu; **Check for Updates** provides a manual check.

## Native links

Right-click a collection, paper record, or PDF attachment and choose **ZPM → Copy Link**. Copy Org links for Emacs, Markdown links for Obsidian, or plain Zotero
URIs. The PDF reader also offers page and annotation links. Explicit **Copy Multiple Links** commands copy selected paper records and PDFs, one per line. Only My
Library is supported; unsupported entries disable copying and batches never skip
invalid entries. These commands use Zotero’s native clipboard and need neither
Actions & Tags nor zotxt, bibliography styles, or an export folder.

Start with the [quick start](docs/QUICKSTART.md), or see the
[link reference](docs/LINKS.md) for PDF pages, annotations, and multiple links.

For a paper inside a collection, **ZPM → Copy Link in This
Collection** offers Org, Markdown, and Zotero URI formats that preserve that
collection context. Ordinary item and PDF links remain unchanged.

## Emacs collection picker

From an Org note, run `M-x zpm-insert-paper-link` or `M-x zpm-open-paper` to browse
papers in the selected Zotero collection by author, year, and title. Remember a
collection per note with `zpm-remember-collection`. Follow the
[one-time setup](docs/EMACS-SETUP.md) to load the Emacs files and enable Zotero's
local API permission. See the [quick start](docs/QUICKSTART.md) for the everyday
workflow and the [picker reference](docs/PAPER-PICKER.md) for collection behavior.

## One workspace, your choice of app

Export a collection once and use its standard folder wherever you need it. For
example, selecting **My-AI → Agentic_AI** exports to **Agentic_AI/** and preserves
its descendants inside that workspace. Re-exporting updates the same workspace.
Choose **Export Collection + Annotations** to include annotations and child notes.

For Gemini Notebook, use **ZPM → Export → Export to Gemini Notebook** in the
Zotero plugin or run the CLI upload command below. You can also select
the exported folder in a ChatGPT desktop local project or a Claude Cowork
project. [ChatGPT local projects](https://learn.chatgpt.com/docs/projects) ·
[Claude Cowork folders](https://support.claude.com/en/articles/14116274-organize-your-tasks-with-projects-in-claude-cowork). The hidden `.zpm/` directory contains ZPM bookkeeping.

The CLI no longer accepts `--to`, `--notebook-url`, `--devonthink-group`,
`--prepare-only`, or `--profile`. Existing standard named projects still work.
A saved project with `export_profile = "notebooklm"` is rejected with a migration
message: review its output directory and layout, then remove that setting in its
TOML config only if you want standard export. zpm never silently switches the project
or rewrites the config on load.

See [the Agentic_AI testing guide](docs/TESTING.md) for installation and checks.

</details>

<details>
<summary>Python CLI installation and commands</summary>

## Python CLI

The CLI requires Python 3.11 or newer. Install it on macOS with Homebrew:

```bash
brew install sbilmis/tap/zpm
```

Or install the PyPI package with pipx:

```bash
brew install pipx
pipx install zotero-project-manager
```

Upgrade with `brew upgrade zpm` or `pipx upgrade zotero-project-manager`.

### Quick start

List collections and export one recursively:

```bash
zpm list
zpm export "My-AI" --output ~/ResearchProjects
```

Include annotations and child notes:

```bash
zpm export "My-AI" --output ~/ResearchProjects --annotations
```

Preview changes, then safely prune files removed from Zotero:

```bash
zpm status "My-AI" --output ~/ResearchProjects --prune
zpm export "My-AI" --output ~/ResearchProjects --prune
```

Only manifest-owned files whose SHA-256 still matches are deleted.

### Reusable projects and diagnostics

Save defaults or a named multi-collection project:

```bash
zpm config set --zotero-dir ~/Zotero --output ~/ResearchProjects
zpm project add ai "My-AI" "Claude" --annotations
zpm sync ai
```

Run a read-only readiness audit:

```bash
zpm doctor --output ~/ResearchProjects
```

Use `zpm --help` and `zpm export --help` for every command and option.

</details>

<details>
<summary>Workspace format, annotations, and file safety</summary>

## Workspace format

A typical export with **Collection + Annotations** and the **Separate** layout
looks like this:

```text
My-AI/
    Curie - 2024 - Paper title.pdf
    Books/
        Author - 2023 - Book.pdf
    Annotations/
        Curie - 2024 - Paper title.md
    .zpm/
        manifest.json
        metadata.json
        INDEX.md
        export-summary.md
```

Generated control data lives under `.zpm/`, leaving ordinary project names such as
`README.md`, `INDEX.md`, and `metadata.json` available for Zotero attachments.
ZPM generates **`.zpm/export-summary.md`**, not a root `README.md`. A root
`README.md` appears only if you add one yourself or export a matching Zotero
attachment with **Include non-PDF attachments** enabled. The `.zpm` folder is
hidden by default in some file managers (in macOS Finder, press **Command-Shift-.**).

The manifest supports incremental exports:

- unchanged files are left alone;
- new and changed attachments are copied;
- missing or removed attachments are recorded without silently deleting prior copies;
- identical files re-added under a new Zotero key are reconciled;
- root-level manifest v1–v4 workspaces migrate under `.zpm/` after a successful export.

### Does this sync both ways?

No. Export and `zpm sync` run **from Zotero to the workspace only**. The selected
collection and its descendants are scanned on each export; matching attachments
are left alone and only new or differing attachments are copied in full. This is
file-level incremental copying, not rsync block transfers. The plugin compares
SHA-256 hashes; the CLI can reuse hashes when size and modification time match
the manifest (`--verify` forces content verification).

**Re-export can overwrite edits made to an exported PDF**, including highlights
and comments saved by an external reader, even when the Zotero original has not
changed. There is no import-back command, annotation merge, or bidirectional conflict
resolution. Keep such edits in a separate working copy until you deliberately
bring them into Zotero. A changed Zotero PDF replaces its exported copy on the next
export; unchanged PDFs are not recopied. Removed entries stay unless explicitly
pruned with the CLI's hash-checked pruning option.

Zotero reader annotations and child notes are exported as Markdown with
**Collection + Annotations**; ZPM does not embed those annotations into the copied
PDF. Workspace metadata and summaries are refreshed during export.

## Annotations and layouts

Annotation export includes highlights, comments, page labels, tags, child notes, and
available cached image or ink previews. It is opt-in because research notes may contain
private material.

Choose one of three layouts:

- `separate` keeps generated Markdown under a parallel `Annotations/` hierarchy;
- `sidecar` places `paper.annotations.md` beside each PDF;
- `bundle` creates one folder per paper containing the attachment and annotations.

The selected filename preset and layout are recorded in the manifest. Existing
workspaces retain those settings to prevent surprising reorganizations.

## Safety model

- Zotero files, attachments, and annotation caches are never modified.
- The CLI opens `zotero.sqlite` read-only with SQLite query-only protection.
- The plugin reads through Zotero's in-process APIs and does not open SQLite directly.
- Output paths inside the Zotero data directory are rejected.
- Unmanaged workspaces and conflicting user files are not adopted silently.
- Generated annotation and control files carry ownership markers.
- Full verification and pruning require explicit CLI options.

Keep independent backups of important research data.

</details>

<details>
<summary>Development and building the plugin</summary>

## Development

```bash
git clone https://github.com/sbilmis/zotero-project-manager.git
cd zotero-project-manager
python -m venv .venv
.venv/bin/pip install -e '.[dev]'
.venv/bin/python -m pytest
node --test zotero-plugin/tests/*.test.cjs
```

Build the release XPI and verify its update-feed entry with:

```bash
.venv/bin/python scripts/build_zotero_plugin.py
```

Install `dist/zpm-zotero-1.2.0.xpi` using Zotero's **Tools → Plugins → gear →
Install Plugin From File…**, or use the XPI from the matching GitHub release.
The installed Homebrew/pipx release does not change when this checkout changes;
use `.venv/bin/python -m zotero_project_manager` to run the CLI from this checkout.
For unpublished development versions only, pass `--development` to build without
a published feed entry. Release builds and CI verify the exact update-feed hash.

See [CONTRIBUTING.md](CONTRIBUTING.md), [PUBLISHING.md](PUBLISHING.md), the
[plugin guide](zotero-plugin/README.md), and [CHANGELOG.md](CHANGELOG.md) for focused
development and release details.

</details>

ZPM is released under the [MIT License](LICENSE).
