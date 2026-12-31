# SIGNAL-CHECK 2026-12-27

Scope: signal residual surfaces. Covered surfaces not redone:
event-check (signal_envelope, gateway belongs/summary),
heartbeat, queue/push/notify, scheduler signal_cancel
transaction, supervisor kill faces, radar ingest TS judgement.
TS judgement cores untouched (kind/merge stay TS authority).

Probe-proven defects, fixed via new sole authority
`src/common/signal_value.py`:

1. Physical-pause signum garbage crashed install; `True`
   installed SIGHUP; out-of-range crashed instead of honest
   unsupported. Now judged: garbage reads `signal_invalid`,
   nothing installed. Tampered `_signal_number` uninstall
   crashed; now honest not_installed. Container pause reason
   rode into controller; now neutral fallback text.
2. Diagnostics log-signal collectors crashed whole collect on
   garbage logs (container name/text, None). Now judged
   entries only; garbage reads empty counts/no events.
3. Denial/failure signal container reasons rode verbatim into
   the audit record. Now judged at mark and consume; garbage
   reads neutral denied/failed/signalled, never success.
4. Gateway signal adapter crashed on bare-string events;
   container space_id/seq rode into SSE frames; `__str__`
   spoofed event type. Now shape-judged before the TS judge:
   garbage events skipped, non-text type reads no-signal
   kind; real text kind/merge judgement unchanged (TS core).

Verification: guards red 6 -> green 6; regression
crosscutting+diagnostics-summary+guards 23 passed, 2 red
pre-existing sidecar-unavailable in sparse tree (stash
before/after same, `--noconftest` labelled, CI terminal
decides); ruff F,E9 clean.

Unverified: CI terminal, full conftest, resident old tree,
real SIGUSR1 delivery / Windows hotkey, real SSE long
connection. Stock bad rows not rewritten (deletion awaits
Hughes approval).

## signal-check-b residual

Scope: radar stored signal/finding rows, assess/goal/notify/
collect shapes, EmergencyControl kill-switch tamper. Prior
signal surfaces and TS judgement cores untouched.

Probe-proven defects, fixed by extending sole authority
`src/common/signal_value.py`:
1. Tampered ledger rows crashed status (str row .get) and
   container kind/space/label/id rode into status/list/count;
   `requires_approval="false"` counted awaiting; container
   last_scan_at rode. Now rows judged on consume (stock not
   rewritten), garbage skipped, approval only true True.
2. `_finding` container space/id/kind/label/reason/detail
   (secret keys) rode verbatim; garbage verdict/approval
   passed. Now judged, verdict garbage reads error.
3. assess_series bare-string values, assess_schedule
   bare-string/garbage interval rows, goal_findings
   bare-string/garbage entries crashed; `_epoch_fact`
   container/NaN/inf rode to TS judge. Now shape-judged
   before TS, epoch garbage reads neutral "invalid".
4. collect_file_changes bare-string/garbage paths and
   garbage timeout crashed (watchfiles import first);
   _notify container verdict crashed unhashable and label
   rode. Now judged, empty reads [].
5. EmergencyControl tampered `_active="false"`/1 blocked
   guard and container reason rode. Now only true True
   blocks, reason judged text.

Verification: guards red 7 -> green 7; signal guards both
batches 13 passed; regression radar+governance+guards
16 passed, 9 red pre-existing sparse sidecar/watchfiles
(stash before/after same 9, `--noconftest` labelled, CI
terminal decides); ruff F,E9 clean (see journal).
Unverified: CI terminal, full conftest, resident old tree,
real radar scan/notify, Windows. Stock bad rows not
rewritten (deletion awaits Hughes).

## signal-check-c residual

Scope: dual signal-coalesce contract envelope/build/unwrap/
transport/sidecar + judge params. Prior signal surfaces and
TS judgement core untouched.

Probe-proven defects, fixed by extending sole authority
`src/common/signal_value.py` (delegates failure_value):
1. Container space str() repr (secret) into IPC envelope,
   astronomical length accepted. Now judged, garbage reads
   global_legacy.
2. Unhashable method crashed build, bare-string params
   crashed, secret params rode into request. Now judged
   fail-closed, secret keys dropped.
3. Non-mapping response crashed unwrap; container error
   name/message repr echoed; refusal params secret rode.
   Now neutral judged parts.
4. Transport/sidecar exception text (secret) echoed,
   non-callable transport, non-mapping sidecar outcome
   crashed, container space/method/params rode sidecar.
   Now type-name only, malformed fail-closed, garbage
   envelope never reaches sidecar.

Verification: guards red 6 -> green 6; signal three batches
19 passed; coalesce regression 6 passed (`--noconftest`
labelled, CI terminal decides); ruff F,E9 clean.
Unverified: CI terminal, full conftest, resident old tree,
real sidecar judgement, Windows. Stock bad rows not
rewritten/deleted (Hughes approved deletion: backup+list+
CI-green round).
