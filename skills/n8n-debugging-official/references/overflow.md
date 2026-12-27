# Overflow (moved from SKILL.md, 8000-char budget)

If pinned data also produces wrong output, that's likely a logical error: trace each node's output against what you expected. `get_workflow_execution` on the test run gives you the actual emitted data per step, which is the source of truth for what each node did.

### Step 6: read the n8n source

When everything checks out and behavior still seems wrong:

```
github.com/n8n-io/n8n
```

- `packages/nodes-base/nodes/<NodeName>` for built-in nodes.
- `packages/cli/src/...` for execution logic.
- `packages/core/src/...` for workflow runtime.

The behavior of the code is truth.

See `references/FETCHING_N8N_SOURCE.md`.

### Step 7: suspect drift on either side

If steps 1-6 all check out and behavior still doesn't match expectations, version drift is the most likely remaining cause. Two sides drift independently:

<!-- TEMPORARY: when instance metadata tool is added, change asking user to just using the tool -->
- **Their n8n instance version.** Ask. (UI: `Settings → About`, or `GET /rest/settings`.) On older instances, parameters and tools the skill assumes may be missing; on very new ones, parameter shapes or tool names may have moved. Suggest updating to the latest n8n release, or if a fix is rumored or the issue is recent, the latest beta.
- **This skill plugin's version.** These skills drift relative to n8n over time. If the user installed the plugin a while ago, suggest `git pull` (or the plugin manager's update command) on the skills repo. See the README's "Drift" section.

Drift surfaces as: parameter shape mismatches in `get_node_types`, MCP tools that don't exist or carry new parameters, tool descriptions that contradict what the skill teaches, behavior diverging from the skill's claims. When you spot any of those, surface drift explicitly to the user: *"This may be drift between your n8n version and these skills. Can you tell me your n8n version, and when you last updated the skills?"*

If after updating both sides the issue persists, proceed to Step 8.

### Step 8: report or workaround

For confirmed bugs:

- Have the user post a question on https://community.n8n.io
- Surface a clear repro to the user.
- Check n8n GitHub issues. May already be filed.
- If blocking, work around (different node/approach) and note in workflow notes.
- If a fix is in progress, mark workarounds with `<!-- TEMPORARY: ... -->`

## Reference files

| File | Read when |
|---|---|
| `references/PARAMETER_VERIFICATION.md` | Parameters might be misconfigured, need a systematic re-check |
| `references/FETCHING_N8N_SOURCE.md` | n8n behavior contradicts docs, need to read the actual code |

## Anti-patterns

| Anti-pattern | What goes wrong | Fix |
|---|---|---|
| "It should work, are you sure you're doing X?" | Dismisses the user's report, misses real issues | Believe the user. Investigate. |
| Re-running without checking the execution | Same failure twice, no new info | `get_workflow_execution` on the failed run, read the error |
| Assuming docs are accurate when behavior contradicts | Accepting the wrong mental model | Read the source. Behavior is truth |
| Re-implementing logic in a Code node when a configured node fails | Hides the bug, doesn't fix root cause | Diagnose first, only work around when the bug is confirmed |
| Bisecting by deleting nodes randomly | Wastes time | Step through `get_workflow_execution` to find the failed node directly |
| Asking the user to re-screenshot instead of inspecting via MCP | Slow, error-prone | Use `get_workflow_details` and `get_workflow_execution` |
| Calling it "fixed" when you've worked around the bug, not understood it | Bug recurs in slightly different form | Document the cause. If working around, mark with `<!-- TEMPORARY: -->` |
| Declaring a "bug" without asking the user's n8n version or when they last updated the skills | Real cause is often drift, and user updates and the "bug" disappears | Ask both versions before reporting. See Step 7. |

