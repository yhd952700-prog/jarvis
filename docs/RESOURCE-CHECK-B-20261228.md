# RESOURCE-CHECK-B 20261228

Resource residual shapes, second batch; resource first batch
(alloc id, stats/utilization inf, get_usage snapshot, evil
weight, pressure malformed-verdict keys, fullwidth heavy) and
quota/limit/pressure judged surfaces not redone. Probe first
(temp only), guard `tests/test_resource_check_b_20261228.py`
red 3 -> green 3, TS guard in
`sidecar/src/resource-steward.test.ts`. Judgement stays with
existing authorities: TS resource-steward core (pressure /
throttle verdicts), limit_value / money_amount (quota numbers).

Defects fixed:
1. Pressure verdict values unchecked: a string "false"
   sampling flag read truthy and returned conservatively
   normal on a 99% machine; garbage level/pending values
   were returned and stored (downstream reads an unknown
   level as normal; a secret-shaped level echoed in reason);
   a verdict claiming sampling available after a failed
   sample crashed pressure() despite its never-throw
   contract. Exact value types plus sampling consistency,
   else fail closed strained.
2. Throttle garbage decisions returned verbatim ("RUN!!",
   fullwidth shadow "defer"); downstream honours only exact
   defer/slow, so heavy work ran full-speed. Exact decisions
   only, first leg may only short-circuit light work to run,
   anything else defers.
3. account_spend/commit used bucket overflowed to inf for
   huge buckets; an inf bucket can never release. Saturates
   finite at 1e308.
4. TS core: invisible-filler / enclosing-mark / combining /
   Cyrillic-Greek homoglyph / separator spellings of "heavy"
   ("hea-vy", "heavy.") read normal and dodged the throttle.
   Fold to one ASCII identity before the alias lookup;
   unknown words still read normal, "notheavy" unchanged.

Validation: guard 3 passed; TS steward tests 9 passed;
narrow regression resource first batch + steward + dual-engine
steward + resource kernel 64 passed (`--noconftest`, high load
labelled, CI is terminal; one differential case rerun in-tree
after an extraction-path artifact); ruff F,E9 clean; tests
zero deleted; premerge script not in tree, not run honestly.
Residual: stored bad rows not rewritten/deleted (Hughes
approved deletion needs backup+list+CI-green round).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real psutil sampling under load.
