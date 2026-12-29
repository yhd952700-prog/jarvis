# Surya audit (queue 119, 2026-12-29, takeover)

datalab-to/surya ~2.1万星 (queue snapshot), document
OCR/layout/reading-order/table recognition, 90+ languages,
single VLM ~689M params. Licence split verified from
public sources: code Apache-2.0 (usable with attribution);
model weights modified OpenRAIL-M (research/personal/
<$5M revenue or funding free, above that paid, no use
competing with the Datalab API) -- weights restricted,
learn only, never taken; real adoption needs per-weight
card check + Hughes high-risk licence ruling. LICENSE
original text not read verbatim (labelled unverified).
Design learned only, no code/weights copied, not
installed/run/cloned, no real accounts/documents.
Trade is one job Jarvis does, not a core.

## Three piles
- Already stronger: approval gate/outbound always asks,
  Space isolation, no default model, spend caps, telemetry
  off, localhost binding, OCR pipeline/engine/batch
  admission judgements (queues 115-117), document parsing
  judgements.
- Missing, worth learning (landed): layout analysis
  admission `ocr_value.judged_layout_analysis /
  layout_analysis_may_run` sole authority -- block labels
  registry-only, reading order a total order (no dup/gap),
  table HTML whitelist table/tr/th/td + colspan/rowspan
  only (script/event attrs refused), weights licence named
  and inside threshold (Apache never claimed for weights),
  competing use refused, model pinned local, unapproved
  download refused, pages bounded, garbage None never runs.
- Not learning: whole VLM as second OCR/document
  authority, weights installed without licence check,
  hosted Datalab API sending documents out, inference
  backend (vLLM/Docker) auto-started.
- Trigger register: block confidence floor, reading-order
  reconciliation, table geometry (row/col coords) version
  judgement -- at real layout wiring.

## Verification
Guard red ImportError -> green 5; narrow regression
surya+umi+tesseract+paddleocr 20 passed (--noconftest
labelled, CI terminal decides); ruff F,E9 clean; blind
draw pages=500 run, div table / gapped order / pages=0
named refusals.

## Seven hats / self-mockery / promise / blind draw
Owner-double: a judgement is not layout reading.
Opponent author: Surya ships one model that truly reads.
Evidence judge: only guard-green accepted, not wiring.
Maintainer in a year: registry labels need versioning.
Red team: script tag and onclick both refused.
Paying customer: will not pay for a judgement.
Roadside dog: can see nothing is installed.
Promise: real layout wiring after backend switch;
backend estimate 2026-12-31 to 2027-01-02 on the wall,
this batch does not repay it. Blind draw above.

## Mockery (60 methods, every completion, incl. working method)
Method 2: theirs truly reads layout/tables/reading order
and emits HTML; Jarvis repays one judgement, real layout
reading not wired to the owner's day. Method 1: ~2.1万星
Apache code installs and reads, against CI red / real
backend not connected / Windows unverified / no formal
package / Release zero -- old four all owed. Working
method: first line stopped by execution-risk check,
takeover hit disk quota building a fresh tree and reused
a merged clean tree after recycling three; judgement
bricks stack, wiring does not. Method 23: theirs pip
installs and runs, Jarvis download clicks air. Method 29:
reading layout, booking flights, chatting and trade are
the same level of job, none truly wired.

Unverified: LICENSE original verbatim, CI terminal, full
conftest, real layout wiring, Windows real machine,
upstream runtime, Hughes visual check.
