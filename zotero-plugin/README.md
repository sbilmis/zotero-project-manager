# Zotero Project Manager (ZPM)

A plugin for Zotero 9 and 10.0.x. Zotero 10 requires ZPM 1.3.2 or newer.

**1.4.0** adds support for Zotero 10’s multi-collection selection when exporting
workspaces. Zotero 9 continues to support single-collection exports.

**Start here:** [Plugin quick start](../docs/PLUGIN-QUICKSTART.md)
· [Markdown and Org links](../docs/QUICKSTART.md).

The plugin adds **ZPM → Export** to Zotero's collection context menu. Standard
folder exports run inside Zotero. In **ZPM 1.5.0**,
**Export to Gemini Notebook** also runs the local ZPM CLI to upload the
exported attachments. Each notebook takes its name from the export folder. Configure the CLI and Google project once
on each computer. [Notebook setup](../README.md#upload-an-exported-collection-to-gemini-notebook)

The plugin reads collections, metadata, attachments, notes, and annotations through
Zotero's in-process APIs. It copies files outward to the selected export directory
and never writes to `zotero.sqlite`, Zotero attachments, or Zotero's annotation cache.

Menu names below use **ZPM** starting with **1.3.1**. Versions through
**1.3.0** display **Zotero Project Manager** instead.

## Settings

Open **Settings…** from a collection's **ZPM** menu, or open Zotero
**Settings → ZPM**, to configure:

- the default output parent folder;
- whether to include non-PDF attachments such as `README.md`, text, images, or data;
- portable attachment filename ordering;
- `separate`, `sidecar`, or `bundle` annotation layout.

The first export prompts for a destination if no valid default exists. Later exports
update the collection's existing workspace without asking again.

Version **1.1.0** includes the settings initialization fix: the saved folder appears on
opening the pane, and **Choose…** opens a native folder-selection dialog attached
to Settings. Cancel preserves the current folder. You can also type an absolute
folder path and leave the field to save it; the status below confirms the change.

## Standard export workflow

The collection menu contains **ZPM → Export → Collection**
and **Collection + Annotations**, with **Settings…** beside Export. Both exports use the same standard workspace;
repeat exports update it rather than creating an app-specific copy. Existing
workspaces retain their recorded layout and filename settings.

Exporting a subcollection directly creates a workspace for that subtree, without
its parent or siblings. In Zotero 10, select several collections and use the same
Export actions to create a workspace for each under one destination. A selected
child of a selected parent is included under the parent rather than exported twice.
Each workspace uses the existing incremental export and name-collision handling.
The result dialog lists successes and failures; one failed collection does not
stop the others. Files already written by a failed export are not rolled back.

The whole selection must contain collections from one library. Empty or mixed
selections are rejected before choosing a destination. Collection link copying
and the Emacs picker retain their single-collection behavior.

For a cloud upload, choose **Export to Gemini Notebook**. The progress window
shows the current attachment and the number ready. Re-exporting reuses matching
sources. Configure the Google project and ZPM CLI on each computer.
[Gemini setup](../README.md#upload-an-exported-collection-to-gemini-notebook) · [Share a notebook with readers](../docs/PLUGIN-QUICKSTART.md#share-a-gemini-notebook)

See [the Agentic_AI test guide](../docs/TESTING.md) for installation and checks.

Generated manifests, metadata, indexes, and summaries live under `.zpm/`, leaving
normal workspace names available for files attached in Zotero. Existing root-level
manifest v1–v4 workspaces migrate automatically after a successful export.

## Installation and updates

Install the versioned `.xpi` from the matching GitHub release through **Zotero →
Tools → Plugins → gear menu → Install Plugin From File…**.

Zotero installs compatible plugin updates automatically when **Update Add-ons
Automatically** is enabled in the Plugins gear menu. Use **Check for Updates** there
for an immediate manual check. The update feed pins every release to an immutable
GitHub asset and verifies its SHA-256 digest.

The Python `zpm` CLI remains an optional, independent interface for terminal
automation, scheduled exports, safe pruning, and full verification.

## Native note links (1.2.0)

**ZPM → Copy Link** is a separate collection/item context submenu. It copies
Org, Markdown, and plain URI links without exporting. Paper links select records;
PDF links address the attachment itself. PDF reader context menus also support
physical page and saved annotation links. Dedicated batch commands accept two or
more paper/PDF selections from My Library and reject the entire batch if any
entry is unsupported. Existing export commands and settings are unchanged.

See [the beginner link guide](../docs/LINKS.md) for installation and testing.

For a paper inside a collection, **ZPM → Copy Link in This
Collection** offers Org, Markdown, and Zotero URI formats that preserve that
collection context. Ordinary item and PDF links remain unchanged.

## Emacs collection picker

Version 1.3.0 adds a read-only local collection/paper endpoint for the Emacs
picker. It respects the local API permission and only exposes personal-library
paper metadata. See [the picker guide](../docs/PAPER-PICKER.md) for the Emacs
module, installation, commands, and manual checks. No new Zotero menus are needed.
