# JARVIS Autonomous Scheduler

Hughes order 2026-12-31 22:23 PST: six routes are permanent professional
units, not one-shot dispatches. Hughes no longer assigns daily work.

## Real mechanism (not prompt-only)

- Code: `scripts/autonomous_scheduler.py` (stdlib only, light on 1.5 cores).
- Persistent store: `.jarvis-autonomous/tasks.db` (SQLite, journal=DELETE;
  WAL forbidden by SIGBUS lesson). Runtime state, gitignored; seed pool is
  in code so a fresh checkout re-creates the queue with `init`.
- Atomic claim: `BEGIN IMMEDIATE` + guarded UPDATE with rowcount check.
  The same task can never be claimed twice (proven under 8-thread race).
- Lease + heartbeat: default 3600s. Expired lease returns the task to the
  pool with attempts+1 and a recovery event; spare agent re-claims it.
- Event chain: complete -> awaiting_review -> QG review. Pass closes the
  task and auto-claims the route's next dependency-satisfied task for the
  next owner in the same call. Fail returns it as rework (pending,
  attempts+1). Self-review is rejected in code.
- Replenishment: empty route queue promotes tasks from the replenishment
  pool seeded only from real approved backlogs (179/714 OSS ledger, 196
  API ledger, five pages, Windows release prep, true-backend rehearsal,
  Postgres dual-track, TTS/mem0 face debts). No busywork invented.
- Resource throttle: at most 1 heavy task running locally; heavy tasks
  (Docker, DB integration, load, large models) go to GitHub Actions.
  Voice/vector model downloads are heavy-class and never squeeze local disk
  without evaluation. Shared SBOM/scan results are reused, not re-run.
- Patrol: `tick` recovers expired leases, replenishes empty queues, and
  reports six-route status. Controller runs it on a timer (cron) as the
  supplement to the event chain; QG investigates long no-output routes
  (fake-running) from the events table.

## Commands

    python3 scripts/autonomous_scheduler.py init
    python3 scripts/autonomous_scheduler.py claim <route> <owner>
    python3 scripts/autonomous_scheduler.py complete <id> <owner> <sha> <evidence>
    python3 scripts/autonomous_scheduler.py review <id> <reviewer> pass|fail <note> --next-owner <owner>
    python3 scripts/autonomous_scheduler.py tick
    python3 scripts/autonomous_scheduler.py status
    python3 scripts/autonomous_scheduler.py demo

Routes: ci, voice, reliability, sbom, database, vector.
Statuses: pending, running, awaiting_test, awaiting_review, blocked, done.
Every task carries id, title, route, priority, dependencies, goal,
acceptance, resource class, owner, branch, workdir, status, commit SHA,
evidence, review result, next task; the events table is the execution log.

## Approval boundary (unchanged)

Still Hughes-only: deleting real-work worktrees, rewriting old history or
formal main, switching formal host/production backend, destructive
production DB work, unauthorised external upload, new paid resources,
external commitments. Everything else in authorised scope auto-executes.

## Acceptance evidence

15 tests in `tests/test_autonomous_scheduler.py`, all passing (see
JARVIS-ROUTE-ACTIVITY-LOG.md for the run and the live handover demo):
auto-claim next, no human message, six-route dispatch, lease recovery,
concurrent duplicate-claim block, review-fail rework + self-review ban,
backlog replenishment, heavy throttle, six-route monitoring, restart
recovery. QG rework round: deterministic hashlib task IDs (salted
hash() removed, seed dedupes by route+title so live DBs never duplicate),
review atomic under BEGIN IMMEDIATE with guarded UPDATE (concurrent
review closes/dispatches exactly once), complete validates commit SHA +
substantive evidence (placeholders rejected, task stays running), review
pass always auto-dispatches (defaults to the delivering worker), demo
runs in an isolated temp DB and never touches the live queue.

## 持续派工补货（Hughes 2027-01-01）
- 路线五状态 `route_states()`：executing/ready_to_claim/resource_waiting/blocked/awaiting_review，无 running 绝不报 executing。
- 交付即补货：`complete()` 立即 `replenish()` 备下一项（QG 审查前），QG pass 自动领取不变。
- 任务缓冲 `buffer(route)`：current/next/upcoming；`replenish()` 维持 2 项 pending-ready，不等队列空。
- 动态并发：全局最多 3 条真实执行，`dispatch_next()` 按 CI>SBOM>database>reliability>voice>vector 领取；满额路线标 resource_waiting。
- QG 巡查 `audit()`：unclaimed_ready/starved_after_delivery/review_stale/lease_expired；`tick` 输出 states+audit。
