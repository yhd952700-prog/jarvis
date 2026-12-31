# Poll check (2026-12-27)

Scope: residual polling surfaces — OpenMausBot adaptive-poll
scheduler, DPI watcher poll period, RSS `poll_due`/`fetch_subscription`
clock + stored enabled flag + counts, external-request
`poll_followups` clock, bot-patrol four poll sub-reports + clock,
distill finetune `poll_job`/stub `poll`. Interval/timeout/heartbeat/
scheduler/email/contract/Dropbox judgement already covered, not
redone. Probe first.

Defects (new sole authority `src/common/poll_value.py`):
1. Adaptive delay NaN read 0 (watchdog busy loop), inf/huge never
   woke, string/bool accepted, containers crashed `float()`;
   non-callable run/factory faked a pending schedule. Now judged
   (garbage 30s idle default, clamp 1h), callables and timer
   handle judged at construction/schedule.
2. `DpiWatcher(poll_ms=...)` bare `int()`: NaN/inf/container crashed,
   huge never polled, string accepted. Now judged, default 500ms,
   clamp [100, 60000].
3. RSS stored `enabled="false"` still polled (truthy string);
   garbage `now` polled everything (inf) or nothing (NaN) or
   crashed; fetch counts/status rode garbage. Now only true
   `True` polls, clock judged with neutral refusal, counts/status
   cleaned.
4. External `poll_followups` and bot-patrol garbage `now` same
   clock defect; patrol radar/rss/external/contract report counts
   took `int()` garbage (negative/huge/string/bool rode to the
   frontend, non-dict crashed into the error path partially).
   Now clock judged, reports whitelist-cleaned, non-dict counts
   as that poll's error.
5. Distill stub `poll` container job_id crashed unhashable;
   `poll_job` container status/output_model (incl. secret fields)
   rode verbatim into the job store, non-dict result crashed.
   Now job id judged, result whitelist-cleaned, garbage reads
   `unknown` never success.

Verification: guard red first (7 failed), then 7 passed;
external-requests + guard regression 10 passed 5 skipped
(`--noconftest`, high load; terminal state by CI). RSS/distill
regression reds are pre-existing local env (feedparser missing in
tools venv -> parse_error; teacher-chain sidecar env), not this
batch. Ruff F,E9 clean; premerge-gate checked before merge.
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, live watchdog/DPI poll. Stored bad rows
read-cleaned only, not rewritten (deletion needs Hughes approval).
