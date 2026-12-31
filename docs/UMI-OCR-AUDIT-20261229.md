# Umi-OCR audit (queue 117, 2026-12-29)

hiroi-sora/Umi-OCR ~4.8万星 (queue snapshot), offline OCR
desktop (screenshot/batch/document, QR, formula plugin).
Licence MIT (public sources multi-verified; engine plugins
PaddleOCR-json/RapidOCR-json and models separate licences,
SBOM itemised at wiring). Design learned only, no code
copied, not installed/run/cloned, no real accounts/files.
Trade is one job Jarvis does, not a core.

## Three piles
- Already stronger: approval gate/outbound always asks,
  Space isolation, no default model, spend caps, telemetry
  off, localhost binding, OCR line/confidence/box sole
  authority in ocr_value, document parsing judgements.
- Missing, worth learning (landed): offline OCR batch
  admission `ocr_value.judged_offline_ocr_batch /
  offline_ocr_batch_may_run` sole authority -- local engine
  only, network upload refused, Space-bound, batch
  1..10000 bounded, ignore areas relative rects validated
  (whole-block-inside rule noted), layout reading-order
  named, double-layer PDF only from PDF source, per-line
  confidence always reported, HTTP loopback/none only,
  garbage None never runs.
- Not learning: whole Qt desktop as second console
  authority, plugin engines whole-package, HTTP API beyond
  loopback, QR payload auto-open, formula plugin default.
- Trigger register: engine plugin admission (pinned +
  checksum), model language pack admission, searchable
  PDF hidden-layer alignment proof, screenshot capture
  consent judgement -- at real OCR wiring.

## Verification
Guard red ImportError -> green 5; narrow guard only
(--noconftest labelled, CI terminal decides; legacy
test_ocr_check collection fails in sparse tree missing
src/ocr, pre-existing env issue not this batch); ruff
F,E9 clean; blind draw bad-ignore/unknown-output named
refusals, good runs.

## Mockery (60 methods incl. working method)
Umi-OCR recognises real screenshots/PDFs offline today,
49k stars, unzip and run; Jarvis lands one more judgement
brick, real OCR not wired into owner's day. Old four all
owed: CI red, real backend not connected, Windows
unverified, no formal package/Release zero. Working
method: audit judgements pile into a mountain, dispatch
collisions靠工人让位, ci-watch report owed. Seven hats
worn, self-mockery list here, promise: real wiring after
backend switch (estimate 2026-12-31..2027-01-02 on wall,
not repaid by this batch), blind draw done.

Unverified: licence text verbatim, CI terminal, full
conftest, real OCR wiring, Windows, opponent runtime,
Hughes check. Queue next 118 EasyOCR.
