# Tesseract audit (queue 116) — 2026-12-29

Object: tesseract-ocr/tesseract, ~77k stars (queue snapshot), LSTM OCR
engine (libtesseract + CLI), 100+ languages. Licence Apache-2.0 for
engine and tessdata/tessdata_best/tessdata_fast traineddata (official
manual + tessdata repo LICENSE wording verified via public sources;
Leptonica dependency BSD-style, SBOM item when truly bundled). Code
may be used directly with attribution; this batch learned design
only, copied no code, installed/ran/cloned nothing, touched no
account. Trade is one job Jarvis does, not a singled-out core.

Three piles:
- Already stronger: approval gate / outbound always asks, Space
  isolation, no default model, spend caps, telemetry off, localhost
  binding, ocr_value confidence/box judgements, document parsing
  authority.
- Missing and worth learning (landed): engine and per-language
  .traineddata are separate installs; OEM picks recogniser, PSM page
  segmentation, dpi drives accuracy. Landed
  `ocr_value.judged_ocr_engine_run/ocr_engine_may_run` sole
  authority, stricter than upstream: one OCR engine, traineddata
  only from local registry (remote fetch = outbound download,
  refused), language codes explicit `chi_sim+eng` form, OEM 0-3 /
  PSM 0-13 / dpi 72-600 bounded, confidence floor required,
  garbage reads None and never runs.
- Not learning: whole C++ engine as second OCR authority before
  wiring decision, tessdata_contrib unvetted models, legacy OEM 0
  as default, silent traineddata download, no-confidence-floor raw
  text trust.
- Registered triggers: traineddata registry pinning/checksum
  judgement, per-language accuracy baseline, handwriting/script
  model admission, PDF page-render dpi judgement — when real OCR
  wiring lands.

Seven hats: owner-eyes (judgement is not OCR the owner can use),
opponent author (77k stars, ships everywhere), evidence judge
(guard green only), maintainer-in-a-year (one authority, named
refusals), red team (path-traversal language refused), paying
customer (would not pay for a judgement), roadside dog (no
installable thing). Self-mockery list, promise: real OCR wiring
after backend cutover, estimate 2026-12-31–2027-01-02挂墙 unchanged,
this batch does not repay it. Blind draw: `../etc/passwd` language
and dpi=True garbage both refused/None, guard-covered.

Mockery (60 methods, every completion, incl. working method):
method 2 — theirs reads printed text in 100+ languages on any OS
today; Jarvis landed an admission judgement, real OCR not wired
into the owner's day. Method 1 — ~77k stars Apache-2.0 install-and-
run vs CI red / real backend not connected / Windows unverified /
no formal package / Release zero: old four all owed. Working
method: audit judgements keep stacking bricks, claim format was
wrong once and fixed by the worker, ci-watch report still owed.
Method 23 — theirs downloads and runs, Jarvis downloads air.
Method 29 — OCR sits level with booking flights, chatting, trade;
none truly wired.

Verification: guard red ImportError first, then green 5; narrow
regression tesseract+playcanvas 10 passed (--noconftest labelled,
terminal state is CI's); ruff F,E9 clean. test_ocr_check_20261226
collection fails in sparse tree (src.ocr not checked out) — existing
environment gap, not this batch. Unverified: CI terminal, full
conftest, real OCR wiring, Windows real machine, upstream runtime,
Hughes visual check.
