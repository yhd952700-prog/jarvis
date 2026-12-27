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

## 续批 b 20261227

Scope: leader residual after leader-check/election-check-b;
already-judged surfaces not redone, probe first. Authority stays
`src/common/election_value.py` (added `stop_event_set` /
`task_is_alive` judged helpers; lease interface judgement now
survives exploding properties).

Defects fixed:
1. Fencing-regressed acquire reported a clean loss while still
   holding the backend lease, blocking every other contestant
   until expiry. Now the regressed acquire is released
   best-effort before losing.
2. Tampered stop-event `set` / renewal-task `is_alive`/`join`
   crashed `step_down`/`is_leader` with raw exception text. Now
   judged helpers, never crash, labels only.
3. Exploding lease property crashed construction raw. Now the
   neutral `ValueError` refusal.
4. Listener stepping down re-entrantly during become-leader
   still made `start_election` report `True`. Now it reports
   the state that actually holds after notification.
5. Stale demote cleared a newer term's leader while its backend
   lease stayed held. Demote is token-scoped from
   `is_leader`/`current_token`/`renew_lease`.
6. Renew after local expiry resurrected the expired term on the
   same token. Now it demotes, like `is_leader`/`current_token`.

Guards: `tests/test_leader_check_b_guards.py` red 6 -> green 6;
regression leader+election+expiry guards 31 passed
(--noconftest high load, CI terminal); ruff F,E9 clean.
Residual: stored bad rows not rewritten/deleted (Hughes approved
deletion, needs backup+list+CI-green round); real Redis/etcd
election, Windows, resident old tree unverified.
