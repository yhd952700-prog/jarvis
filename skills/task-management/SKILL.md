---
name: task-management
description: "Creates, updates, assigns, and manages items across monday.com boards. monday.com is a customizable AI work platform with dedicated products for work management, CRM, dev, service, and campaigns. Handles correct column value formatting for all column types. Use when user asks to \"create a task\", \"add an item\", \"update status\", \"assign to\", \"change due date\", \"move item\", \"mark as done\", \"create a subitem\", \"add a comment\", or \"update the priority\". Don't use for creating a new board (use board-setup), writing or editing monday docs (use docs-collaborator), or building forms (use forms-builder)."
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
  upstream_path: skills/task-management/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/agents/assets/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Task changes are draft/confirm first; live monday.com item writes, assignment notices and deletes via connect-apps/vault with Hughes approval.


# Task Management

Create, update, assign, and manage items on monday.com boards. In monday.com, every row on a board is an "item" - it could represent a task, a deal, a bug, a content piece, or any unit of work. This skill teaches the correct column value formatting required by monday.com's API - the most common source of errors when working with the platform programmatically.

## Critical Precondition

**Before creating or updating any item, ALWAYS call `get_board_info` first** to retrieve the board's column definitions. You need:
- Column IDs (e.g., `status`, `date4`, `person`)
- Column types (e.g., `status`, `date`, `people`)
- Status label mappings (e.g., which index maps to "Done")
- Allowed values for dropdown columns

Without this step, column value writes will fail silently or set incorrect values.

## Workflow: Create an Item

### Step 1: Find the target board

If the user specifies a board name:
1. Call `search` with `searchType: "BOARD"` and `searchTerm: "<board name>"` to find it
2. Confirm the match with the user if multiple results

If the user doesn't specify:
1. Call `get_user_context` to list their recent and favorite boards (for the boards in a workspace, call `workspace_info` with `workspace_id` from `list_workspaces`; it returns up to 100 boards). `search` needs a non-empty `searchTerm` and cannot list everything
2. Ask which board to use

### Step 2: Get board structure

Call `get_board_info` with the board ID. Note:
- All column IDs and their types
- Group IDs and names (to know where to place the item)
- Status label options (the exact label strings like "Working on it", "Done")

### Step 3: Get column type details (if needed)

Value formats are in the guide below and in the `columnValues` description of the write tools. `get_column_type_info` returns a column type's *settings* schema (for `create_column` / `update_column`) or, with `fetchMode: "guidelines"`, its filter rules for `get_board_items_page`. It does not return the value write format.

### Step 4: Create the item

Call `create_item` with:
- `boardId`: the target board ID
- `groupId`: the group to place the item in (from Step 2)
- `name`: the item name (1-255 chars)
- `columnValues`: required JSON string with column values (send `"{}"` when there are no values; see formatting guide below)

### Step 5: Confirm and follow up

After creation:
- Report what was done in plain language - don't narrate the API calls
- Include the item name, board name, and the direct URL returned by the MCP tool
- Suggest 2-3 logical next steps, for example:
  - "Want me to assign someone to this?"
  - "Should I set a due date?"
  - "Want me to break this into subitems?"
  - "Should I add a comment with more context?"

## Workflow: Update an Item

### Step 1: Locate the item

If the user provides an item name but not an ID:
1. Call `get_board_info` to understand the board structure
2. Call `get_board_items_page` with a search query to find the item
3. **Cross-check returned names against the user's target name.** `get_board_items_page` with `searchTerm` behaves as a relevance sort, not a strict name filter - when no true match exists, it still returns items, ranked by partial overlap. Before writing, scan the returned list for an exact (case-insensitive) or near-exact name match. If none of the returned items name-match the target, treat the search as a no-match result and route to step 4, even though the response was non-empty.
4. If multiple results match, confirm the match with the user before writing
5. If no results name-match, do not silently fail and do not write to the closest-ranked but wrong-name item. Ask the user to confirm the name, suggest the closest matches you saw, or offer to list the board's items

### Step 2: Get board structure

Call `get_board_info` if not already done. You must know the column IDs and types before writing values.

### Step 3: Update column values

Call `change_item_column_values` with:
- `boardId`: the board ID
- `itemId`: the item ID
- `columnValues`: a JSON string with only the columns being changed

### Step 4: Confirm

Report what was changed in plain language: item name, which fields were updated, and the new values. Always include the direct URL. Don't describe which API tools were called.

## When to use MCP UI widgets

Default to plain text confirmations. If `show-assign` is in your tool list and the user wants help choosing assignees across items, render the proposed item-to-person assignments with it (user IDs and names from `list_users_and_teams`). Without it, list the candidates in text and ask. When the user already named the assignee, look up the ID and write directly.

Do not use `show-table` to confirm a single create or update - plain text plus the item URL is cleaner.

## Column Value Formatting Guide

The `columnValues` parameter for `create_item` and `change_item_column_values` is a JSON string. Each column type requires a specific format. **Getting this wrong is the #1 cause of failures.**

For the complete formatting reference with all column types, see **`references/column-value-formats.md`**.

Quick reference for the most common types:

**Status** - Use `{"label": "Done"}` with the exact label string from `get_board_info`:
```json
{"status_column_id": {"label": "Done"}}
```

**Date** - Use `{"date": "YYYY-MM-DD"}`:
```json
{"date_column_id": {"date": "2025-06-15"}}
```

**People** - Use `{"personsAndTeams": [{"id": USER_ID, "kind": "person"}]}`:
```json
{"person_column_id": {"personsAndTeams": [{"id": 12345678, "kind": "person"}]}}
```

**Text** - Plain string value:
```json
{"text_column_id": "Some text value"}
```

**Numbers** - Plain string of the number:
```json
{"numbers_column_id": "42"}
```

**Email** - Use `{"email": "...", "text": "..."}`:
```json
{"email_column_id": {"email": "user@example.com", "text": "Contact"}}
```

**Phone** - Use `{"phone": "...", "countryShortName": "..."}`:
```json
{"phone_column_id": {"phone": "+15551234567", "countryShortName": "US"}}
```

**Dropdown** - Use `{"labels": ["Option 1", "Option 2"]}`:
```json
{"dropdown_column_id": {"labels": ["High Priority"]}}
```

**Timeline** - Use `{"from": "YYYY-MM-DD", "to": "YYYY-MM-DD"}`:
```json
{"timeline_column_id": {"from": "2025-06-01", "to": "2025-06-30"}}
```

**Link** - Use `{"url": "...", "text": "..."}`; `text` is required (repeat the URL if there is no label):
```json
{"link_column_id": {"url": "https://example.com", "text": "Example"}}
```

Continued in references/overflow.md.
