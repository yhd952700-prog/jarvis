# INPUT-CHECK-B 2026-12-28

Input residual new shapes; input first batch, guard a-d and
payload a-d judged faces not redone. Probe temp-only first,
all hit. Judgement stays in the sole authorities
`src/common/input_guard.py` + `src/common/payload_value.py`
(secret shape delegates payload `secret_text`, no local
copy). 24 opponents mockery on until they call us
变态真狠 (Hughes order).

## Defects fixed

1. Valid float tokens refused as oversized: `1` followed by
   5000 zeros `e-5000` (= 1.0), `9`x5000 `e-10000` (tiny),
   `1.000...0` and `0e9999` all refused by the significant-
   digit/exponent cap. Number judgement is magnitude-based
   now: giant integer tokens keep the digit cap, float
   tokens refuse only past the finite range (`1e309`,
   `9e308` still refuse; `1e308`, `5e-324` pass).
2. Element-cap bypass by joined/stray tokens: the greedy
   `+-0123456789.eE` number token swallowed a comma-less
   `[1e1-1e1-...]` array as one element, and stray `:`
   tokens in an array were never counted (`[::::...]`).
   The scan consumes JSON number grammar only, so a
   following `-` starts the next counted token; stray
   colons count like every other stray token.
3. Secret-shaped object key rode storage: a key that is
   itself a credential (`sk-...`, QP `=73k-...`) passed
   scan, `strict_json_ok` and `ensure_json_serializable`.
   Key judgement delegates to payload `secret_text` on
   both faces; ordinary keys (`token_count`, `author`)
   keep.
4. Depth disagreement: scan allows exactly 64 nested
   containers, ensure refused 64 (scalar inside the 64th
   container counted as a 65th level). Depth judgement
   counts containers only; both faces agree at 64/65.
5. `trim_for_error(max_items=0)` still returned the
   truncation-note item for lists; zero items now returns
   an empty list, matching dicts.

## Verification

Guard `tests/test_input_check_b_20261228.py` red 5 before,
green 5 after (with first batch 11 passed). Narrow
regression input/guard/payload batches, `--noconftest`
high-load labelled; terminal state by CI. Ruff F,E9
clean. Premerge script not in sparse tree, not run.
Tests zero deleted.

Residual: stock bad rows not rewritten/deleted (Hughes
approved deletion with backup + list + CI-green round;
this line deleted no data). Deployment: secret-shaped
keys now refuse at scan/strict; joined/stray-token arrays
over the element cap refuse; long-mantissa finite floats
and exactly-64-deep containers accepted. Unverified: CI
terminal state, full conftest, resident old tree, Windows
real machine, real accounts.
