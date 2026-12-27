# FENCE-CHECK 20261226

Residual fence shapes after expiry-check (executor-fence TTL/
heartbeat) and lease-check (computer/distributed lease shapes).
Shape judgement lives in `src/common/fence_value.py`, delegating
identity/capability judgement to `lease_value` and epoch judgement
to `expiry_value`; fence decisions stay with the executor fence,
the audit single-writer fence and the distributed executor bridge.

## True defects fixed

1. Executor identity/capabilities: bare-string capabilities split
   per character (`"admin"` granted `a`), container/empty executor
   ids crashed or stored, container owners rode along, garbage
   boot_gen crashed validate, NaN/string last-token bypassed or
   crashed fence detection. Bare string is one capability; judged
   identities/owners/boot/last-token refuse garbage.
2. Token identity: `True`/`1.0` matched token 1 on validate/release
   (memory, SQLite, audit writer, distributed bridge). Only a real
   positive int token matches.
3. Replay consume: container correlation crashed; unknown tokens
   were recorded (poisoning a future token/correlation pair). Now
   judged identity/correlation and a live matching lease required.
4. Gate fake flags: `audit_available`/`registry.is_known` returning
   `"false"` read as available/known; garbage/mutated contexts
   crashed instead of denying; bare required capabilities split
   per character. Only real True passes; contexts re-judged.
5. Process lease TTL (10 years) outgrew the judged one-year TTL
   ceiling, so every process-lease acquire refused. Now 364 days.
6. SQLite executor stored garbage: bare-string capability JSON read
   per character, broken JSON / banana expiry crashed validate,
   current and count; `force_new_era` before any acquire returned
   1 forever without persisting. Stored rows clean fail-closed;
   era persists and advances.
7. Audit writer fence: inf/NaN/string/bool TTL installed
   never-expiring or crashing leases; container/empty owners
   stored; NULL stored expiry validated forever; banana expiry /
   garbage stored token crashed or could reset monotonic fencing;
   uuid-mode NaN last-token bypassed fence detection and garbage
   boot_gen crashed; huge owner pid crashed liveness probing.
   TTL/owner/writer/boot/last-token judged; stored garbage reads
   stale or refuses takeover; pid probing bounded.
8. Distributed executor bridge: NaN/string heartbeat and inf
   admission TTL coerced, container era name accepted, bare-string
   capabilities split, string tokens validated, garbage ids
   crashed current/known. Config and fence faces judged the same
   way as the local fences.

## Guards

`tests/test_fence_check_guards.py` red 5 (+1 distributed) -> green 6
(`--noconftest` high load, CI terminal).

Residual: stored bad rows are not rewritten (deletion needs Hughes
approval); real Redis/etcd/Windows liveness unverified in this
batch.
