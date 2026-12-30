The preprocessing script does NOT produce a domain graph — it produces **raw material** (file tree, entry points, exports/imports) so the domain-analyzer agent can focus on the actual domain analysis instead of spending dozens of tool calls exploring the codebase. Think of it as a cheat sheet: cheap Python preprocessing → expensive LLM gets a clean, small input → better results for less cost.

1. Run the preprocessing script bundled with this skill, passing `$PROJECT_ROOT` from Phase 0:
   ```
   python ./extract-domain-context.py "$PROJECT_ROOT"
   ```
   This outputs `$UA_DIR/intermediate/domain-context.json` containing:
   - File tree (respecting `.gitignore`)
   - Detected entry points (HTTP routes, CLI commands, event handlers, cron jobs, exported handlers)
   - File signatures (exports, imports per file)
   - Code snippets for each entry point (signature + first few lines)
   - Project metadata (package.json, README, etc.)
2. Read the generated `domain-context.json` as context for Phase 4
3. Proceed to Phase 4

### Phase 3: Derive from Existing Graph (Path 2)

Read `$PLUGIN_ROOT/skills/graph-retrieval.md`. For focused questions about an
entry point, entity, or business rule while deriving domains, run
`node "$PLUGIN_ROOT/scripts/query-graph.mjs" --project "$PROJECT_ROOT" --
"<question>"`. Include freshness warnings and pass relevant retrieved evidence,
`PROJECT_ROOT`, and `PLUGIN_ROOT` to the domain analyzer along with the complete
graph context below. A ranked query does not establish domain coverage.

1. Read `$UA_DIR/knowledge-graph.json`
2. Format the graph data as structured context:
   - All nodes with their types, names, summaries, and tags
   - All edges with their types (especially `calls`, `imports`, `contains`)
   - All layers with their descriptions
   - Tour steps if available
3. This is the context for the domain analyzer — no file reading needed
4. Proceed to Phase 4

### Phase 4: Domain Analysis

1. Read the domain-analyzer agent prompt from `$PLUGIN_ROOT/agents/domain-analyzer.md`
2. Dispatch a subagent with the domain-analyzer prompt + the context from Phase 2 or 3
3. The agent writes its output to `$UA_DIR/intermediate/domain-analysis.json`

### Phase 5: Validate and Save

1. Keep the generated candidate at `$UA_DIR/intermediate/domain-analysis.json`. The compiled-core preflight in Phase 0 must have succeeded; a missing or stale build stops publication without changing the candidate or baseline.
2. Publish through the bundled helper:
   ```bash
   node "$PLUGIN_ROOT/skills/understand-domain/domain-curation.mjs" apply \
     --dir "$UA_DIR" --root "$PROJECT_ROOT" \
     --input "$UA_DIR/intermediate/domain-analysis.json" \
     --note "capture before /understand-domain"
   ```
   The helper validates the candidate and the current saved files using the core schema, checks hierarchy and reference integrity, captures pending manual edits, and merges them with the candidate. Only the helper writes `domain-graph.json`, `domain-graph.generated.json`, and `domain-curated.json`. Keep the live graph intact until this command succeeds.
3. If the command fails, stop publication and keep the candidate and all existing files. Correct the reported input or reference problem before retrying. A pending transaction requires the recovery procedure below. Do not continue to cleanup or dashboard launch after failure.
4. Report the successful result, including:
   - `adoptedLegacy`: an existing graph had no generated baseline. Its complete contents are protected as curated analysis, including existing project metadata. The fresh generated baseline is saved separately for review.
   - `possibleDuplicates`: generated flows or domains may describe a curated node under another ID. Keep both until a person reconciles their identities.
   - `needsReview`: a protected code location is missing, outside the project, or beyond the current file length. Preserve the node and its `needs-review` tag.
   - `backup`: a durable transaction record containing the exact previous and newly published files.
5. After successful publication, run `node "$PLUGIN_ROOT/scripts/preserve-worktree-artifacts.mjs" "$PROJECT_ROOT"`. For a linked worktree, report the immutable archive path under Git's common directory. It survives worktree removal without replacing the main checkout's graph. If preservation fails, report the error and keep the worktree and published files intact. Then clean up `$UA_DIR/intermediate/domain-analysis.json` and `$UA_DIR/intermediate/domain-context.json`.

### Curated analysis (manual deep dives)

Locate the relevant domain, flow, or step with
`node "$PLUGIN_ROOT/scripts/query-graph.mjs" --project "$PROJECT_ROOT" --graph domain -- "<question>"`.
Then run the same helper with `--mode explain -- "<node-id>"` for its complete
neighborhood. Use these IDs and relationships as evidence when editing, and
apply the curation commands below to preserve ownership.

Manual improvements are stored in `$UA_DIR/domain-curated.json` together with the generated baseline, the last published graph, field edits, deletions, and ownership information:

- After editing `domain-graph.json`, run `node "$PLUGIN_ROOT/skills/understand-domain/domain-curation.mjs" capture --dir "$UA_DIR" --root "$PROJECT_ROOT" --note "<what changed>"`. Phase 5 also captures pending edits automatically. The first capture can adopt a graph without a baseline.
- A capture records changes since the last published graph. Repeated captures leave generated fields under generator control. Curated fields, nested metadata, removed fields, deleted nodes, and deleted edges survive later regenerations. Restoring an edited value to the current generated baseline releases that edit.
- List fields retain manual additions, removals, and ordering while accepting new generated items. Removal records survive a generator temporarily omitting an item.
- Editing a flow or its step membership protects its full ordered step list and step contents. Editing an individual step protects its parent flow, domain, and connecting edges. Curated edges retain their endpoints. Generation cannot silently discard these references.
- `node "$PLUGIN_ROOT/skills/understand-domain/domain-curation.mjs" status --dir "$UA_DIR"` reports ownership and whether the live graph matches the last publication. Repeating `apply` without a candidate is a no-op when it is already published; new generated output must use `--input`.
- Commit `domain-graph.json`, `domain-graph.generated.json`, and `domain-curated.json` together. The baseline copy must match the baseline stored in curated state. Keep `.domain-curation-history/` while its backups are needed; the helper does not automatically delete history.

### Interrupted publication

The helper stages all three files in `.domain-curation-transaction/`, writes each through a synced temporary file and rename, and publishes `domain-graph.json` last. Dashboard and viewer readers consume this complete graph file and see either the previous graph or the new graph. Commands that require the full curation state refuse to run while a transaction is pending.

After the original publication process has stopped, complete a pending transaction with:

```bash
node "$PLUGIN_ROOT/skills/understand-domain/domain-curation.mjs" recover --dir "$UA_DIR"
```

Recovery accepts files matching the recorded previous or next contents. If a person has edited a file since staging, recovery stops and preserves that edit and the transaction record. Preserve and reconcile the edit before retrying recovery. A successful transaction moves into `.domain-curation-history/` with its complete before and after contents. Corrupt JSON, unsupported state versions, and inconsistent baselines require repair of the saved files; they are never treated as absent curation.

### Phase 6: Launch Dashboard

1. Auto-trigger `/understand-dashboard` to visualize the domain graph
2. The dashboard will detect `domain-graph.json` and show the domain view by default
3. Answer domain follow-up questions using `scripts/query-graph.mjs --graph domain`
   as described in `skills/graph-retrieval.md`; the domain query works even when
   no structural graph exists.