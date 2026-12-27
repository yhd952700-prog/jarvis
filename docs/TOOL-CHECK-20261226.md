# TOOL-CHECK 2026-12-26

Scope: production tool registry/router (`src/ai/tool_registry.py`) and the
base tool framework/executor (`src/ai/tools/base.py`, `executor.py`) shape
judgement. MCP preset/bridge judgement (mcp-check), shell/capability/grant
judgement and batch execution shape (batch-check) were not redone; probes
first proved each defect below. Sole authority: `src/common/tool_value.py`
(delegates label/timeout to `catalog_value`, single-line/entries to
`policy_value`).

## True defects fixed
1. Permission checker returning `"false"` bool()-read as allowed; tool
   returning `{"success": "false"}`/`0` recorded as successful action.
   Now only true `True` opens a gate / reports success.
2. Non-mapping inputs read `{}` and the tool executed anyway; garbage
   tool/capability ids crashed (`unhashable`) or repr-rode into errors.
   Now shape garbage fails closed, fn never runs, ids are judged labels.
3. Registered `Tool` stayed a live alias: holder could mutate fn/permission
   after approval and execute the hijacked definition; `get()` likewise.
   Registry now stores and returns judged copies; re-registering refreshes
   and resets lifecycle to REGISTERED (re-approve, MCP refresh contract).
4. Tool shape garbage rode in: list name/capability/permission, bare-string
   dependencies, banana risk, non-callable fn, list schema all validated.
   Construction now judges (empty name/description/capability and fn=None
   stay constructible; lifecycle validate() refuses incompleteness).
5. Timeout garbage: NaN/inf/negative/`True`/`"5"` accepted (inf waits
   forever), env NaN clamped weirdly. Now true finite (0,600] or raise;
   env garbage falls back to default.
6. Schema validation fail-open: unknown type passed anything, bare-string
   enum substring-matched, bare-string required split into characters,
   list required key crashed, `additionalProperties: "false"` ignored,
   NaN passed number. Now all fail closed; enum membership is strict-type.
7. Audit digest crashed on cyclic inputs (after fn ran); sensitive keys as
   a bare string split into characters and the secret leaked into the
   error. Digest is cycle-safe/bounded; a bare string is one key.
8. Base framework: `ParameterSchema` required="false"/choices="abc"/
   invalid pattern/list name/string type crashed or substring-matched,
   NaN passed bounds; `ToolResult(status="success")` read ok then crashed
   `to_dict`; BaseTool wrapped in-band `success: false` as success.
   Construction judges; in-band failure propagates.
9. Executor: list task/tool names crashed, negative/bool top_k sliced
   weirdly, NaN timeout joined forever-ish, stats str()-ified unbounded
   payloads. All judged/bounded; garbage reads empty/failure.

## Residuals
- Stored bad rows are read-judged, not rewritten (deleting data needs
  Hughes approval).
- The two registries (production `tool_registry` vs base framework) remain
  separate surfaces with separate lifecycles; merging them is a replacement
  batch, not done here.
- Unverified: CI terminal, full conftest, resident old tree, real MCP/
  plugin tool accounts.
