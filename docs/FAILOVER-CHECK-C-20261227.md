# FAILOVER-CHECK-C 20261227

Scope: failover residual shadow/invisible/consistency shapes in
the sole authority `src/common/failover_value.py`. First batch
(20261226 hints/HTTPError/served/health-bookkeeping/cancel/LB)
and b (exact/secret/unbounded) judged surfaces not re-done.
Probe in temp dir first, all hit. Secret shape delegates
`session_value.secret_shaped_text`; no second judgement.

Defects fixed (probe-proven):
1. Shadow identity: NFD/NFC and NBSP/ideographic-space spellings
   were two endpoint/model/region/reason identities; fingerprint
   split on NFD/NFC. Now NFC + Zs fold + whitespace collapse in
   `_canonical`; fingerprint NFC.
2. Invisible identity: CGJ, variation selectors, noncharacters
   (U+FDD0-FDEF, U+FFFE/FFFF), pure combining marks and pure
   joiners rode as endpoint/model/owner identity. Now rejected
   with visible-substance judgement; ZWNJ/ZWJ legitimate names
   kept, emoji variation selector in detail body kept.
3. Whitespace-split secret: `"sk- " + token` / NBSP variant
   bypassed the exact secret scan in identity and detail and
   rejoined downstream. Now compact (identity) and adjacent-token
   (detail) secret judgement.
4. Metadata: normalised duplicate keys (NFD/NFC, NBSP/space)
   double-presented; cookie/session/bearer/otp/auth keys rode
   (segment judgement, `author` kept); CGJ keys, pure-combining
   values and 1e308 floats rode. Now first normalised key wins,
   sensitive segments drop, float capped 1e12.
5. Future timestamp: 9999 last-health/last-used stamp pinned the
   endpoint fresh forever. Now future (>now+300s) reads 0.
6. Shadow health state: `"unhealthy\u00a0"` / `"UNHEALTHY"` read
   healthy on one success, skipping the recovery threshold.
   Now recognisable shadow spelling reads the true state.

Verification: guard `tests/test_failover_check_c_20261227.py`
red 5 then green 5; narrow regression c+b+first-batch guards
11 passed / 5 red = tools-venv missing pybreaker (environment,
same class as b batch; `--noconftest` high-load label, terminal
state by CI); ruff F,E9 clean; tests zero deleted.

Residuals: stored bad rows read-judged, not rewritten/deleted
(Hughes approved deletion; needs backup + list + CI-green
round). Unverified: CI terminal, full conftest, resident old
tree, Windows real machine, real provider network.
