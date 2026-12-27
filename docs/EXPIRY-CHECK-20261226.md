# EXPIRY-CHECK 20261226

Residual expiry shapes after expiry-sweep/sweep2 (epoch/ISO/TTL
judgement sole authority `src/common/expiry.py`, TS core) and
contract-check (expiry ledger). Shape judgement for the residual
surfaces lives in `src/common/expiry_value.py`, delegating finite
numbers to `capability_value`; no second expiry judgement.

## True defects fixed

1. License: falsy non-empty `expires_at` (0/False/[]/{}) read as
   permanent; garbage `today` crashed; bare-string features split
   per character at issue. Permanent is only None/empty; other
   shapes invalid; features bare string is one feature.
2. A2B approval check: inf/bool/string timestamps passed `_ts`
   (inf = never-expiring approval, then crashed rendering).
   Finite renderable epoch only, else not_approved.
3. Leader election: NaN/inf/negative/bool/string lease duration
   installed a never-expiring or crashing leader; mutated NaN
   expiry stayed leader. Durations judged at construct, garbage
   expiry demotes.
4. Toast spec: NaN/inf/bool/string `now` produced never-expiring
   toasts; NaN expiry fell into neither bucket; garbage rows
   crashed expire/merge/summary. Garbage rows go to the center.
5. Executor fence (in-memory + SQLite): NaN/inf/negative/bool/
   string TTL installed/renewed never-expiring leases; NaN
   heartbeat timeout disabled staleness. TTL/heartbeat judged
   before install/renew/transaction.

## Guards

`tests/test_expiry_check_guards.py` red 5 -> green 5
(`--noconftest` high load, CI terminal).

Residual: stored bad rows not rewritten (delete needs Hughes);
legal_hold inf active and SQL string-compare surfaces unchanged
(sweep2 registered semantics).

## Residual b (2026-12-27)

Shape judgement extended in `src/common/expiry_value.py`
(`notice_days_or_default`/`days_window_or_none`/`fresh_within`,
delegating epoch shape to `epoch_or_none`); expiry judgement
itself stays with `src.common.expiry`.

1. HIPAA BAA: `sign_baa` accepted None/inf/string/bool/container
   effective/expiration (stored, then active reads crashed on
   string effective; None expiration read permanent). Sign now
   requires judged epochs with expiration after effective, no
   mutation on refusal; active/has/expiring reads judge tampered
   rows; expiring `days` garbage crashed, now window-judged.
2. External ready-to-send: future `ready_at` read fresh forever
   (approval never expired), string/bool/container coerced.
   Fresh is judged past epoch within TTL only.
3. Knowledge expiry: garbage `expires_at` read state `none`
   (permanent), container crashed, garbage notice days crashed
   summary/state; `_normalize_expiry` coerced int 20260101 to a
   date and 0/False to permanent. Garbage state is expired,
   notice judged with default, non-string write refused.

Guards `tests/test_expiry_check_b_guards.py` red 5 -> green 5;
with first batch 10 passed. Regression external+expiry sweeps
75 passed 1 env red (missing cachetools); knowledge enterprise
12 env red (missing regex), `--noconftest` high load, CI terminal.
Residual: stored bad rows not rewritten (delete needs Hughes);
CI/full conftest/resident/Windows unverified.

## Residual c (2026-12-27)

Shape judgement extended in `src/common/expiry_value.py`
(`remaining_seconds_or_none`/`expires_at_from_expires_in`/
`apply_expires_in`/`epoch_or_numeric_text_or_none`, delegating
finite/TTL shape to `capability_value`); expiry judgement
itself stays with `src.common.expiry`. Numeric text stays
accepted where the wire contract already sent it (desktop
auto-login pins `"1700000000"`), still epoch/TTL bounded.

1. Workflow approvals (old face): `_enrich`/summary coerced
   stored `expires_at` with bare `float()` -- garbage/container/
   NaN/inf rows crashed list and summary (one bad row poisoned
   the table), string/huge coerced into eternal remaining.
   Remaining now judged (None mirrors approvals-center);
   present-but-garbage counts overdue, matching
   `epoch_expired` fail-closed.
2. Connect-apps + connection-center OAuth write faces (4
   sites): upstream `expires_in` inf/NaN/huge minted
   `Infinity`/eternal vault expiries, bool/negative coerced,
   garbage silently stored no expiry (read face can treat as
   non-expiring). Judged (0, 10y]; present-but-garbage fails
   closed to `expires_at` 0 with raw garbage dropped; absent
   stays absent for non-expiring providers.
3. Desktop auto-login session: inf/NaN/bool/huge `expires_at`
   rode into the session, inf then read as no-expiry by the
   tray token face (never refreshing). Garbage reads 0
   (unknown); numeric text contract preserved, bounded.

Guards `tests/test_expiry_check_c_guards.py` red (collection)
-> green 4; auto-login regression 27 passed 1 skipped with
guards (`--noconftest` high load, CI terminal). Sparse-tree
env reds: expiry b guards (missing `error_types` chain),
connection-center oauth subset (missing sidecar entry),
license guard (missing `src.licensing` in sparse tree) --
pre-existing sparse environment, not this batch.
Residual: stored bad rows not rewritten/deleted (Hughes
approved deletion, needs backup+list+CI-green round);
CI/full conftest/resident/Windows/real accounts unverified.
