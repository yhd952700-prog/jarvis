# Cancel check (2026-12-27)

Scope: residual cancel surfaces — LocalScheduler
cancel_job/cancel_jobs_by_prefix/_signal_cancel/is_cancel_requested,
AgentRuntime.request_stop, ReminderStore.cancel, governance
_request_cancels confirmation. Turn interrupt (interrupt-check),
workflow cancel_run, ingest cancel, social cancel_draft already
judged, not redone. Probe first.

Defects (new sole authority `src/common/cancel_value.py`):
1. `cancel_job(True)` / `cancel_job(1.9)` / `cancel_job("1")`
   cancelled job 1 via `int()` coercion; containers/NaN crashed.
   Now only a true positive int cancels; garbage reads None
   (same shape as not-found/cross-Space).
2. `cancel_jobs_by_prefix` container/int/bytes crashed in
   like_escape; blank/oversized prefixes unchecked. Now judged
   bounded prefix, garbage ValueError before any write.
3. `_signal_cancel("12")` signalled per character, garbage items
   crashed mid-list, cancel-request set grew unbounded (20000
   probed). Now judged unique ids, set capped 10000, running-task
   delivery still attempted past the cap.
4. `is_cancel_requested` garbage crashed the cooperative
   checkpoint; `True`/`1.9` read as job 1. Now garbage reads False.
5. `request_stop` unhashable goal id crashed; tampered non-Event
   stop flag crashed; `True`/`1` matched an int-keyed entry. Now
   judged label + real threading.Event only.
6. `ReminderStore.cancel` container id/user/now crashed sqlite
   binding; `now_iso=None` would write NULL updated_at. Now
   garbage reads False, no write.
7. Governance `_request_cancels`: bare-string op list iterated
   per character (silent no-cancel), container ids crashed,
   tampered `cancellable="false"` read cancellable and confirmed
   stopped, container surface rode into results, cancel-fn
   exception text (secrets) rode into the error field. Now judged
   op ids, cancellable only true True, callable-only cancel_fn,
   judged surface, neutral error text (type name only).

Verification: guard red 6 then green 6 passed; regression
cancel-fencing + space-cancel 20 passed, agent-runtime-stop
4 passed (AUDIT_DB_PATH set), estop + reminders 30 passed
1 skipped, 1 red `test_missed_reminders_coalesce_into_one_digest`
pre-existing (stash before/after same red, `--noconftest` high
load; terminal by CI); ruff F,E9 clean.

Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real running-handler cancel E2E beyond
existing fencing tests. Stored bad rows not rewritten
(deletion needs Hughes approval).
