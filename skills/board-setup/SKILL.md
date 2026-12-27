---
name: board-setup
description: "Creates and configures monday.com boards with proper structure including groups, columns, and initial items. monday.com boards are flexible enough to manage any workflow - project trackers, CRM pipelines, bug trackers, content calendars, and more. Use when user asks to \"create a board\", \"set up a project\", \"new board for\", \"build a tracker\", \"organize my project\", \"create a board for tracking\", or \"set up a workflow\". Don't use for first-run onboarding of someone new to monday (use onboard-to-monday) or adding or editing items on an existing board (use task-management)."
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
  upstream_path: skills/board-setup/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/agents/assets/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Board design is draft first; creating/changing live monday.com boards via connect-apps/vault with Hughes approval, no invite/outbound/delete without approval.


# Board Setup

Create and configure monday.com boards with proper structure - the right column types, meaningful groups, and initial items. In monday.com, a board is the central workspace where a team tracks any workflow: project delivery, sales pipeline, bug triage, content production, event planning, and more. This skill provides the domain knowledge needed to build well-organized boards that match how teams actually work.

## Workflow

### Step 1: Understand requirements

Before creating anything, clarify with the user:

1. **What are you tracking?** (tasks, projects, bugs, leads, requests, events, etc.)
2. **What stages does work go through?** (e.g., To Do > In Progress > Review > Done)
3. **What information do you need per item?** (owner, deadline, priority, status, budget, etc.)
4. **How many people will use this board?**

If the user gives a brief request like "create a project board", use reasonable defaults based on the use case and confirm the structure before creating.

### Step 2: Design the board structure

Based on requirements, plan:

- **Board name** - clear and descriptive
- **Groups** - represent workflow stages, categories, or time periods
- **Columns** - the data fields for each item (see Column Type Selection below)

### Step 3: Create the board

**Strongly recommended: build the board in one call with `creationPrompt`.** `create_board` accepts a free-text `creationPrompt`, and monday designs the groups, columns, and labels from it. This is faster and more reliable than building the structure call by call, and avoids the partial boards and duplicate columns that long build sequences leave behind when a call fails midway. Use it for every new board unless the user needs an exact structure the prompt cannot express.

Call `create_board` with:
- `boardName`: descriptive name
- `boardKind`: `"public"` (visible to all team members) or `"private"` (visible only to subscribers)
- `workspaceId` (and `folderId` if the user named one)
- `creationPrompt`: the design from Step 2 in plain language - what the board tracks, the workflow stages, the fields each item needs (with label sets for Priority, Stage, etc.), and any starter items. **Leave automations out of the prompt** - they are not created from it. Add each one afterwards with `create_automation` and verify it with `list_automations`. For example:

  > A bug tracker for a mobile team. Bugs move through New, Triaged, In Progress, Fixed, Verified. Each bug needs an assignee, a severity (Low, Medium, High, Critical), a due date, steps to reproduce, and the affected platform (iOS, Android, Web). Starter items: Login button unresponsive on Android, Crash when uploading a photo.

**After it returns, verify the board against the design - `creationPrompt` gets most of it right but not all.** Call `get_board_info`, `get_board_items_page` (with `includeColumns: true`), and `list_automations`, then check:

1. **Group order and `top_group`.** Groups can come back out of order, with a terminal group such as "Done" on top - and new items land in `top_group`. Reorder with `update_group` (`relative_position_before`, see Step 4) so the first workflow stage is on top.
2. **Column types.** A field can come back as a different type (e.g. a website as `text` instead of `link`). Add a column of the right type with `create_column`, copy any values over, and tell the user the old column can be deleted.
3. **Labels.** Fix a wrong or missing label set (see "Changing labels on an existing status column").
4. **Starter items.** Check every value you asked for - some can be left blank. Fill the gaps in one `update_items` call.
5. **Unrequested automations.** `create_board` can add automations nobody asked for, such as monday AI "categorize" rules on a dropdown, which run on every new item and use AI credits. Tell the user what was added and offer to turn each one off; workflows can be deactivated with `manage_automations`, but some cannot be changed through the API - point the user to the board's Automations panel for those.
6. **The Name column title** - rename it if the design calls for "Deal", "Account", etc.

Fill only the gaps with Steps 4-6. Do not rebuild the board. Tell the user in one line what you corrected.

**If `create_board` fails or times out, do not call it again straight away** - the board may already exist. Call `search` with `searchType: "BOARD"` and `searchTerm: "<board name>"` first and only retry if it is not there; re-sending creates duplicate boards.

Without `creationPrompt` you get an empty board; build it with Steps 4-6.

### Step 4: Create groups

Skip this step if `creationPrompt` already created the groups you need.

Call `create_group` for each workflow stage or category.

**Position the new groups above the default group.** A new monday board ships with a default empty group named "Group Title" (id `topics`). To put your workflow groups in the right order at the top of the board, pass `positionRelativeMethod: "before_at"` and `relativeTo: "topics"` on each `create_group` call. Create groups in workflow order (the first group you create becomes the first group on the board, and `top_group` - which is where new items will land by default).

**Clean up the default group at the end.** Once your workflow groups exist, the default `topics` group is a leftover empty group that confuses users. Delete it by calling `all_monday_api` with the `delete_group` mutation: `mutation { delete_group(board_id: <id>, group_id: "topics") { id } }`. Skipping this leaves the board with a dangling empty group below the workflow.

**Rename or reorder groups** with the `update_group` mutation through `all_monday_api` (there is no `change_group_title` mutation, and `update_group` needs a selection set or it fails):

- Rename: `mutation { update_group(board_id: <id>, group_id: "<group_id>", group_attribute: title, new_value: "New name") { id title } }`
- Move above another group: `group_attribute: relative_position_before, new_value: "<other_group_id>"` (or `relative_position_after`), selecting `{ id position }`.

If any raw GraphQL mutation via `all_monday_api` is rejected, inspect the live GraphQL schema (`get_graphql_schema` / `get_type_details` if available) before retrying.

Renaming the default `topics` group into your first workflow group is an alternative to deleting it.

`create_group` only accepts the exact hex values listed in its `groupColor` enum - a similar shade is rejected.

Common group patterns:

**By workflow stage** (most common):
- "To Do", "In Progress", "In Review", "Done"

**By priority:**
- "Critical", "High Priority", "Medium", "Low Priority"

Continued in references/overflow.md.
