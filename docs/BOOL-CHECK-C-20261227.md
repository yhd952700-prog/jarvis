# BOOL-CHECK-C 20261227

Scope: bool residual exact/secret/unbounded shapes. bool-sweep,
flag-check and bool-check-b judged surfaces not redone.
Probe temp only, all hit.

## True defects fixed
1. Shadow/padded switch spellings read as garbage and landed
   on the caller default: a default-on switch read
   "false<ZWSP>", fullwidth/homoglyph false, "off<CGJ>" and
   whitespace-padded false (incl. env_flag oversized padded
   value reading as unset) as ON; shadow true read OFF under
   a default-off caller. Now the probe word is canonicalized
   (bounded core, edge-whitespace scan without copying
   padding, NFKC, invisible/format/combining dressing
   dropped, homoglyph letters folded) before hashing; the
   word table/verdict stays in the TS core. Surrogates and
   noncharacters stay invalid. truthy_in shares the same
   canonical word.
2. env_parse exact shapes: env_interval_seconds huge int
   minimum crashed OverflowError; env_failfast_int
   minimum_suffix ran str.format attribute access
   ({value.__class__}) and crashed on {0} -- only the plain
   {value} placeholder is honoured; env_str huge default
   rode out verbatim, now bounded.
3. Inconsistent bool consumers: orchestration member
   hidden="false" hid the member from the selection pool
   while count/list faces read exact True only; fleet
   routines first_run_pending="false" read pending while
   sibling flags went through parse_bool. Now exact/parse_bool.

## Verification
Guard tests/test_bool_check_c_20261227.py red 5 -> green 5.
Narrow regression guard+bool-b+flag+bool/flag sweeps+dual
bool+env deadcode five17/21/23: 114 passed / 2 red, of which
five17 _truthy is stash-baseline same red and flag surrogate
expectation restored by keeping surrogates invalid (rerun
guard+flag+bool-b 15 passed). --noconftest high-load
labelled, CI terminal. Ruff F,E9 clean. Tests zero deletions.

Residual: stored bad rows read-judged, not rewritten/deleted
(Hughes deletion batch: backup+list+CI-green round).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real accounts.
