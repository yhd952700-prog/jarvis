# Trail check 2026-12-26

Baseline integration eef5784b6. Audit-check-b covered legacy
`src.audit`, security trail/policy/crypto loggers and export; this
batch covers the remaining audit-trail surfaces: gateway audit
projection, capability/state/automation/authority writers,
permission audit report, audit metrics, and approval audit
reconciliation. The audit chain of record remains
`src.kernels.audit`. Judgement extends the sole authority
`src/common/audit_value.py` (`flag_true`, `trail_details_or_none`,
`projection_redact`, delegating credential vocabulary to
`redaction`). Probes first; guard tests
`tests/test_trail_check_20261226.py` red 6 + pagination OOM ->
green 7.

## True defects fixed

1. Gateway projection leak: the local sensitive-key list leaked
   otp/pin/dsn/x-api-key/auth_token and quoted secrets in string
   values; list details bypassed projection raw; top-level
   action/target were lifted from raw stored details; summary
   group keys were raw stored text with unbounded distinct
   groups. Projection now delegates to the shared credential
   vocabulary plus `redact_text`, covers every details shape,
   lifts action/target from the redacted projection, and caps
   summary groups. Stored rows are untouched.
2. Capability/state writers could forge and leak: details could
   overwrite the reserved action/module/layer, plain credential
   values (including numeric otp) entered the chain, and garbage
   actor/outcome/correlation rode as repr. Reserved keys are
   dropped, credential fields masked, garbage shapes write
   nothing and read honest failure.
3. Automation audit: param sanitize recursed forever on cycles,
   numeric credentials and NaN/huge numbers rode, non-string keys
   repr-ified, free-text target recorded plaintext, bool/float
   step numbers coerced, garbage stage/outcome/principal recorded
   as repr, and observation shape errors escaped unwrapped
   instead of fail-closed `AutomationAuditError`. All judged;
   window/element digests judge ints/flags/text.
4. Authority audit: command redaction leaked env assignments,
   URL userinfo, `--otp`/`--cookie`/`--pin`/`--dsn` forms and
   labelled secrets; `extra` could forge event/action/mode;
   bare-string categories split into letters; `"false"` flags
   read true; garbage principal repr-ified with newlines. Command
   redaction now layers flag patterns over shared `redact_text`;
   extra cannot forge reserved fields; only real True flags and
   a real False `blocked` count.
5. Permission audit report: bare-string agent_ids split into
   letters, garbage now/stale/limit silently widened or crashed,
   `"false"` paused/expired read true, garbage expires_at
   suppressed the all_open finding, future granted_at and
   garbage rows crashed or misreported. Garbage refuses with
   ValueError; expiry is parsed, so an elapsed expiry reports
   expired even without the flag.
6. Audit metrics fake green: negative failure/total counts read
   reachable, `with_integrity_check="false"` ran the expensive
   scan, and a `"false"` integrity verdict read `integrity_ok`
   True. Only real non-negative ints and a real True verdict
   count; error strings carry the exception type only.
7. Reconciliation: a store ignoring pagination offset looped
   unboundedly until OOM; garbage event/approval rows crashed;
   a `"false"` chain verdict read verified; report write
   truncated prior evidence before serializing. Pagination
   repeats/caps fail closed, garbage rows are skipped or refuse,
   verdicts judge strictly, and report write is atomic
   (serialize first, temp file, fsync, replace).

## Residuals

- Stored chain rows written before this batch keep their original
  details (tamper-evidence); only projections and new writes are
  judged. Repair/deletion of stored garbage needs Hughes approval.
- Kernel `_redact_details` still only redacts string values for
  direct `log_event` callers outside the writers fixed here;
  converging it on `trail_details_or_none` is a separate batch
  (hash/canonical impact to verify).
- CI terminal is proof for full-conftest runs (host load,
  `--noconftest` labelled).

## 续批 2026-12-27 (trail-check residual)

Kernel `_redact_details` converged on the sole authority
`audit_value.trail_details_or_none` (max_string 1_000_000, large
evidence text preserved): numeric otp/pin/api_key/password masked
(previously only string values were redacted, so plain numeric
credentials entered the chain); cyclic/non-string-key/NaN/Inf/
bytes/huge details no longer crash or ride — the event still lands
with `details_dropped: true`. `details_copy_or_none` cycle/deep
shapes read garbage instead of RecursionError. Approval audit
trail projection (`audit_trail_projection`) redacts stored details
via `projection_redact` instead of returning them raw to the
frontend; garbage rows skipped. Guards
`tests/test_trail_check_20261227.py` red -> green 5; regression
trail 20261226+20261227 13 passed `--noconftest` (load-labelled,
CI terminal is proof); ruff F,E9 clean. Stored rows untouched
(deletion/repair needs Hughes approval); CI terminal, full
conftest, resident old tree, Windows real machine unverified.
