# ACTION-CHECK-B 2026-12-27

Scope: action residual faces — evil-subclass hooks in
`src/common/action_value.py`, tampered automation contracts
(`src/automation/contracts.py`), `AutomationError`/`BlockedError`,
unbounded `Observation`, and gateway automation action/observe
request bodies + backend result/capability/observation faces
(`src/gateway/automation.py`). Prior action-check and
automation-check a/b judged faces were not redone; probes only in
a temp directory proved each defect first. Judgement sole
authority stays `src/common/action_value.py` (error text redaction
delegates to `redaction.redact_text`, gateway detail cleaning to
`automation_value.clean_params`).

## True defects fixed

1. **Evil subclass hooks judged**: an `EvilStr` whose `__eq__`
   always returns True read as `Reversibility.REVERSIBLE` and as a
   valid result status `"banana"`; evil int step, evil float time
   and a `LongStr` lying about `__len__` bypassed caps. Now exact
   types only in enum/status/text/time/step/handle/pid/count/
   bounds, with magnitude caps (time ≤ 2100, bounds/pid/count
   bounded) — a ticket expiring at 1e18 is garbage, not
   never-expire. One existing fixture using 9e18 as a far-future
   ticket now uses the judged 2100 maximum (assertion unchanged).
2. **Tampered contracts**: a frozen `ActionRequest` with params
   replaced by secret/object values fingerprinted happily, and a
   tampered target crashed `fingerprint()`; tampered capability
   crashed `to_dict()`. Now fingerprint re-judges and refuses
   neutrally, capability reads irreversible, window/element/
   observation `to_dict()`/`digest()` re-clean tampered fields.
3. **Unbounded observation**: 5000 windows rode through. Rows cap
   at 512 with `truncated=True`; exact row types only.
4. **Error shapes**: `AutomationError`/`BlockedError` stored
   container reasons (secret repr) and 5000-char messages. Now
   reason is a judged label or neutral `automation_error`, text
   bounded and secret-redacted. `make_record_event` kind exact.
5. **Gateway bodies**: action/app/window_title/space_id unbounded
   (5000-char action echoed in the error, long title crashed
   `ActionRequest` as a 500), observe scope `"banana"` silently
   read window, `include_elements` coerced `1`/`"false"`. Now
   max_lengths, StrictBool, unsupported scope is an honest 400,
   unsupported action no longer echoes input, invalid shape 400.
6. **Gateway result faces**: backend garbage result/capability/
   observation crashed or could fake success after the action
   ran. Now re-judged: garbage result is honest `failed`,
   garbage capability reads irreversible, garbage observation is
   503 `observation_unavailable`, foreground elements cleaned.

## Verification

Guards `tests/test_action_check_b_guards.py` red 5 -> green 5.
Narrow regression action a/b + automation a/b + observation +
desktop a/b + batch2 + groundwork: 120 passed / 1 skipped /
4 failed (`--noconftest` under host load, CI terminal is the
proof); the 4 groundwork failures are sidecar emergency-stop
environment reds reproduced identically on the stash baseline.
Ruff F,E9 clean.

Residual: stored bad rows cleaned read-side, not rewritten or
deleted (Hughes-approved deletion still needs backup + list +
CI-green round). Unverified: CI terminal, full conftest,
resident old tree, Windows real machine, true account/backend.
