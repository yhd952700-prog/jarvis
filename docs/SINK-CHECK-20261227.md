# SINK-CHECK 2026-12-27

Scope: `src/pipelines/sinks.py` residual bodies.
Pipeline/source/builder/data and pipeline-check-b sink
shapes not redone. Judgement sole authority
`src/common/pipeline_value.py` extended
(`sink_records_or_none`, reusing source URL/header judges).

Probe-proven defects, now fail-closed neutral:

1. APISink accepted `file://` URL and container header
   values; tampered batch_mode/url/method/headers/timeout
   rode through. http(s) only, text headers, re-judged
   on write.
2. MemorySink live nested rows mutation-poisoned store,
   `data` handed out live rows, bare string char-split.
   Deep copies in/out, exact-list store re-judged.
3. MultiSink empty/all-failed reported fake success,
   tampered sink list char-split. Empty rejected,
   all-open/all-write failure raises, re-judged.
4. FileSink txt container content repr (secret) written,
   jsonl partial batch on bad row, tampered mode/path
   raw OSError, bare string wrote chars. Pre-validated
   atomic batch, neutral open/write errors.
5. DatabaseSink factory exception echoed secret raw,
   evil table `__str__` rode SQL path, container values
   crashed mid-commit. Neutral connection failure,
   text-only identifiers, scalar values pre-validated.
6. ConsoleSink tampered format printed record repr,
   non-serializable crashed raw; BaseSink garbage context
   crashed after writing. Re-judged, pre-rendered neutral,
   context judged before any write.

Verification: guard red 6 -> green 6; regression guard +
pipeline-check-b + pipelines + pipelines-deep + csv
246 passed (`--noconftest`, high load labelled, CI
terminal authoritative); ruff F,E9 clean (see journal).

Residual: stock bad rows not rewritten/deleted (Hughes
approved deletion needs backup+list, none deleted here).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real API/DB servers.
