# LEASE-CHECK 20261226

Scope: lease residual shapes not covered by expiry-check (fence/election
TTL) or the TS computer-lease decision core. Probe first, true defects
only. Shape authority `src/common/lease_value.py` (finite/TTL delegates
`expiry_value`, text delegates `capability_value`); lease decisions stay
with the TS core / coordination backends.

Defects fixed:
1. Computer desktop switch: `enabled="false"` enabled the local
   desktop; container space id stored as repr; stored `"false"` switch
   row read ON. Now only real True enables, judged ids, stored ON only
   for integer 1.
2. `ComputerLease` direct construction: garbage state/NaN expiry/
   container ids/fence stored, snapshot crashed. Now judged like a
   stored row (state string normalizes, garbage ValueError).
3. Acquire inputs: container bot/space/workspace repr persisted,
   `switch="false"` reached TS as True, NaN/string TTL coerced/crashed.
   Now judged ids/paths, switch only True, TTL positive finite.
4. TS verdict garbage (banana state, string fence, NaN expiry,
   bare-string release_ids, `allowed="false"`, missing fields) was
   persisted or crashed with KeyError/IntegrityError. Now allowed only
   True and every persisted field judged before any write.
5. Stored malformed lease row crashed get/list with ValueError; now
   `LeaseError("lease_corrupt")` fail-closed. Renew/release/transition/
   idle/wake/replace verdicts and TTLs judged the same way.
6. Distributed lease (FileLock/Redis/Etcd): string/bool TTL coerced,
   container owner crashed as backend-unavailable, bare-string
   capabilities split per character, garbage era stored. Now shared
   judged acquire (owner/TTL/caps/era); garbage owner on
   validate/renew/release reads False/None; correlation ids judged.

Guards: `tests/test_lease_check_guards.py` red -> green (see journal).
Residual: stored bad rows are not rewritten (deletion needs Hughes
approval); real Redis/etcd/TS sidecar unverified in this batch.

## 续批 b（20261227）

Residual lease surfaces after the first batch (computer/distributed
lease shapes), fence/expiry/dispatch/terminal checks. Judgement
extended in the same authority `src/common/lease_value.py`
(heartbeat interval / expiry-ms / mapping-list).

True defects fixed:
1. Scheduler host/job lease: `recover_expired_leases(force="false")`
   stole live leases; container owner crashed acquire binding;
   `host_lease_status.held_by_self` read True while another host
   held (or the row was expired); container fence token crashed
   completion binding. Now force only real True, owner judged,
   status compares token + expiry, garbage fence matches nothing.
2. Dispatch lease renewer: env/direct NaN interval busy-looped
   heartbeats, string/container interval crashed the thread,
   container run_id rode into heartbeat/logs. Now interval judged
   clamped, identities judged (garbage renewer never starts).
3. Dual-engine computer lease wrapper: container method crashed
   unhashable, malformed verdict error echoed the result (secret
   riding), `lease_renew` coerced string/bool/float expiry and
   crashed on NaN/missing, `lease_check` bare-string/garbage leases
   crashed. Now all judged fail-closed, errors never echo verdicts.
4. Desktop session lease: garbage session dict crashed
   `_assert_lease` with KeyError/TypeError instead of denying;
   `start_session` str()-ed container space/bot/company into repr
   identities. Now judged identities, garbage denied.
5. Vault secret lease: container agent read as empty identity,
   duplicate claim ids double-completed, a complete failure left
   the lease stuck closed-but-uncompleted. Now agent judged when
   claims exist, ids deduped, close retryable.

Guards: `tests/test_lease_check_b_guards.py` red 6 -> green 6.
Residual: stored bad rows not rewritten (deletion needs Hughes);
real Redis/etcd/TS sidecar/Windows unverified; CI terminal is
the final word.
