# Context discipline for Bots (S3-4 token efficiency)

Rule: a Bot carries only a summary plus on-demand retrieval -- never a
full history dump, a full knowledge base, or raw logs in its context.

## The discipline

1. **Summary first.** Each Bot's working context contains: its role
   card, the current task statement, and a short running summary of
   what has happened so far (decisions, outputs, open questions).
2. **Retrieve on demand.** Anything beyond the summary is fetched when
   needed through the existing retrieval paths (knowledge retriever,
   audit query, usage ledger drilldown) and only the retrieved slice
   enters the context.
3. **No raw bulk.** Raw logs, full audit chains, full ledgers and
   whole documents never enter a Bot context wholesale. If a slice is
   too large, summarise it first, then carry the summary.
4. **Batch small work.** Small independent tasks are merged into one
   model call via `src.ai.ops_console.BatchMerger` instead of one
   call per task.

## Runtime landing points

- Resident pump dispatch (`src/ai/resident_pump.py`): task items
  handed to a Bot carry the task statement and goal summary; history
  is available through the goal ledger, not inlined.
- Usage-meter label scopes (`src/ai/usage_meter.py`): per-task labels
  keep accounting granular without carrying task content in context.
- Ops drilldown (`src/ai/ops_console.py::drilldown`): Bots and the
  owner retrieve ledger slices by Bot/task/model/Key/time instead of
  loading the whole ledger.
- Weekly token report (`weekly_token_report`): flags
  `high_tokens_per_call` waste points whose correction action is this
  discipline (summaries + on-demand retrieval).

## Acceptance

A Bot prompt assembly that inlines a full history, ledger or log
fails review against this document. The weekly report's waste list is
the standing check that the discipline is holding.
