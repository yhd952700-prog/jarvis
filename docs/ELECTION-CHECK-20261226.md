# ELECTION-CHECK 20261226

Scope: election residual shapes not covered by expiry-check
(election durations / mutated expiry), lease-check (distributed
lease acquire owner/TTL/caps/era) or fence-check. Probe first,
true defects only. Shape authority `src/common/election_value.py`
(identity delegates `lease_value`, durations delegate
`expiry_value`); election decisions stay with the coordination
lease backends.

Defects fixed:
1. Acquire verdict garbage crowned a leader: `ok="false"`/`1`
   read as a win, garbage tokens crashed or coerced (`True` ->
   token 1, `1.5` -> token 1, `"banana"`/`-3`/`[7]` crashed),
   `(False, token)` and non-pair verdicts crashed. Now only a
   real `True` with a judged token crowns; anything else loses
   cleanly without crashing.
2. Contestant identity: `" node-1 "` was a different contestant
   from the lease holder `node-1` (`is_leader("node-1")` false
   while holding), newline/`|`/overlong ids reached the lease,
   and container ids crashed `renew_lease` unhashable. Now judged
   canonical identity everywhere; garbage read ids never crash
   and never demote.
3. Validate/renew verdicts: `validate="false"`/`1` kept
   leadership, validate backend failure crashed `is_leader`,
   garbage renew returns crashed or coerced. Now only real
   `True`/judged tokens count; backend failure demotes
   fail-closed.
4. Step-down lied: `release=False` (or a release crash after
   state was cleared) still reported a clean step-down while the
   lease stayed held. Now only a real release reports success;
   a refused/failed release keeps leadership, restarts renewal,
   and stays retryable.
5. Stats lied/crashed: stale `is_leader=True` after local
   expiry, garbage candidate rows/views crashed or rode through
   (`lease_holder=["node-1"]`). Now stats compute real
   leadership (expiry + validate) and judge rows/view.
6. Re-start on one instance spawned a second renewal thread
   (same contestant) or corrupted the leader flag (another
   contestant: flag false, `is_leader` true, stats false). Now
   one instance holds one leadership, renewal threads are
   generation-scoped, and the candidate table is pruned/bounded.
7. Injected garbage lease crashed on first use; garbage/duplicate
   listeners were stored and notified repeatedly; the default
   singleton silently ignored garbage durations / a different
   lease. Now judged at construct/registration, duplicate
   listeners notify once, singleton mismatch is refused.

Guards: `tests/test_election_check_guards.py` red 7 -> green 7
(see journal).
Residual: stored bad rows are not rewritten (deletion needs
Hughes approval); real Redis/etcd election unverified in this
batch.
