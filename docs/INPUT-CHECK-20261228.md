# INPUT-CHECK 2026-12-28

Input residual shapes; guard a/b/c and payload a/b/c judged
faces not redone. Probe temp-only first, all hit. Judgement
stays in `src/common/input_guard.py` (label single-line
delegates payload `clean_label`, no local copy). 24 opponents
mockery on until they call us 变态真狠 (Hughes order).

## Defects fixed

1. Unicode digit infinite loop: a fullwidth/Arabic-Indic/
   superscript digit value satisfied `str.isdigit` but the
   ASCII token scan advanced zero chars — `scan_json_shape`
   hung forever in the gateway pre-parse gate. Number branch
   is ASCII-only now; stray tokens count and terminate.
2. Comma-less element-cap bypass: `[1 1 1 ...]` 200k values
   and a 100k-key comma-less object passed the 32768 element
   cap, and `{"a":1 "a":2}` skipped the duplicate-key check.
   Elements now count at discrete value/member starts,
   comma or not; object key position is judged with or
   without the comma.
3. `field_label_from_info` newline/tab title rode error
   labels past `clean_label` (log injection); candidate
   judgement delegates to `clean_label`, next candidate or
   fallback wins. `value_error` tab likewise refused.
4. Underflow false positive: `1e-9999` and `0.000...1`
   (5000 fraction zeros) were refused as oversized.
   Significant digits and positive exponent judge overflow;
   giant integers keep the digit cap.

## Verification

Guard `tests/test_input_check_20261228.py` red 5 + hang
timeout before, green 6 after. Narrow regression guard
b/c + payload b/c/guard 33 passed (`--noconftest`, high
load; terminal state by CI).

Residual: stock bad rows not rewritten/deleted (Hughes
approved deletion with backup + list + CI-green round).
Deployment: comma-less containers over the element cap and
duplicate keys without commas now refuse at scan; tiny
underflow numbers accepted. Unverified: CI terminal state,
full conftest, resident old tree, Windows real machine,
real accounts.
