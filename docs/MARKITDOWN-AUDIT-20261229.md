# MarkItDown audit 2026-12-29

Object: microsoft/markitdown, files/office documents to Markdown,
205,330 stars, 25 releases (live snapshot 2026-12-29).
LICENSE verbatim verified: MIT License, Copyright (c) Microsoft
Corporation. Code may be used directly with notice retained; this
batch learned design only, no code copied. Static audit of public
LICENSE/README/source layout; temporary clone cleaned, not installed,
not run, no real document/account touched. Trade is only one of the
jobs Jarvis does, not a core; audited as general document capability.

## Three piles
- Already stronger: approval gates / outbound always asks, Space
  isolation, egress consent naming recipients, no default model,
  parse-tier + page-window judgement (MinerU batch), secret handling,
  local-first. MarkItDown performs I/O with process privileges and
  its captioning/transcription/Azure routes send documents out;
  Jarvis refuses by default.
- Missing and worth learning (landed): markdown conversion route
  judgement. MarkItDown: per-format converters, plugins disabled by
  default, narrowest convert_* entry (stream/local before url),
  cloud routes web-hosted. Jarvis had no such authority: a url or
  Azure route could fetch/send a document out without an egress
  verdict, an untrusted plugin could be enabled silently. Landed in
  ingest sole authority src/common/ingest_value.py:
  judged_markdown_conversion / markdown_conversion_may_run (exact
  format/source/bool flags; local/stream known format runs local;
  url source or cloud route without exact egress consent reads
  refuse_no_egress, never silently local; untrusted plugin reads
  refuse_untrusted_plugin; garbage reads None).
- Not learned: whole converter stack as second document authority
  (real parser choice still to be measured), Azure cloud default,
  plugin catalogue wholesale, LLM captioning default, benchmark or
  star count as reliability.

## Registered triggers
- Real converter wiring (MarkItDown itself is MIT and a candidate)
  when document library connects; judgement only now.
- ZIP iteration bounds (entry count/size, nested archives) when
  archive ingest connects.
- Output fidelity check (headings/tables/links preserved) before
  converted text feeds answers.

## Mockery repayment (60 methods, point by point)
1. [method 2] Theirs converts PDF/Word/Excel/PPT/HTML/ZIP/EPub to
   Markdown today; Jarvis only had parse judgement, no conversion
   route verdict -- repaid this batch, real converter still owed.
2. [method 25] Their captioning/transcription/Azure send documents
   out; Jarvis now refuses without egress consent -- stance stronger,
   real wiring unproven.
3. [method 1] 205k stars, 25 releases, pip install and it runs vs
   CI red, real backend unconnected, Windows unverified, no formal
   package, Release zero -- all still owed, black-fan盯死.
4. [method 3] Owner wants drop a file in, get clean text with
   evidence; Jarvis true document loop not run for the owner -- owed.

## Verification
Guard tests/test_markitdown_audit_20261229.py red (ImportError) then
green 4 passed; narrow regression with MinerU guard 8 passed,
--noconftest labelled, terminal state by CI; ruff F,E9 clean.
Unverified: CI terminal, full conftest, Windows real machine,
MarkItDown runtime, real document conversion, Hughes visual check.
