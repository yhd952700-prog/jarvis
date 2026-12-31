# Unstructured audit 2026-12-29

Object: Unstructured-IO/unstructured, document partitioning into
typed elements (Title/NarrativeText/ListItem/Table) with
page/coordinate metadata, strategies auto/fast/hi_res/ocr_only,
chunk_by_title. Not named in QUEUE 1-146; patrol addition assigned
by main line, no duplicate. LICENSE.md verbatim verified: Apache
License Version 2.0. Code may be used directly with notice
retained; this batch learned design only, no code copied. Static
audit of public LICENSE/README text only; temporary clone cleaned,
not installed, not run, no real document/account touched. Hosted
platform/API is commercial. Trade is only one of the jobs Jarvis
does, not a core; audited as general document capability.

## Three piles
- Already stronger: approval gates / outbound always asks, Space
  isolation, egress consent, no default model, telemetry default
  off, parse-tier + page-window (MinerU) and markdown route
  (MarkItDown) judgement, local-first. Their telemetry is ON by
  default: import ping plus per-partition ping, opt out by env
  before import; Jarvis refuses by default.
- Missing and worth learning (landed): partition strategy
  judgement. Fast reads the text layer only, so a scan silently
  returns empty; table structure only comes from hi_res; auto
  picks per document. Jarvis had no such authority. Landed in
  ingest sole authority src/common/ingest_value.py:
  judged_partition_strategy / partition_may_run (exact
  strategy/kind/flags; telemetry not exact-disabled reads
  refuse_telemetry; fast without text layer reads
  refuse_no_text_layer; tables without hi_res read
  refuse_table_needs_hi_res; auto resolves ocr_only/hi_res/fast
  deterministically; garbage reads None, never a default).
- Not learned: whole partition stack as second document authority
  (real parser choice still to be measured against
  MarkItDown/MinerU/Docling), hosted API/platform default,
  telemetry default-on, element catalogue wholesale, benchmark or
  star count as reliability.

## Registered triggers
- Element provenance judgement (page/coordinate/parent heading
  required before an element may feed answers) when document
  library connects.
- Chunk boundary judgement (by_title never crosses section,
  tables split out) when retrieval chunking connects.
- Real partitioner wiring choice measured on owner documents.

## Mockery repayment (60 methods, point by point)
1. [method 2] Theirs partitions PDF/Office/HTML/email/image into
   typed elements with coordinates today; Jarvis only had parse
   and conversion judgement, no strategy verdict -- repaid this
   batch, real partitioner still owed.
2. [method 25] Their library phones home on import by default;
   Jarvis now refuses unless telemetry exact-disabled -- stance
   stronger, real wiring unproven.
3. [method 1] Mature releases, pip install and it runs vs CI red,
   real backend unconnected, Windows unverified, no formal
   package, Release zero -- all still owed, black-fan盯死.
4. [method 3] Owner wants drop a file in, get cited chunks with
   page numbers; Jarvis true document loop not run for the owner
   -- owed.
5. [method 29] Any-job spot check: document Q&A is one job among
   many, same level as booking or chat; none truly connected.

## Verification
Guard tests/test_unstructured_audit_20261229.py red (ImportError)
then green 4 passed; narrow regression with MarkItDown guard
8 passed, --noconftest labelled, terminal state by CI; ruff F,E9
clean. Unverified: CI terminal, full conftest, real
partitioner/documents, Windows real machine, upstream runtime,
Hughes visual check.
