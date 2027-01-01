# JARVIS Route Activity Log

Execution log truth is the `events` table in `.jarvis-autonomous/tasks.db`.
This file records controller-level milestones and acceptance evidence.

## 2026-12-31 scheduler built and put into operation

- Store initialised: seeded 20 tasks; status ci pending 4, voice 3,
  reliability 4, sbom 3, database 3, vector 3.
- Acceptance: `tests/test_autonomous_scheduler.py` 10 passed
  (tools-venv pytest, --noconftest). First run 8 passed / 2 failed; both
  failures were test assertions contradicting true behaviour (heavy
  throttle correctly blocked a second heavy dispatch; replenishment
  fired during the drain itself). Assertions corrected to the stricter
  true behaviour, standards not lowered. Re-run: 10 passed.
- Live automatic handover demo (no human message in the loop):

      1. worker-A claimed reliability-67702576: I/J next true-run expansion (v75+)
      2. duplicate claim by worker-B got: reliability-20549012 (different task, never same)
      3. worker-A completed -> awaiting_review (not self-closed)
      4. self-review rejected: self-review forbidden
      5. QG pass -> closed; auto-claimed next for worker-A: reliability-04243670: Five-pages workbench per-page fix (not定版 overwrite)
      6. route status: {"done": 2, "pending": 1, "running": 1}

- Patrol `tick` verified: lease recovery + replenishment + six-route
  status in one call. Controller cron runs tick as timer supplement;
  QG fake-running investigation reads the events table.

## QG rework round (P1 deterministic ID + P2 atomicity/evidence/dispatch/demo)

- P1: task IDs now hashlib.sha256(route+title); proven identical under
  PYTHONHASHSEED 0/1/42 subprocesses. Seed dedupes by (route,title) so a
  live DB with old salted-hash IDs re-seeds 0 duplicates.
- P2 review atomicity: BEGIN IMMEDIATE + guarded UPDATE; 4-thread
  concurrent review closes exactly once, dispatches exactly once.
- P2 complete evidence: bad SHA / placeholder evidence rejected, task
  stays running for honest resubmit.
- P2 pass auto-dispatch: no next_owner needed; defaults to delivering
  worker (old tests 03/07 updated to follow the auto-chain, stricter).
- P2 demo isolation: demo runs in temp DB, live queue byte-status
  unchanged (test_15); CLI demo no longer opens the live DB path.
- Evidence: 15 passed (tools-venv pytest --noconftest); ruff 11 vs
  baseline 12 on touched files (pre-existing E702/PT018 remain).
