# FAILOVER-CHECK-B 20261227

Scope: failover residual exact/secret/unbounded shapes in the sole
authority `src/common/failover_value.py`. Failover first batch
(20261226 hints/HTTPError/served/health-bookkeeping/cancel/LB
endpoint+lifecycle) and provider a-g judged surfaces not re-done.
Probe in temp dir first, all hit. Secret shape delegates
`session_value.secret_shaped_text`; no second judgement.

Defects fixed (probe-proven):
1. Evil str subclass `strip()` forged "admin" endpoint id;
   secret-shaped and bidi endpoint/model/provider/region/owner/
   kind/reason/cancel/request-key text rode into notices, stats
   and the billing ledger; giant padding was strip-scanned.
   Now exact str, raw length first, secret + Cc/Cf/Cs/Zl/Zp
   rejected (ZWNJ/ZWJ kept).
2. Upstream detail: secret-shaped detail rode verbatim, bidi
   kept, garbage cap crashed the comparison. Now judged cap,
   secret detail reads empty, unsafe chars stripped.
3. Evil int/float subclasses forged status 99999 / retry 999 /
   weight / count via comparison and `__float__` hooks; giant
   int `10**400` crashed retry/latency/timestamp/seconds with
   OverflowError; timestamp 1e308 rode. Now exact numeric,
   finite judgement, timestamp capped at 9999-12-31.
4. Garbage threshold/seconds defaults rode back verbatim
   (secret-shaped string as a threshold). Now defaults and
   bounds judged.
5. Fingerprint part returned evil str subclass and unbounded
   strings; cancel token raising property crashed the chain
   echoing its message. Now exact bounded fingerprint (secret
   allowed: equality-only internal identity), raising token
   reads not-cancelled, real TurnCancelToken property kept.
6. Metadata: evil dict `items()` forged entries, secret
   keys/values (incl. camelCase `apiKey`, nested) rode into
   endpoint stats, 100 huge values totalled 10MB, evil objects
   deep-copied. Now bounded plain copy (nodes/chars/depth/list
   caps), secret/sensitive/evil entries drop, legitimate plain
   metadata survives.
7. Health transition: garbage ok `"false"` read healthy, evil
   counts forged, garbage thresholds crashed. Now ok true-True
   only, counts/thresholds judged.

Verification: guard `tests/test_failover_check_b_20261227.py`
red 6 then green 6; narrow regression guard + failover guards +
providers-failover-r3 + upgrade-health 46 passed / 2 red
(pybreaker missing in tools venv, stash baseline same red;
`--noconftest` high-load label, terminal state by CI); ruff
F,E9 clean; tests zero deleted.

Residuals: stored bad rows read-judged, not rewritten/deleted
(Hughes approved deletion; needs backup + list + CI-green
round). Unverified: CI terminal, full conftest, resident old
tree, Windows real machine, real provider network.
