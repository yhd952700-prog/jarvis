# PIPELINE-CHECK-B 2026-12-27

Scope: `src/pipelines` source/sink residual bodies (non-CSV).
Base/builder (pipeline-check, builder-check), CSV shapes
(csv-check), transforms/aggregation/validation bodies (their own
judgement authorities) not redone. Judgement sole authority
`src/common/pipeline_value.py` extended, delegating text to
`failure_value`.

Probe-proven defects, now fail-closed neutral:

1. `batch_size=0`/negative made `process` loop forever
   (has_more true, empty batch); string crashed arithmetic.
   Positive bounded int only, both sources and DatabaseSink.
2. Container file_path/file_format/json_path/url/method crashed
   raw (basename/lower/slice/upper); secret format/path/table
   echoed in stage names and errors. Judged shapes, neutral
   names/errors, type-name-only exception echo everywhere.
3. Bare-string params/headers/pagination rode then crashed
   (`dict()`/`.get`); `max_pages="2"` crashed comparison;
   garbage timeout rode. Mappings/counts/timeout judged.
4. StreamSource bare string char-split into records, non-iterator
   crashed, non-dict rows passed through. Iterator judged,
   rows wrapped/copied. MemorySource tuple wrapped whole,
   live rows mutation-poisoned; tuple judged, copies stored/read.
5. BaseSink bare-string input char-split into MemorySink and
   passed through as fake success; non-list store crashed;
   live records poisoned store. Records judged copies.
6. FileSink garbage mode echoed in ValueError, garbage indent
   rode; DatabaseSink garbage batch, non-dict rows crashed,
   mismatched columns silently dropped/errored raw; APISink
   `batch_mode="false"` truthy, garbage timeout/status crashed
   or echoed; ConsoleSink garbage format/stream silently
   fell back, `pretty_print="false"` truthy. All judged.
7. MultiSink bare sink crashed, `fail_fast="false"` truthy,
   garbage written count crashed max, child errors echoed
   secrets to log/error, fail-fast open leaked already-opened
   sinks. Judged list/flag/count, neutral logs, opened closed
   on fail-fast.

Verification: guard red 8 -> green 8; regression guard +
pipeline-check + pipelines + pipelines-deep 241 passed
(`--noconftest`, high load labelled, CI terminal authoritative);
ruff F,E9 clean.

Residual: stock bad rows not rewritten/deleted (Hughes approved
deletion needs backup+list+CI-green round, none deleted here).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real accounts/API/DB servers.
