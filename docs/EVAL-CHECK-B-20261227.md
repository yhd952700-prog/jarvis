# EVAL-CHECK-B 2026-12-27

Scope: llm-eval verdict backfill residual -- validate /
finalize / require_space / record_fields consumption in
src/evaluation/llm_eval.py. Envelope/build/unwrap/client/
sidecar (eval-check 20261227), ledger/aggregator/sizing
(20261226), metrics verdict (metrics-check-d) already
judged, not redone. TS core untouched. Probe: fake judge +
fake metric classes, tmp only.

Probe-proven defects: metric_match -1 wrapped the last
metric class, True read 1, 99/str/container crashed;
non-dict/None verdict AttributeError; unknown error key
KeyError, container error/code TypeError, unknown code
echoed raw; use_name="false" read true; record cuts huge
stored >128 chars, negative wrapped the slice, bare-string
/short cuts crashed; negated_match with negation not
applying silently zeroed the score.

Fix: eval_value.eval_verdict_or_none sole authority --
plain dict, exact keys, per-method error/code sets (never
both), success extras equal to the facts sent
(metric_match / use_name / cuts), finalize codes consistent
with score/negation/finite facts; garbage fails closed
neutral LlmEvalError, error refill never KeyErrors.

Guard tests/test_eval_check_b_20261227.py red 4 -> green 4.
Regression eval a/b + dual llm_eval + opik 19 passed /
1 skipped (--noconftest labelled, CI terminal decides).

Residual: stock bad rows not rewritten/deleted (Hughes
approved deletion needs backup+list+CI-green round; none
deleted here). Unverified: CI terminal, full conftest,
resident old tree, true sidecar, Windows, real accounts,
true opik scoring (absent locally, skipped).
