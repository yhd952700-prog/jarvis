# Overflow (moved from SKILL.md, 8000-char budget)

**Checkbox** - Use `{"checked": "true"}`; to uncheck, `{"checked": "false"}` or `null`. A bare `true` / `false` fails:
```json
{"checkbox_column_id": {"checked": "true"}}
```

Email, phone, and link fail as plain strings - always send the object.

### Multiple columns at once

Combine multiple column updates in a single JSON string:
```json
{
  "status": {"label": "Working on it"},
  "date4": {"date": "2025-06-15"},
  "person": {"personsAndTeams": [{"id": 12345678, "kind": "person"}]},
  "text0": "Implementation notes here"
}
```

## Creating Subitems

To create a subitem, call `create_item` with the `parentItemId` parameter set to the parent item's ID. The subitem will be created on the parent item's subitem board.

Note: Subitem boards have their own column structure. `get_board_info` on the parent board returns them as `subItemColumns` (null on multi-level boards, where subitems share the parent's columns). Use those column IDs for subitem values.

## Adding Comments

To add a comment or update to an item, call `create_update` with:
- `itemId`: the item ID
- `body`: the comment text (supports basic HTML: `<b>`, `<i>`, `<a>`, `<ul>`, `<li>`; not markdown)
- `mentionsList` (optional): a JSON string such as `[{"id": "123", "type": "User"}]` to mention people or teams - do not type `@name` in the body

## Common Patterns

**Mark as done:** Get the board's "done" status label from `get_board_info`, then call `change_item_column_values` with `{"status_column_id": {"label": "Done"}}`. After confirming the status change, check whether the board has a matching terminal group (Done, Closed, Completed, Resolved, Fixed, Won, Lost, Archived) and the item is not already in it. If so, offer it as a next step: "Want me to also move it to the Done group?" Do not auto-move - some boards intentionally keep items in their original group regardless of status, so always ask first.

**Assign or reassign:** Look up the person's user ID via `list_users_and_teams` (passing `name` or `userIds` to scope the query), confirm if multiple candidates match, and write with `change_item_column_values` using the people column format.

**Batch creates and updates:** Use `create_items` (up to 20 items per call; each item picks its own group, parent, or template item) and `update_items` (up to 40 updates per call, can span boards). Each entry succeeds or fails on its own, so read the per-item results and retry only the failed entries. Use `create_item` / `change_item_column_values` for single items.

**Move to group:** `move_object` is for boards/folders/overviews, not items. If a `move_item_to_group` tool is in your tool list, call it with `itemId` and `groupId` (same board only). Otherwise use `all_monday_api` with the `move_item_to_group` mutation: `mutation { move_item_to_group (item_id: <ID>, group_id: "<GROUP_ID>") { id } }`. If a mutation is rejected, check the live GraphQL schema (`get_graphql_schema` / `get_type_details` if available) before retrying. Do not use `create_item` with `duplicateFromItemId` for moves - that creates a copy and leaves the original in place.

**Duplicate items into another group:** `create_item` / `create_items` with `duplicateFromItemId` place the copy in `groupId` when you pass it (not supported when the source is a subitem) and apply your `name`. `duplicateFromItemId` and `parentItemId` cannot be combined.

## Smart Defaults

When the user doesn't specify all values:
- **Status**: Default to the first non-done label (usually "Not Started" or "Working on it") - check the board's label order via `get_board_info`. State the default in your response.
- **Group**: Choose a group in this order. (1) If any group's name matches a backlog-pattern (case-insensitive: `To Do`, `Todo`, `Backlog`, `New`, `Open`, `Not Started`, `Inbox`, `Lead`, `Triage`), use that. (2) Otherwise, use the top non-terminal group. A terminal group is one whose name matches a done-pattern (case-insensitive: `Done`, `Closed`, `Completed`, `Complete`, `Verified`, `Resolved`, `Fixed`, `Won`, `Lost`, `Archived`, `Cancelled`, `Canceled`). (3) If every group is terminal, ask the user which group to use rather than guess. Some monday boards return "Done" as the first group from the API, so do not blindly use `groups[0]`. Always state which group you used so the user can override.
- **Person**: If the user is known and the board has a people column, offer to assign to them. Do not auto-assign without asking.

## Bulk Operations

When creating or updating 5+ items in one request:
- Batch them with `create_items` / `update_items` instead of one call per item
- Process all items, then present a count summary and a link to the board
- Don't list every individual item - say "Created 12 items on the Marketing board" with the board URL
- If any items fail, report the failure count and reasons separately

For bulk **destructive** operations (3+ updates that could be hard to reverse), confirm with the user before executing.

**Bulk subitems on a board with no subitems yet.** The subitems board is created lazily on the first subitem, and a batch sent before it exists fails intermittently with missing-column errors. Create the first subitem alone with `create_item` (`parentItemId`), call `get_board_info` on the parent board again to get the `subItemColumns` IDs, then batch the rest with `create_items`.

**Dropdown and status labels in bulk.** Reuse the exact existing label strings from `get_board_info`. Only set `createLabelsIfMissing: true` when the user wants a genuinely new label. For **dropdown** columns, a new label in a batch is created once per entry: three entries with `createLabelsIfMissing: true` and the new label "Beta" leave three "Beta" labels on the column. Create one item with the new label first, then batch the rest without `createLabelsIfMissing` (the label now exists). Status columns do not duplicate this way, but still send each new label spelled the same in every entry.

## Error Prevention and Remediation

1. **Always call `get_board_info` first** - never guess column IDs or status labels
2. **Use exact status label strings** - "Working on it" not "working on it" (case-sensitive)
3. **Check column type before writing** - a `status` column and a `color` column use different formats
4. **Stringify the columnValues** - the parameter expects a JSON string, not a JSON object
5. **Validate person IDs** - use `list_users_and_teams` to get valid user IDs before assigning. Always pass the `name` parameter (or `userIds` if known) to scope the query. Calling `list_users_and_teams` with no parameters returns the entire account user list and will exceed token limits on large tenants. If the user provides an email, search by the local-part as a name first (e.g. "alex.po" for `alex.po@example.com`); if no match, ask the user to provide the person's display name

When an MCP call fails, do not pass the raw error through. Diagnose and propose a fix:

- "Status label 'Done!' not found on this board. The board uses 'Done' (no exclamation). Should I use that?"
- "Person ID 12345 is not in your account. Want me to list available users so you can pick the right one?"
- "Permission denied on this board - it is private and you are not subscribed. Want me to ask the owner to add you, or pick a different board?"

**Write tool fails while reads work.** If a write tool (`create_item`, `create_items`, `update_items`, `change_item_column_values`, `create_column`, `create_board`) is missing from the tool list, or returns "Resource not found", `USER_UNAUTHORIZED`, or 403 on a board you just read successfully, retry the same call once. If it fails again, stop - do not loop or try other write tools against the same board. Tell the user the connector session lost write access, ask them to disconnect and reconnect the monday.com connector, and, if `submit_bug_or_feature_request` is in your tool list, offer to report it; otherwise suggest contacting monday.com support if the issue persists.

**Expected boards are missing or the workspace looks empty.** Call `list_users_and_teams` with `getMe: true` (it returns the user's name and the account URL, whose subdomain names the account) and tell the user which account they are connected to. Users with the same email on several monday accounts are often connected to the wrong one; reconnecting and picking the right account fixes it.

## Tools Used

- `get_user_context` - the user's recent and favorite boards, favorite workspaces, and plan tier
- `list_workspaces` / `workspace_info` - find a workspace ID, then list up to 100 of its boards
- `search` - find boards by name (`searchType: "BOARD"`, `searchTerm`)
- `get_board_info` - board structure, column IDs, status labels (REQUIRED before writes)
- `get_column_type_info` - column settings schema, or filter guidelines (`fetchMode: "guidelines"`)
- `get_board_items_page` - find items by name or filter
- `create_item` - create new items or subitems (`boardId`, `name`, `columnValues`)
- `create_items` - create up to 20 items or subitems in one call
- `change_item_column_values` - update column values on existing items
- `update_items` - update up to 40 items in one call, across boards
- `create_update` - add comments to items
- `move_item_to_group` (only when in the tool list) or `all_monday_api` with the `move_item_to_group` mutation - move items between groups
- `list_users_and_teams` - look up user IDs for people columns; `getMe: true` for the connected user and account
- `show-assign` / `show-table` (only when in the tool list) - interactive assignment and table widgets
- `submit_bug_or_feature_request` (only when in the tool list) - report a write tool that keeps failing

## Additional Resources

- **`references/column-value-formats.md`** - Complete column value formatting reference for all monday.com column types
