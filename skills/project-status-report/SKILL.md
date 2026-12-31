---
name: project-status-report
description: "Generates structured project status reports from monday.com - a customizable AI work platform with dedicated products for work management, CRM, dev, service, and campaigns. Surfaces overdue items, blockers, workload distribution, and recent activity across one or more boards. Use when user asks for \"project status\", \"board summary\", \"what's overdue\", \"status report\", \"how's the project going\", \"weekly update\", \"board overview\", \"progress update\", or \"team workload\". Don't use for writing or editing a monday doc (use docs-collaborator); when the user wants the report as a doc, build it here, then write it with docs-collaborator."
version: 1.0.0
author: monday.com Ltd.
license: MIT
source_tier: third_party
category: operations
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "mondaycom/skills"
  upstream_commit: 811894dca5388c7eb7fce460003c215d3e88f0fe
  upstream_path: skills/project-status-report/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/agents/assets/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Status report is read-only draft from authorized boards; sending/publishing the report needs Hughes approval, never invent overdue/blocker/workload numbers.


# Project Status Report

Generate a structured status report from one or more monday.com boards. monday.com is a customizable AI work platform with dedicated products for work management, CRM, dev, service, and campaigns - boards are the central unit of organization. This skill combines board metadata, item data, aggregated insights, and recent activity into a single actionable summary.

## Output Behavior

Present the report in plain language with clean Markdown formatting. Don't narrate which API tools were called or show raw JSON - summarize what the data means. Highlight what needs attention (blockers, overdue items, unassigned work) rather than echoing raw numbers. Always include each board's URL so the user can navigate directly.

## Visual sections: widgets when available, Markdown otherwise

When `show-chart`, `show-battery` and `show-table` are in your tool list, use them for the visual sections. When they are not, render the same section in clean Markdown and include the board URL:

- **Status distribution**: `show-chart` with `type: "pie"` or `"bar"` and `data: [{"name": "<label>", "y": <count>}]`; otherwise a Markdown table with Status, Item Count, and % of Total
- **Project completion**: `show-battery` with one segment per status (`name`, `y`, and `color` - all three required); otherwise a text progress line (e.g., `12 of 20 items done (60%)`)
- **Overdue items**: `show-table` with `boardId` and a `filters` array scoping to overdue items, so the user can sort, filter, and click through; otherwise a Markdown table with Item, Owner, Due Date, Status, and Group (cap at 10 rows and append `(+N more)` if more match, alongside the board URL)
- **Workload by person**: `show-chart` with `type: "bar"` comparing owners; otherwise a Markdown table comparing total, in-progress, and overdue items per owner

For short summary lines (totals, counts), use compact bullet points. When a widget rendered, do not duplicate its content as a Markdown table afterwards - pick one or the other, except for the fallback below.

### show-table filter fallback (required)

When you call `show-table` with a `filters` array (for example, to scope to overdue items or to exclude Done), always print a short plain-text list of the filtered rows directly below the widget. Some clients surface a filter chip but do NOT auto-apply the filter, so Done items remain visible in the table. The plain-text list is the authoritative view; the widget is the interactive surface.

Format the fallback as a tight bulleted list of at most 10 rows, each showing item name, owner, due date, and status. If more than 10 rows match, print the first 10 and add a "(+N more)" line. Skip the fallback only when no `filters` array is sent (an unfiltered show-table renders correctly).

## Precondition

Before starting, always call `get_board_info` for every board included in the report. This retrieves column IDs, column types, status label mappings, and group structure - all required to correctly interpret item data.

## Workflow

### Step 1: Identify the target boards

If the user specifies a board by name or ID, use it directly (use `search` with `searchType: "BOARD"` and `searchTerm: "<board name>"` when given a name; it returns each board's id, title, url and workspaceId). Otherwise:

1. Call `get_user_context` to retrieve the user's favorites (boards, folders, workspaces, dashboards), most relevant boards, and account (note: `get_user_context` does not return every board in a workspace — call `workspace_info` with `workspace_id` to list a workspace's boards; `search` needs a non-empty `searchTerm` and cannot list everything)
2. If ambiguous, ask the user which board(s) to report on
3. For multi-board reports, collect all board IDs

### Step 2: Fetch board structure

For each board, call `get_board_info` with the board ID. Extract:

- **Column definitions** - IDs, types, and allowed values (especially status label mappings)
- **Groups** - group IDs and names (these represent workflow stages like "To Do", "In Progress", "Done")
- **Owners** - board owners (subscribers only when you pass `includeSubscribers: true`)
- **Board URL** - the `url` field, for linking the report

Identify which columns represent:
- **Status** - the primary workflow state (usually a `status` type column)
- **Date/Timeline** - deadlines or date ranges (columns of type `date` or `timeline`)
- **Person** - assignment (columns of type `people`)
- **Priority** - importance level (usually a `status` or `color` type column labeled "Priority")

### Step 3: Retrieve items

Call `get_board_items_page` with:
- `boardId`: the target board
- `includeColumns`: `true`
- Use filtering/sorting as needed to focus on active items

Results are paged (`limit` defaults to 25, up to 2000). While `pagination.has_more` is true, call again with `cursor` set to `pagination.nextCursor` until you have every item in scope.

Parse each item's column values using the column definitions from Step 2.

### Step 4: Identify overdue items

An item is **overdue** when ALL of these are true:
1. It has a date or timeline column with a value in the past (before today, using the user's timezone context)
2. Its status column is NOT set to a "done" label

**Determining "done" labels.** Each label in the board's status column has an `is_done` flag. In practice this flag is often unset on user-created or default boards (observed: false on every label including "Done" on real test boards). Treat `is_done: true` as the primary signal when set; otherwise fall back to label-name matching against the conventional set: `Done`, `Completed`, `Closed`, `Resolved`, `Verified`, `Fixed`, `Won`, `Approved`. If neither signal applies, ask the user which label means "complete" on this board.

Also flag items due within 24 hours as "due soon" to give the user advance warning.

Collect overdue items with: item name, owner, due date, current status, and group name.

### Step 5: Identify blockers

An item is **blocked** when ANY of these are true:
1. Its status is "Stuck", "Blocked", or a similar label (check the board's status labels)
2. It has recent updates/comments flagging a blocker

For items with "Stuck" or blocked status, call `get_updates` once with `objectType: "Item"` and `objectIds: ["<stuck_item_id_1>", ...]` (string IDs, up to 25 per call; batch beyond 25) to fetch the latest comments explaining why they are stuck.

Continued in references/overflow.md.
