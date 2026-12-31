# HEALTH-CHECK-D 2026-12-27

Scope: sole authority `src/common/health_value.py` body residual
exact/secret/unbounded shapes. Dual health contracts (a),
system/persistence health (b), health_remind verdict/stock (c)
already-judged surfaces not redone. Probe first (temp dir),
all defects reproduced.

## Defects
1. Evil int/float/str subclasses ran hooks in counter/percent/
   port/cache-moment/uptime (evil float fabricated 50.0, evil
   str strip fabricated port 8080); huge int `10**400` crashed
   percent/disk/cache-moment `float()` and rode unbounded as a
   counter. Now exact types, counter bounded 1e18, moment
   bounded 2100 (far-future 1e308 cache moment pinned stale
   readiness forever; negative moment refused).
2. Disk usage read via `getattr`: property hooks ran. Now only
   namedtuple slots / stored `__dict__` fields, exact bounded
   numbers.
3. Cache status evil-eq object read "ok" and was returned
   itself as `gateway_status`. Now exact str only, else
   degraded. Port raw length first (giant padding not
   strip-scanned).
4. `remind_exact_text` secret-shaped, bidi/invisible-format
   (ZWSP/soft-hyphen/CGJ/variation-selector/Zl/Zp) and lone
   surrogate text rode into stored/presented label/id/space;
   garbage limit crashed, astronomical limit widened. Now
   secret delegated to `session_value.secret_shaped_text`,
   invisible refused (ZWNJ/ZWJ kept), limit exact 1..100000.
5. `remind_clean_row` unbounded times/weekdays (200k scanned
   and presented), duplicates kept, evil kinds `__contains__`
   and evil-eq kind rode as kind. Now bounded 64, deduped,
   exact kind against exact kinds container.
6. `judged_remind_verdict` garbage staged facts crashed
   comparisons (label length str, weekdays values str, secret
   time texts). Now staged facts exact-shape validated,
   garbage verdict/staged fail-closed neutral.

## Authority
Extended sole authority `src/common/health_value.py`; secret
shape delegated to `session_value.secret_shaped_text`, no
second copy. TS core keeps health semantics.

## Verification
Guard `tests/test_health_check_d_20261227.py` red 6 -> green
6; narrow regression guard + health a/b/c + dual health/
life-health-remind + system-health-degrade 42 passed / 1 red
(staged bool fact, fixed in-batch, rerun green) (`--noconftest`,
high load, CI terminal authoritative); ruff F,E9 clean;
premerge gate checked before CAS.

Residual: stored bad rows untouched (Hughes approved
deletion; backup + list + CI-green round required, not
done here). Unverified: CI terminal, full conftest,
resident old tree, Windows real machine, true host
measurements / true account.
