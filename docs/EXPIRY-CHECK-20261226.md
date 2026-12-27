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
