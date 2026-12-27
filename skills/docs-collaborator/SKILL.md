---
name: docs-collaborator
description: "Creates, reads, edits, and comments on monday.com docs - meeting notes, RFCs, runbooks, weekly updates, and postmortems - with live board column-value embeds and user, doc, or board mentions. Use when user asks to \"create a doc\", \"make a monday doc\", \"draft meeting notes\", \"write an RFC\", \"scaffold a runbook\", \"summarize a meeting in a doc\", \"add a section to my doc\", \"edit my doc\", \"update the doc\", \"comment on a doc\", \"tag someone in a doc\", \"embed a status in a doc\", \"show live board data in a doc\", \"rename a doc\", or \"show me my docs\". Don't use for creating or updating board items (use task-management), a status report from board data (use project-status-report), or building forms (use forms-builder)."
version: 1.0.0
author: monday.com Ltd.
license: MIT
source_tier: third_party
category: documents
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "mondaycom/skills"
  upstream_commit: 811894dca5388c7eb7fce460003c215d3e88f0fe
  upstream_path: skills/docs-collaborator/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/agents/assets/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Doc edits are draft first; live monday.com doc writes, comments, mentions and sharing via connect-apps/vault with Hughes approval, no outbound without approval.


# Docs Collaborator

Create, read, edit, and comment on monday.com docs. **The skill is a capability surface, not a template engine.** Every doc is a stream of typed blocks (headings, paragraphs, lists, tables, code, dividers, notice boxes, layouts, embedded boards / widgets / docs / images / videos / GIFs). The named shapes listed below are starting points - compose and extend freely. The differentiators (live column-value embeds, inline mentions, notice boxes, layouts) apply to any shape, named or invented.

The platform-native value over a raw markdown editor lives in three things most builders miss: inline mentions of users / docs / boards, **live column-value embeds** that reflect the current state of a board item, and a closed-loop edit pattern that prevents corrupting the doc's block graph.

## Core constraint - read this first

**Never edit a block you have not read.** monday's `update_doc` API is block-ID-based, and block IDs are only knowable through `read_docs` with `include_blocks: true`. Skipping the read leads to operations referencing IDs that do not exist (silent failure) or - worse - reusing an ID from another doc. The closed-loop pattern is non-negotiable:

1. `read_docs` with `include_blocks: true` to get block IDs, types, and positions.
2. Identify the target block(s) by type and position or by content.
3. `update_doc` with the operation that matches the target block's type (see the routing rule below).

## Block operation routing - the non-obvious part

Each block type has a different set of allowed mutations. Picking the wrong operation is the #1 cause of "the call succeeded but the doc looks wrong" bugs. The short rule:

- **text, code, list_item:** `update_block` edits content; `replace_block` changes a text subtype or list variant, which `update_block` cannot.
- **divider, table, image, video, notice_box, layout:** `replace_block` only (their properties are immutable after creation).
- **BOARD, WIDGET and DOC embeds, GIPHY:** `delete_blocks` only. No public API creates or modifies them.

Read `references/block-operations-matrix.md` before any structural edit: it has the full routing matrix, a list_item rendering quirk, and example payloads.

## Workflow: Create a doc

### Step 1: Decide the location

monday docs live in one of two places:

- **Workspace** (most common). Requires `workspace_id`. Optional `doc_kind`: `public` (default), `private` (only the creator), `share` (specific people). Optional `folder_id` to nest under a folder.
- **Item-attached**. The doc lives in a doc-type column on a specific board item. Requires `item_id`. Optional `column_id` if the user picked a specific doc column; otherwise the tool uses the board's existing doc column, or creates one if there is none.

**Cell-limit preflight for item-attached docs.** Doc-type cells hold one doc per cell - hard API limit. Before calling `create_doc location=item`, preflight that cell via `get_board_items_page` (`boardId`, `itemIds`, `includeColumns: true`, `columnIds: [<doc_col_id>]`). If populated, do not create: the tool would return the existing doc unchanged (`existing_doc_found: true`) without applying your name or markdown. Offer to append to that doc with `add_markdown_content`, or **create a workspace-level doc with a bi-directional DOC mention cross-link** to it. Never auto-detach the existing doc.

If the user does not name a workspace, check their favorite workspaces in `get_user_context`, then `list_workspaces` (their own first). Ask once if it's still ambiguous; do not guess across multiple workspaces.

### Step 2: Plan-tier guard before creating a 4th doc

**Free and Basic plans cap at 3 docs per account.** `get_user_context` returns the plan (`account.tier`). There is no doc-count tool, so the practical guard is: if the user has hit this limit before or asks "can I create more than 3 docs?", warn them - upgrade to Standard+ removes the cap. Treat plan-tier as an open question rather than blocking the create call; the platform itself will reject if the cap is hit.

### Step 3: Compose the body - shapes are examples, not boundaries

`create_doc` takes a `markdown` parameter that is parsed into blocks on import. Keep it to a few sections; append long bodies with `add_markdown_content` (see `references/errors.md`). When the user names a use case (meeting notes, weekly update, RFC, runbook, postmortem), start from its common shape in `references/create-modes.md`, then extend freely.

When the user invents a shape ("partner enablement page", "AI readiness snapshot", "Q3 onboarding context"), compose with judgment - sections, tables, notice boxes, embeds - rather than forcing a named template. The differentiators apply to any shape.

**Passive vs active mode.** By default, scaffold with visible slot markers (`_[embed: ...]_`, `_[mention: ...]_`) where embeds and mentions belong. Switch to active mode - wiring real embeds and mentions - when the user refers to items, boards or people by name; resolve names to IDs yourself (if a name is ambiguous, ask once with the top 3 candidates) and state what you picked. Read `references/create-modes.md` before wiring anything: it has the marker formats, escalation triggers, name-to-ID resolution chain and the communication contract.

**Put table content in the markdown.** A markdown table is the only way to get pre-filled table cells; cells cannot be populated after creation. Markdown has no syntax for notice boxes, layouts, embeds, mentions, live column values or asset images: add those with `update_doc` after the doc is created. Details in "Markdown notes" in `references/create-modes.md`.

### Step 4: Call `create_doc`

```
create_doc({
  doc_name: "<title>",
  location: "workspace",
  workspace_id: <id>,
  doc_kind: "public" | "private" | "share",  // optional
  folder_id: <id>,                            // optional
  markdown: "<full markdown body>"
})
```

For item-attached (after preflight):

```
create_doc({
  doc_name: "<title>",
  location: "item",
  item_id: <id>,
  column_id: "<doc_column_id>",  // optional
  markdown: "<full markdown body>"
})
```

Capture the returned `doc_id`, `object_id`, and `doc_url`. The user wants the URL to share or open; the `doc_id` is the primary key for every subsequent edit.

### Step 5: Layer in the rich-content extras

Continued in references/overflow.md.
