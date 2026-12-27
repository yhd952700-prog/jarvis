# SOURCE-CHECK 2026-12-27

Scope: `src/pipelines/sources.py` residual bodies.
Pipeline/builder/data/dataset/sample and pipeline-check-b
source/sink shapes not redone. Judgement sole authority
`src/common/pipeline_value.py` extended
(`source_url_or_none`/`source_headers_or_none`/
`source_record_copy`).

Probe-proven defects, now fail-closed neutral:

1. `read_batch` garbage size: negative moved Memory position
   backwards and returned rows, string/float crashed raw.
   All five sources judge size; position untouched on garbage.
   Tampered `batch_size` crashed `process`; re-judged, empty
   batch breaks the loop instead of spinning.
2. MemorySource live nested rows mutation-poisoned store and
   caller data; bare string/generator wrapped as fake record.
   Deep copies stored/read; garbage data rejected.
3. StreamSource evil iterator echoed secret raw; close never
   closed underlying generator. Neutral PipelineError,
   underlying close called.
4. FileSource re-open leaked previous handle, detect-format
   failure leaked open file, directory/raw OSError and
   tampered path crashed raw. Close-first, re-judge, detect
   before open, isfile, neutral errors; JSON/XML bounded
   16MiB read.
5. DatabaseSource factory exception echoed secret raw;
   string/mismatched rows silently zip-split/dropped.
   Neutral connection failure, columns/rows judged exact.
6. APISource accepted `file://` URL and container header
   values; pagination `_total_fetched` never updated so
   has-more lied. http(s) only, text headers, last-page-size
   truth, json_body deep copy.

Verification: guard red 7 -> green 7; regression guard +
pipeline-check-b + pipelines + pipelines-deep 240 passed
(`--noconftest`, high load labelled, CI terminal
authoritative); ruff F,E9 clean.

Residual: stock bad rows not rewritten/deleted (Hughes
approved deletion needs backup+list, none deleted here).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real API/DB servers.
