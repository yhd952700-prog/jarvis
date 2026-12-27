# Invite check c 2026-12-27

Scope: invite-link atomicity residual faces. Invite a/b judged
activation-code shapes; token-c judged invite row/token shapes.
Probes in temp dirs only, proven before fixing.

## True defects fixed
1. Concurrent redeem of a one-time link: 20 parallel redeems, 8
   reported success (status check, then a second load, no lock, no
   recheck of used/expired). Concurrent create: 20 parallel
   creates, only 2 invites survived (load-modify-save races).
   Create/status/redeem now share one RLock; redeem judges and
   marks from one loaded state via one verdict helper.
2. Expired invite rows accumulated forever. Create now prunes
   judged-expired rows and caps outstanding invites at 10000.
   Garbage rows stay (read faces fail closed; deletion is a
   listed batch, Hughes-approved, backup+list+CI-green round).
3. InviteBody coerced ttl_days "7" -> 7 and True -> 1. StrictInt.
4. Evil-eq str subclass impersonated a known invite role and was
   stored; stored timestamps were unbounded strings riding back
   out. Role is exact-str only; timestamps bounded single-line.
5. Activation limiter check ran outside the identity lock, so
   parallel guesses all passed before any registered; check moved
   inside. A failed attempt-count persist still reported a plain
   invalid code although a restart would reset the count; now
   503 persist-failed, in-memory count kept.

## Verification
Guard red 6 -> green 6. Narrow regression invite a/b/c + token-c
+ a2a interconnect + expiry sweep: 62 passed / 2 failed
(cachetools missing in this venv, unrelated; --noconftest under
load, terminal state is CI). Ruff F,E9 clean.

Residual: other a2a state writers still load-modify-save the whole
state file without the invite lock, so a concurrent settings/
notice write can still clobber invite rows; whole-state RMW
locking is a separate surface. Stored bad rows cleaned/skipped
on read, never rewritten/deleted here. Unverified: CI terminal,
full conftest, resident old tree, Windows real machine, real
account invite.
