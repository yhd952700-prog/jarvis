# PROBATION-CHECK-E 20261228

Scope: probation residual new shapes. probation-check (persist
fail-closed), probation-check-b (decide/list/set_state shapes),
probation-check-c (TS verdict backfill) and binding a-d already
judged; this batch probes shadow spellings, secret text, unbounded
record bodies, tampered counters/state and garbage slip echo,
temp dirs, fake secrets. Judgement stays with the TS core; shape
judgement stays with the sole authority
`src/common/probation_value.py` (shadow fold delegates to
principal_names, secret scan to redaction/grant).

## True defects (probe-proved)

1. **Shadow action downgraded high risk**: `{"ｋｉｎｄ": "delete"}`,
   `{"Kind": "delete"}`, `{"kind": "ｄｅｌｅｔｅ"}` (fullwidth /
   Cyrillic homoglyph), `{"risk": "ｈｉｇｈ"}` and
   `{"kind": "send-external"}` all classified normal; a supervised
   Bot was allowed the high-risk action outright.
2. **Secret text rode verbatim**: action summary/kind, decide
   reason (plus bidi), record origin and history/pending entries
   carried secret-shaped text into the approval workflow,
   pending, history and audit.
3. **Unbounded record bodies**: `probation_state` sent 20000
   pending statuses over IPC and returned 20000 history entries
   verbatim; normalise kept 20000 pending entries; secret
   origin/timestamps and a secret bot id echoed in the view.
4. **Shadow state promoted**: a record with state
   `ｐｒｏｂａｔｉｏｎ` / `Probation` / padded spelling read as
   promoted and allowed; tampered streak 999 promoted on one
   approval, negative totals landed in the record.
5. **Garbage echoed**: `check_dispatch` returned a secret/list
   approval id verbatim; `set_state` echoed the unknown state
   (secret-shaped) in its ValueError. `new_probation_record`
   accepted a secret origin and negative/far-future `now`.
6. **Non-callable fn burned the slip**: `execute_approved` marked
   the slip consumed, then crashed on `fn()`; record extra
   secret/shadow keys persisted through the gate untouched.

## Fix

- `probation_value.action_or_none` / `action_risk_facts`: shadow
  keys are the same field (conflicting spellings refuse in
  authorize, judge highest-risk in classify), shadow high-risk
  kind/risk canonicalize for the TS core, secret summary/kind
  refuses. `reason_or_none`: exact type, secret/bidi/control
  refusal. `state_or_none` / `origin_or_none` /
  `timestamp_or_none` / `counter_or_zero` / `counter_fact`
  (neutral garbage marker preserves the TS counter refusal
  contract, secret never crosses IPC; canonical decimal-string
  counters keep reading).
- `clean_pending` (cap 1000, keep-slip survives), `clean_history`
  (last 100, known keys, judged values) and
  `clean_record_in_place` (extra/shadow keys drop, judged
  state/origin/counters/timestamps) bound and clean every record
  at the gate and in normalise/state view; pending statuses
  crossing IPC are bounded judged statuses.
- `probation.py`: judged normalize facts, judged display key,
  judged new-record origin/now, callable checked before
  authorize/consume, decide/execute refuse a garbage state
  before the workflow, both totals apply from the verdict,
  slip/state errors never echo raw input. TS core untouched,
  still sole judgement authority; a garbage state still reads
  legacy-promoted in normalize/dispatch, as before.

## Verification

- Guard `tests/test_probation_check_e_20261228.py` red 6 ->
  green 6.
- Narrow regression guard + probation a/b/c **21 passed**,
  trial **13 passed**, dual-engine probation gate **5 passed**
  (`--noconftest` high-load label, temp AUDIT_DB_PATH; terminal
  state is CI's). Ruff F,E9 clean. Premerge script not in the
  sparse tree, not run, stated honestly. Tests zero deleted.
- Stock bad rows: read-side cleaned/skipped, not rewritten or
  deleted (Hughes approved deletion; backup + list + CI-green
  round required, no data deleted here).
- Deployment note: shadow high-risk spellings now need approval
  (supervised) / are unavailable (probation); secret
  summary/reason/origin refuses retryably; stored streak above
  4 and negative totals read 0; pending beyond 1000 and history
  beyond the last 100 read trimmed.
- Unverified: CI terminal, full conftest, resident old tree,
  Windows real machine, real accounts.
