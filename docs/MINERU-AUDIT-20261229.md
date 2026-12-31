# MinerU audit 2026-12-29

Object: opendatalab/MinerU, document parsing engine (PDF/Office/image
to Markdown/JSON), ~8.6万星 queue snapshot, v4.5 Dec 2026.
LICENSE.md verbatim verified: MinerU Open Source License =
Apache License 2.0 plus additional terms (commercial licence required
above 100M MAU or USD 20M monthly revenue; online services based on
MinerU must prominently indicate MinerU use; breach terminates the
licence automatically). Custom restricted terms: design learned only,
no code copied, no attribution/threshold obligation taken on.
Static audit of public README/LICENSE text only; not installed, not
run, no real document/account/site touched; temporary clone cleaned.

## Three piles
- Already stronger: approval gates, Space isolation, ingest/document/
  OCR shape sole authorities, secret handling, no default model,
  local-first with egress consent naming recipients (Freefall batch).
  MinerU remote parsing / hosted demo paths send documents out;
  Jarvis refuses by default.
- Missing and worth learning (landed): parse tier judgement and
  bounded page-window reading. MinerU tiers: flash reads the text
  layer, basic adds small OCR/formula/table models on CPU,
  standard/advanced need a vision model on GPU; office/web native
  formats flash only; long PDFs read in page windows (default first
  10 pages) with an exact continuation cursor. Jarvis had no such
  authority: a scanned PDF on a text-layer tier would silently
  return empty text, a GPU tier without GPU would fail late or
  silently downgrade. Landed in ingest sole authority
  src/common/ingest_value.py: judged_parse_tier / parse_tier_may_run
  (exact tier/kind/bool flags; office/web flash only; scanned/image
  never flash; standard/advanced require exact GPU availability;
  garbage reads None, mismatch refused never downgraded) and
  judged_page_window (exact ints, window capped at 100, exact
  continuation cursor, garbage never defaults to whole document).
- Not learned: MinerU code/weights under its custom licence terms,
  remote/cloud parsing default, Gradio demo surface, benchmark
  score as reliability, auto tier selection that does not check
  GPU memory (their known gap; Jarvis judgement refuses instead),
  skill-stub distribution channel.

## Registered triggers
- Block-level citation locator (doc/page/block) when real document
  library connects; judgement only now, no fake library.
- Reading-order / header-footer stripping judgement when real
  parser backend is chosen (Docling/MarkItDown audits in queue).
- Table/formula fidelity check against original page before
  quoting numbers, when parse output feeds answers.

## Mockery repayment (world authors, point by point)
1. "Scanned PDF on text-layer tier returns empty and you call it
   parsed" -- repaid this batch, flash refused for scanned/image.
2. "GPU tier without GPU silently downgrades or dies late" --
   repaid, exact GPU availability required up front.
3. "Long document dumped whole into context" -- repaid at
   judgement layer, bounded window plus exact cursor; real parser
   wiring still owed.
4. "8.6万星 parser ships four tiers and a document library; your
   document stack is judgement layers, CI red, real backend
   unconnected, Windows unverified, no formal package" -- still
   owed, honestly.

## Verification
Guard tests/test_mineru_audit_20261229.py red (ImportError) then
green 4 passed; narrow regression 12 passed with graphiti/ego-lite
audit guards, --noconftest labelled (ingest/ocr guard collection
needs src.knowledge/src.ocr absent in sparse tree, baseline);
ruff F,E9 clean; premerge script absent in sparse tree, not run.
Unverified: CI terminal, full conftest, Windows real machine,
MinerU runtime, real document parsing, Hughes visual check.
