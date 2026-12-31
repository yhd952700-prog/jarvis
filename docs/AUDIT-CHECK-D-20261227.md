# AUDIT-CHECK-D 20261227

Scope: audit residual exact-shape surfaces. Prior audit a/b/c, chain/trail,
reconciliation, separation judged surfaces not redone. Probes temp-only first.

## True defects fixed
1. Evil subclass hooks in audit_value: str subclass strip() returned a secret
   as token/text, evil-eq vocab passed banana, evil dict/list items/iter
   fabricated details/export/projection rows. Now exact types everywhere in
   the sole authority; secret-shaped tokens refused; secret-shaped export
   keys, huge ints and surrogate strings refused.
2. Legacy store envelope: duplicate JSON keys erased history (events last
   wins) / flipped hash_alg, garbage version/saved_at/unknown keys loaded,
   unbounded file read. Now 64MiB bounded, duplicate-key refusing strict
   JSON, known envelope keys, version/saved_at judged, events capped.
3. Store emit accepted AuditLogEvent subclass with property event_id
   (secret stored as id) and stored the caller's mutable object. Now exact
   type only, re-judged copy stored.
4. Export consumed an unbounded generator fully before the cap check,
   accepted any to_dict object, huge-int/surrogate crashed non-neutrally.
   Now islice cap+1, exact dict/AuditLogEvent only, neutral ValueError.
5. Capability emit reason carried plain credentials into the chain and the
   failure warning logged raw action/module/exception text. Now reason
   redacted, warning logs judged tokens + exception type only.

## Verification
Guard red 5 -> green 5; narrow regression audit a/b/c/d + legalhold +
be-suggest 54 passed, trail/stats/separation/dashboard 28 passed
(--noconftest, high load, CI terminal final). Ruff F,E9 clean (see journal).

Stock bad rows not rewritten/deleted (Hughes approved delete: backup+list+
CI-green round, not done here). Unverified: CI terminal, full conftest,
resident old tree, Windows, true account.
