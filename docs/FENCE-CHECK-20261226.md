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

## Continuation b (20261227)

Residual presentation/cache faces around the fence. Shape judgement
extended in the same sole authority `src/common/fence_value.py`
(`install_status_clean`/`failure_label`/`count_or_zero`):

1. Install status: tampered `attached="false"`/`1` read installed
   via readiness `bool()`, bypassing the armed-but-unattached
   degraded signal; container error and garbage/inf timestamps rode
   the surface. Status snapshot cleaned; health consumer only
   accepts real True and judges leases/heartbeat/epoch counts.
2. Failure record: exception message (secret, unbounded) rode the
   readiness error; non-exception garbage accepted as repr. Now
   exception type label only.
3. Attach config: unknown/container backend echoed verbatim in the
   error. Now neutral refusal, no echo.
4. Process-lease cache: a narrower session inherited the broad
   cached grant, a different executor inherited exec-1's identity,
   and a tampered cache value was returned as the context. Cache
   re-judged; scope/executor mismatch or failed heartbeat
   re-acquires fail-closed.
5. Counters/era/garbage faces: tampered denial total returned
   verbatim, garbage `force_new_era` container returned,
   `require_executor_lease`/`unbind` garbage crashed with echo, and
   a garbage lease crashed later at acquire. All judged/refused at
   the boundary.

Guards `tests/test_fence_check_b_guards.py` red 5 -> green 5;
regression fence+lease+expiry guards 33 passed (`--noconftest`
high-load labelled, CI terminal; ubx005 wiring file errors are
sparse-tree conftest environment, missing `scripts` module).
Residual: stored bad rows not rewritten/deleted (Hughes approved
deletion, needs backup+list+CI-green round); CI terminal, full
conftest, resident old tree, Windows/real backend unverified.

## Continuation c (20261228)

Residual fence shapes after a/b and critique-check's fence-label
judgement. Shape judgement stays in `src/common/fence_value.py`
(reserved/namespace delegates `principal_names`, Windows stems
`path_value`, split-secret/shadow `org_value`); `fence_untrusted`
label judgement stays in `review_debate.py`:

1. Identity: `agent:alice`/`human/alice`/`null`/`global_legacy`/
   `CON`/`con.txt`/trailing-dot/ADS/percent-encoded/PUA/unassigned/
   leading-mark/mixed-homoglyph/split-secret executor identities
   rode beside the bare identity. Now refused; fullwidth spelling
   canonicalises to the one identity; `w:1`/`llama3:8b`/cafe/
   Chinese/`console` keep.
2. Capabilities: `admin`/`ADMIN`/fullwidth-admin were three grants;
   namespace/reserved caps rode. Shadow duplicates are one grant,
   strict identity per grant; stored JSON raw-bounded before parse.
3. Correlation: secret/split-secret/bidi/PUA/Zl labels rode logs
   and replay keys; an evil str subclass crashed the pure judge.
   Exact str, judged text only.
4. Install status / failure label: secret/bidi/PUA error rode the
   readiness surface, an evil dict crashed the cleaner, far-future
   stamps read fresh, split-secret echoed in the failure label.
   Exact dict, judged error, future stamps read None, -0.0 plain.
5. Last token: an evil int subclass comparison hook read a huge
   token as in-range. Exact int (canonical FencingToken judged).
6. `fence_untrusted`: role labels (`system`/`user`/`assistant`/
   `tool`/`developer`/`instructions`) impersonated a speaker turn
   around untrusted text; lone-surrogate text fenced then crashed
   every downstream encode. Both refuse at the fence.

Guards `tests/test_fence_check_c_20261228.py` red 5 -> green 5
(`--noconftest` high-load labelled, CI terminal).
Residual: stored bad rows not rewritten/deleted (Hughes approved
deletion, needs backup+list+CI-green round); CI terminal, full
conftest, resident old tree, Windows/real backend unverified.

## Continuation d (20261228)

Residual shapes only (a/b/c judged faces not redone), probe-proven
in a temp dir first. Judgement stays in `src/common/fence_value.py`
(shape delegates to `principal_names.identity_shape_refused` and
`catalog_value` encoded-variant/shadow-key authorities):

1. Identity: variant-slash (`alice⁄bob`), CJK/angle-wrapped
   reserved (`«null»`), variant-colon namespace (`agent˸alice`)
   and Khmer-filler executor identities rode beside the bare
   identity. Now refused; ordinary labels keep.
2. Correlation: entity/injection/QP/variant/filler/variation-
   selector spellings (`alice&ampbob`, `alice;bob`, `alice。bob`,
   `alice=20bob`) were a second replay key. Now refused;
   `host_command.submit`/`corr-1`/`fish & chips` keep.
3. Install status: a shadow `Attached` key beside
   `attached=True` was dropped and read installed; filler/entity
   error rode. Shadow known keys fail closed, judged error only.
4. Failure label: entity/filler reason echoed. Now type only.

Guards `tests/test_fence_check_d_20261228.py` red 4 -> green 4;
fence b/c/d 14 passed (`--noconftest` high-load labelled; one
fence-a distributed-bridge test red in the sparse tree for the
missing sidecar entry, environment baseline); ruff F,E9 clean.
Residual: stored bad rows not rewritten/deleted; CI terminal,
full conftest, resident old tree, Windows/real backend unverified.
Deployment: variant/entity/injection fence identities and
correlation spellings now refuse; shadow install-status keys
read not-installed.
