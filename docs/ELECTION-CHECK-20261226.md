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

## 续批 b 20261227

Scope: residual surfaces after election-check + leader-check;
judged verdict/identity/stats faces not redone, probe first.
Authority extended `src/common/election_value.py`
(`error_label`/`generation_or_zero`/`renewal_interval_sec`).

Defects fixed:
1. Backend/listener exception text (secrets) rode election logs
   (`%s", exc`). Now type name only at every log site.
2. `renewal_deadline >= lease_duration` was accepted: the lease
   expired before the first renewal (300ms/5s measured leader
   loss). Effective renewal interval is now capped at half the
   lease, construct contract unchanged.
3. Re-election acquire could crown a replayed/regressed fencing
   token (5 -> 2 measured). A high-water mark now requires a
   strictly greater token or a clean loss.
4. `current_token()` kept presenting the old token after the
   lease was stolen behind our back. It now validates with the
   backend, fail-closed demotes, never presents stale authority.
5. Tampered singleton crashed `get_leader_election`
   (AttributeError); tampered renewal generation/event/task
   crashed `step_down`. Singleton garbage is refused neutrally
   under the guard lock; renewal state is judged, never crashes.

Guards: `tests/test_election_check_b_guards.py` red 6 -> green 6.
Residual: stored bad rows not rewritten/deleted (Hughes approved
deletion, needs backup + list + CI-green round); real Redis/etcd
election and Windows unverified.
