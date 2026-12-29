# Backend rehearsal 2 — 2026-12-29 (line 3)

Latest integration head dab024bb8, isolated sparse worktree (src+sidecar+ui2-workbench+docs+tests+root files), JARVIS_LAZY_ROUTES=true, port 19053, /tmp data, no real keys, resident 19052 untouched (200 throughout). Load ~8-10/1.5 cores, not low-load window.

- /v1/health 200 at 159s elapsed, status degraded (mock model; missing rouge-score/sacrebleu/tantivy, none blocking readiness), routes_loading=false now exposed in health.
- GET / 200, 2,883,616B workbench, 23.3s handler under load.
- /v1/startup 200 ready core_ready=true; /v1/system/health 401 route present; /v1/ready 200 ready with 2 warnings.
- Rehearsal process killed after checks; 19053 down, 19052 still 200.
- CI not green: no cutover, no public push, no tags. Estimate workbench-on-real-backend 2026-12-31 to 2027-01-02 unchanged. Not repayment: real cutover not done.
