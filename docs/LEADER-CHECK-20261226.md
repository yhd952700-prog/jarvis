# LEADER-CHECK 20261226

Scope: leader residual shapes not covered by election-check
(backend verdict shapes), expiry-check (durations/mutated expiry),
lease-check or fence-check. Probe first, true defects only. Shape
authority stays `src/common/election_value.py` (identity delegates
`lease_value`, durations delegate `expiry_value`); election
decisions stay with the coordination lease backends. Renewal
deadline longer than the lease duration is an established test
contract (disables renewal to prove expiry) and is unchanged.

Defects fixed:
1. Acquire backend failure crashed `start_election`. Now it loses
   cleanly (`False`), like validate/renew/release failures.
2. Re-starting as the same leader reported `True` on the stale
   flag without validating: a lease stolen behind our back still
   read leader until `is_leader` was asked. Now already-leader is
   claimed only after backend validate; a stolen/failed validate
   demotes, notifies, and re-contests.
3. `current_token` rode through expiry and non-leadership,
   presenting an old token as current fencing authority. Now only
   a live leader has a current token.
4. Renew accepted a regressed fencing token (7 -> 1) and token 0;
   acquire crowned token 0. The first minted token is 1 and
   fencing never regresses within a term: zero never crowns and a
   smaller renew token demotes instead of extending the lease.
5. The stats-only candidate table gated renewal: a garbage/missing
   candidate row made `renew_lease` return `False`, the renewal
   thread exited, and the flag stayed leader with no demotion or
   notify. Now leadership + backend decide renewal; the table is
   re-recorded, never consulted. Future heartbeats counted active
   forever and never pruned; now dropped beyond clock skew.
6. Stats view garbage crashed `get_stats`: an exploding `holder`
   property, and a `state` object whose `__eq__` explodes. Now
   both read `None`.
7. The default singleton silently ignored different valid
   durations, keeping the first timing. Now a duration mismatch
   is refused, like a lease mismatch.

Guards: `tests/test_leader_check_guards.py` red 7 -> green 7
(see journal).
Residual: stored bad rows are not rewritten (deletion needs
Hughes approval); real Redis/etcd election unverified in this
batch.
