# Activation check 2026-12-27

Scope: activation residual faces — identity activation
verify/consume pairing and code issuance, role preset judging,
gateway plugin activation gate and translate activation result.
Invite a/b/c judged activation-code shapes, status gates, invite
links and the limiter; plugin a-d judged registry/list shapes.
Probes in temp dirs only, proven before fixing.

## True defects fixed
1. Verify/consume were unbound: a bare consume activated an
   invited account, and a code reissued between verify and
   consume was spent never verified. Verify now stamps the exact
   verified hash; consume requires the stamp to match the live
   hash and clears it; reissue clears any prior stamp.
2. A fresh code could be issued to a suspended account and used
   after a later unsuspend with no reissue. Issuance now only
   targets pending/active (activatable) states.
3. `resolve_role` ran evil str-subclass strip/lower hooks and
   echoed secrets. Only exact bounded text is a role key;
   garbage reads unknown-role.
4. Gateway plugin activation: a stored `activatable="false"`
   (truthy) passed the gate while the serializer read it
   inactive; the raw path plugin_id rode unbounded into the 404
   detail; a None activation result serialized to an empty dict
   and read as success. Gate is `true_flag`, id is judged
   (`plugin_id_or_none`), None result is a neutral 503.
5. Translate activation endpoint returned result fields raw:
   container source text rode its repr (secret included), 100k
   translated text and NaN confidence crossed, `from_cache=
   "false"` read as a hit, raw ValueError text and stored
   `info.error` echoed. Result shape is judged by
   `plugin_value.translate_result_or_none` (sole authority);
   garbage is a neutral 503, ValueError a neutral 400.

## Verification
Guard red 5 -> green 5. Narrow regression activation + invite
a/b/c + plugin a/b/c/d guards: 39 passed (`--noconftest` under
load, AUDIT_DB_PATH to tmp, terminal state is CI). Ruff F,E9
clean.

Residual: verified stamp is process-local; a restart between
verify and consume requires re-verifying (fail-closed, code not
spent). Stored bad rows cleaned/skipped on read, never rewritten
or deleted here (Hughes approved deletion; backup + list +
CI-green round required). Unverified: CI terminal, full
conftest, resident old tree, Windows real machine, real account
activation, real plugin activation end to end.
