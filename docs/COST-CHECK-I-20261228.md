# COST-CHECK-I 2026-12-28

Residual shapes only; cost a-h judged faces not redone.
Sole authority `src/common/cost_value.py`; colon/encoded
shadow delegates grant authority, sensitive metadata keys
delegate auth authority, split-secret delegates grant.

## Defects fixed (probe-proven, temp dir only)
1. Encoded/ADS/edge identity labels (`alice%3aads`,
   `%61lice`, `alice%2fbob`, `alice:ads`, `alice::$DATA`,
   `alice::bob`, `::alice`, `.alice`, `alice-`, `a..b`)
   rode policy/provider/model/space faces as second
   identities beside the bare name. Now refused;
   `llama3:8b`/`gpt-4.1`/`openai/gpt-4`/`read:docs`/café/
   Chinese/spaced names/`100% coverage` kept.
2. Tracker metadata carried separator-split secrets and
   csrf/jwt/session_id/cookie/signature keys into JSON
   export; case-shadow duplicate keys rode as two keys.
   Now dropped recursively, first shadow key wins,
   `author` kept.
3. CLI budget/alert stamps accepted far-future (9999)
   and ancient (0001) created/triggered times. Now
   outside [2000, now+7d skew] refuses.

## Verification
Guards `tests/test_cost_check_i_20261228.py` red 4 ->
green 5. Narrow regression cost a-i 51 passed
(`--noconftest`, high-load labelled; terminal state is
CI's). Ruff F,E9 clean. Premerge script not in sparse
tree, not run, stated honestly. Tests zero deletion.

Residual: stock bad rows not rewritten/deleted (Hughes
approved deletion needs backup+list+CI-green round).
Unverified: CI terminal state, full conftest, resident
old tree, Windows real machine, real settlement.
