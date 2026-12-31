# BINDING-CHECK-D 2026-12-28

Binding residual new shapes (binding a/b/c + bind-check judged
faces not redone). Probe temp-only, fake secret, all confirmed
before fix. Judgement stays in the sole authority
`src/common/binding_value.py`. 24-house mockery stays on until
they mock us as 变态真狠; this batch repays "edge-punctuation
identity reads legacy past the probation gate".

## True defects fixed

1. Edge-punctuation identity: `.alice`/`-alice`/`(alice)`/
   `_alice`/`a..b` resolved to nobody and read legacy/promoted
   past the probation gate. Now refused; `llama3:8b`, café,
   email, CJK names stay.
2. Alias faces: garbage `employee_name`/`bot` beside a valid
   `bot_id`, garbage `title`/`goal` beside a valid
   `description`, and conflicting name faces rode other
   consumers. Now every present face must judge. `owner` is
   the owner alias face (bot_patrol reads it): conflict/garbage
   refuses, alias alone is the owner, never ownerless.
3. Verdict shadow keys: shadow `allowed=False` beside exact
   `True` passed the emergency-stop gate; shadow
   `blocked_by`/`mutated` read differently per consumer. Now
   shadow verdict keys fail closed.
4. Fabricated usage: bare positive `tokens_used` with zero
   calls (producer derives it from `usage_total`) and shadow
   usage keys rode the budget record. Now all-zero.
5. Outcome faces: `completed` carrying a non-empty `error`
   face or a different `output` face was a conflicting fake
   success. Now failed.
6. Slip/task shadow faces: shadow `probation_approval_id`
   was ignored and a fresh slip-less consult ran; slip alias
   conflict deferred, alias alone is the slip, garbage primary
   never masked. Shadow `goal_id` read task-less past the
   per-task pause; now invalid.

## Verification

Guard `tests/test_binding_check_d_20261228.py` red 6 -> green 6;
narrow regression binding a/b/c/d + bind-check 29 passed
(`--noconftest`, high load, CI terminal state unverified);
ruff F,E9 clean; premerge script not in sparse tree, not run;
tests zero deleted. Stock bad rows not rewritten/deleted
(Hughes approved deletion needs backup + list + CI-green
round). Deployment note: edge-punctuation bot/owner/goal ids
and shadow verdict/slip/task keys now fail closed.
Unverified: CI terminal state, full conftest, resident old
tree, Windows real machine, real accounts.
