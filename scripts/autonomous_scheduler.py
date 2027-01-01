#!/usr/bin/env python3
"""JARVIS autonomous task scheduler (Hughes order 2026-12-31 22:23 PST).

Persistent task pool for the six routes. Stdlib only, lightweight on the
1.5-core host; heavy work belongs on GitHub Actions runners.

Guarantees:
- Atomic claim with lease: one task, one owner (BEGIN IMMEDIATE + guarded
  UPDATE, rowcount checked). Duplicate claim is impossible, not unlikely.
- Lease expiry recovery: a dead agent's task returns to the pool.
- Quality Guardian gate: completion goes to awaiting_review; only an
  independent review pass closes it and auto-claims the route's next task.
  Review failure sends it back as rework, never closed.
- Resource throttle: at most one heavy (CPU-intensive) task running
  locally at a time; heavy tasks are flagged for GitHub Actions.
- Replenishment: when a route queue empties, seed pool tasks from real
  approved backlogs (179 OSS ledger, 196 API ledger, five pages, Windows
  release, true-backend integration) are promoted. No busywork invented.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
import sys
import tempfile
import time
from pathlib import Path

ROUTES = ("ci", "voice", "reliability", "sbom", "database", "vector")
STATUSES = ("pending", "running", "awaiting_test", "awaiting_review",
            "blocked", "done")
HEAVY_LOCAL_LIMIT = 1
DEFAULT_LEASE_SECONDS = 3600

SCHEMA = """
CREATE TABLE IF NOT EXISTS tasks (
  id TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  route TEXT NOT NULL,
  priority INTEGER NOT NULL DEFAULT 5,
  depends_on TEXT NOT NULL DEFAULT '[]',
  goal TEXT NOT NULL DEFAULT '',
  acceptance TEXT NOT NULL DEFAULT '',
  resource TEXT NOT NULL DEFAULT 'light',
  owner TEXT,
  branch TEXT NOT NULL DEFAULT 'recovery/ci-root-cause-20261231',
  workdir TEXT NOT NULL DEFAULT '~/workspace/recovery/jarvis-baseline-20261231',
  status TEXT NOT NULL DEFAULT 'pending',
  lease_expires REAL,
  attempts INTEGER NOT NULL DEFAULT 0,
  commit_sha TEXT,
  evidence TEXT,
  review TEXT,
  next_task TEXT,
  pool TEXT NOT NULL DEFAULT 'route',
  created_at REAL NOT NULL,
  updated_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS events (
  seq INTEGER PRIMARY KEY AUTOINCREMENT,
  ts REAL NOT NULL,
  task_id TEXT,
  kind TEXT NOT NULL,
  detail TEXT NOT NULL DEFAULT ''
);
"""

# Real approved backlogs only. pool='route' = active queue per route;
# pool='replenish' = promoted automatically when a route queue empties.
SEED = [
    # route, title, priority, resource, goal, acceptance, pool
    ("ci", "CI 26 unique FAILED terminal adjudication", 1, "heavy",
     "Current batch terminal; red clusters root-cause fixed green",
     "32 shards run, unique FAILED 0 or each root-caused with regression", "route"),
    ("ci", "Release shard rc=-15 timeout/JUnit debt", 2, "heavy",
     "Timeout arithmetic fixed, JUnit archived",
     "Release run green with JUnit evidence", "route"),
    ("voice", "Voice face FunASR/sherpa whole official set", 1, "heavy",
     "Whole upstream set + official usage, delete self-built face",
     "Five conditions + QG pass; workbench voice entry clickable", "route"),
    ("voice", "Voice regression: recognition errors + exception paths", 2, "light",
     "Error/empty/no-mic paths honest, no fake transcript",
     "Regression tests pass, NOT_VERIFIED items labelled", "route"),
    ("reliability", "I/J next true-run expansion (v75+)", 1, "light",
     "Probe-proven defect, fix, anti-recurrence test",
     "Probe before/after + test counts + ruff baseline unchanged", "route"),
    ("reliability", "Agent interrupt recovery + idempotency drill", 2, "light",
     "Kill mid-task, resume without duplicate side effects",
     "Drill evidence, duplicate side effects 0", "route"),
    ("sbom", "SBOM npm/python rows for OSS faces 4-10", 1, "light",
     "Official SBOM tooling, rows match lockfiles",
     "SBOM regenerated, guard tests pass, QG pass", "route"),
    ("sbom", "Contradiction mines: opik/posthog/cua/openclaw disposition", 2, "light",
     "Delete or reclassify each with licence evidence",
     "Ledger consistent, no loser/restricted code installed silently", "route"),
    ("database", "H old-data compatibility shapes drill", 1, "light",
     "Old DB shapes upgrade without row loss",
     "Drill counts + hash equality evidence", "route"),
    ("database", "sqlite3 direct vs sqlalchemy choose-one (89 files)", 2, "light",
     "Single connection authority, no dual-write",
     "Census ratchet down, guards pass", "route"),
    ("vector", "Vector face qdrant whole official set verification", 1, "heavy",
     "Official client usage, index build/update, retrieval eval",
     "Five conditions + QG pass; workbench entry clickable", "route"),
    ("vector", "Embedding model adaptation + retrieval quality eval", 2, "heavy",
     "Measured retrieval quality on fixed set, no model download bloat local",
     "Eval numbers on Actions runner, thresholds honest", "route"),
    # Replenishment pool: real approved backlogs.
    ("ci", "196 old-interface migration batch (migrate before delete)", 3, "light",
     "Next residual references migrated to canonical", "Ledger updated, pins true-run pass", "replenish"),
    ("sbom", "179/714 OSS ledger next winner install batch", 3, "heavy",
     "Winners first, whole official set +配套 same batch",
     "Five conditions + QG pass per project", "replenish"),
    ("reliability", "Five-pages workbench per-page fix (not定版 overwrite)", 3, "light",
     "连接应用/技能/工具/聊天渠道/记忆知识 truly usable in preview",
     "Per-page evidence, liked定版 untouched", "replenish"),
    ("database", "Postgres dual-track verification", 3, "heavy",
     "Dual-track proven or removed, no second authority",
     "Actions-run evidence or deletion commit", "replenish"),
    ("ci", "Windows install/upgrade/rollback prep (full-marks gate)", 3, "heavy",
     "Installer evidence ready for Hughes real-machine acceptance",
     "Checklist + CI artefacts, no early Release", "replenish"),
    ("voice", "TTS CosyVoice/VoxCPM winner evaluation", 3, "heavy",
     "Licence + whole official set evaluation, Actions true-run",
     "Selection evidence, loser not installed", "replenish"),
    ("vector", "Memory face mem0 true-model extraction+recall run", 3, "heavy",
     "Close face-2 debts: recall into prompt, frontend status entry",
     "True run evidence or NOT_VERIFIED with blocker named", "replenish"),
    ("reliability", "True-backend rehearsal gates (no formal switch)", 3, "light",
     "Rehearsal only; formal gateway switch needs Hughes acceptance",
     "Gate evidence list, switch NOT performed", "replenish"),
    # Replenished 2026-12-31 reliability queue empty: real debts from
    # 179 face ledger (face5 QG residue, face1 entry) + G audit garak.
    ("reliability", "Face5 remaining eval judgements disposition", 1, "light",
     "Delete zero-production-caller eval judgement pile in eval_value; "
     "promptfoo whole official set stays sole assertion authority",
     "Symbols gone, guard tests assert absence, promptfoo suite shape kept",
     "replenish"),
    ("reliability", "Face1 cachetools frontend entry Hughes can click", 2, "light",
     "Close face-1 entry debt: clickable status/run surface, no fake green",
     "Entry true-run evidence or honest unavailable, guard tests pass",
     "replenish"),
    ("reliability", "garak red-team eval Actions true-run", 3, "heavy",
     "Close G-audit NOT_VERIFIED: garak truly runs on Actions runner",
     "Actions run evidence with counts, no local model bloat",
     "replenish"),
    # Replenished 2026-12-31 database queue empty after PG dual-track
    # QG pass: H route remaining scope (concurrent write + consistency).
    ("database", "Concurrent write + data consistency regression drill", 1, "light",
     "Multi-process writers lose no rows; FK/Space isolation holds under load",
     "Drill counts + hash/row equality evidence, guards pass",
     "replenish"),
    ("database", "Alembic chain integrity + downgrade round-trip regression", 1, "light",
     "Migration chain single head, upgrade/downgrade round-trip loses no rows",
     "Chain proof + round-trip counts/hash evidence, guards pass",
     "replenish"),
    ("database", "Schema drift gate ORM vs alembic head consistency", 1, "light",
     "ORM metadata and migration head schema agree, no silent drift",
     "Drift census zero or registered exceptions, guard tests pass",
     "replenish"),
    ("database", "Declare 98 migration-only indexes into ORM metadata", 1, "light",
     "Close drift-gate registered exception: indexes declared in ORM, registry shrinks",
     "Registry count down with evidence, drift gate + guards pass",
     "replenish"),
    ("database", "27 migration-only runtime tables authority disposition", 1, "light",
     "Each runtime table declared in ORM or registered single authority with owner",
     "Registry shrinks or per-table authority evidence, drift gate passes",
     "replenish"),
    # Replenished 2027-01-01 database queue empty after
    # database-a3d848e81f62 QG pass: remaining H scope.
    ("database", "Remaining bare-connect census disposition + FK ondelete audit", 1, "light",
     "Bare sqlite3 connects only registered entry bodies; FK ondelete consistent",
     "Census count with per-file authority, guards pass, no dual-write",
     "replenish"),
    ("database", "Encrypted backup/restore + bad-version recovery regression drill", 1, "light",
     "Backup round-trip and bad-version recovery lose no rows",
     "Drill counts + hash equality evidence, guards pass",
     "replenish"),
    # Replenished 2027-01-01 database queue empty after
    # database-164e1338ac8c QG pass: debts named in prior H commits.
    ("database", "Operator-writer backfill script migrate to connection entry", 1, "light",
     "Last operator-writer bare-connect (census candidate) uses sole entry",
     "Census operator-writer zero, guards pass, no dual-write",
     "replenish"),
    ("database", "CLI backup full-manager path Actions verification", 2, "heavy",
     "Close NOT_VERIFIED: Go hash engine CLI backup/restore on Actions",
     "Actions run evidence counts/hash, or blocker named honestly",
     "replenish"),
    # Replenished 2027-01-01 after database-75fd6ae7577c QG pass
    # (blocker branch): Actions run owed by ci-watch push; census shrink.
    ("database", "Scripts bare-connect census shrink batch", 1, "light",
     "Migrate registered scripts bare-connects to sole entry, registry shrinks",
     "Census count down with per-file authority, guards pass",
     "replenish"),
    ("database", "Dual-engine Actions run evidence for CLI backup drill", 2, "heavy",
     "After ci-watch public push, workflow_dispatch dual-engine on recovery",
     "Run id + CLI_BACKUP_FULL_MANAGER_EVIDENCE counts/hash in log",
     "replenish"),
    # Replenished 2027-01-01 after database-b696517ebb52 QG pass.
    ("database", "Scripts bare-connect census shrink batch 2", 1, "light",
     "Next registered scripts migrate to sole entry, semantics preserved",
     "Census count down per-file authority, guards + real-DB regression pass",
     "replenish"),
    # Replenished 2027-01-01 reliability pending empty (litellm task
    # awaiting QG): probe-proven preview watchdog reschedule death.
    ("reliability", "Preview watchdog reschedule failure fallback", 1, "light",
     "Timer-start failure in tick self-reschedule must not kill idle "
     "reaping silently; fall back to legacy loop, no fake pending",
     "Probe before/after + regression tests pass, ruff F,E9 clean",
     "route"),
    ("reliability", "Preview manager singleton double-create race", 2, "light",
     "Concurrent first-use must create exactly one manager, no orphan",
     "Concurrency probe peak 1 + regression tests pass",
     "replenish"),
]


def connect(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path, timeout=30, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=DELETE")  # WAL forbidden: SIGBUS lesson
    conn.execute("PRAGMA busy_timeout=30000")
    # Registered entry body for its own DB (database-b0bff93a01df census):
    # stdlib-only by design, so it cannot import src.common entry; it
    # mirrors the same discipline inline instead of a second authority.
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA mmap_size=0")
    conn.executescript(SCHEMA)
    return conn


def _event(conn, task_id, kind, detail=""):
    conn.execute(
        "INSERT INTO events(ts, task_id, kind, detail) VALUES (?,?,?,?)",
        (time.time(), task_id, kind, detail))


def task_id(route, title) -> str:
    """Deterministic across processes (hash() is salted per process)."""
    digest = hashlib.sha256(f"{route}\0{title}".encode()).hexdigest()
    return f"{route}-{digest[:12]}"


def seed(conn) -> int:
    now = time.time()
    added = 0
    for route, title, prio, resource, goal, acc, pool in SEED:
        tid = task_id(route, title)
        # Pre-hashlib DBs carry salted-hash IDs; dedupe by (route,title)
        # so re-seeding never duplicates a live task under a new ID.
        if conn.execute("SELECT 1 FROM tasks WHERE route=? AND title=?",
                        (route, title)).fetchone():
            continue
        cur = conn.execute(
            "INSERT OR IGNORE INTO tasks(id,title,route,priority,goal,"
            "acceptance,resource,pool,created_at,updated_at) "
            "VALUES (?,?,?,?,?,?,?,?,?,?)",
            (tid, title, route, prio, goal, acc, resource, pool, now, now))
        added += cur.rowcount
    if added:
        _event(conn, None, "seed", f"{added} tasks seeded")
    return added


def _deps_done(conn, task) -> bool:
    for dep in json.loads(task["depends_on"]):
        row = conn.execute("SELECT status FROM tasks WHERE id=?",
                           (dep,)).fetchone()
        if row is None or row["status"] != "done":
            return False
    return True


def recover_expired(conn, now=None) -> list:
    now = time.time() if now is None else now
    rows = conn.execute(
        "SELECT id, owner FROM tasks WHERE status='running' "
        "AND lease_expires IS NOT NULL AND lease_expires < ?", (now,)).fetchall()
    recovered = []
    for row in rows:
        cur = conn.execute(
            "UPDATE tasks SET status='pending', owner=NULL, "
            "lease_expires=NULL, attempts=attempts+1, updated_at=? "
            "WHERE id=? AND status='running'", (now, row["id"]))
        if cur.rowcount == 1:
            recovered.append(row["id"])
            _event(conn, row["id"], "lease_recovered",
                   f"owner {row['owner']} lease expired; returned to pool")
    return recovered


def replenish(conn, route) -> int:
    """Promote replenishment-pool tasks when the route queue is empty."""
    open_count = conn.execute(
        "SELECT COUNT(*) c FROM tasks WHERE route=? AND pool='route' "
        "AND status IN ('pending','running','awaiting_test',"
        "'awaiting_review','blocked')", (route,)).fetchone()["c"]
    if open_count:
        return 0
    cur = conn.execute(
        "UPDATE tasks SET pool='route', updated_at=? WHERE id IN "
        "(SELECT id FROM tasks WHERE route=? AND pool='replenish' "
        "ORDER BY priority, created_at LIMIT 2)", (time.time(), route))
    if cur.rowcount:
        _event(conn, None, "replenish",
               f"route {route}: {cur.rowcount} tasks promoted from backlog")
    return cur.rowcount


def claim(conn, route, owner, lease_seconds=DEFAULT_LEASE_SECONDS, now=None):
    """Atomically claim the next dependency-satisfied task for a route."""
    now = time.time() if now is None else now
    conn.execute("BEGIN IMMEDIATE")
    try:
        task = _claim_locked(conn, route, owner, lease_seconds, now)
        conn.execute("COMMIT")
        return task
    except Exception:
        conn.execute("ROLLBACK")
        raise


def _claim_locked(conn, route, owner, lease_seconds, now):
    """Claim body; caller must hold BEGIN IMMEDIATE. Heavy tasks are
    throttled to HEAVY_LOCAL_LIMIT concurrent local runners."""
    if True:
        recover_expired(conn, now)
        replenish(conn, route)
        candidates = conn.execute(
            "SELECT * FROM tasks WHERE route=? AND pool='route' "
            "AND status='pending' ORDER BY priority, created_at",
            (route,)).fetchall()
        heavy_running = conn.execute(
            "SELECT COUNT(*) c FROM tasks WHERE status='running' "
            "AND resource='heavy'").fetchone()["c"]
        for cand in candidates:
            if not _deps_done(conn, cand):
                continue
            if cand["resource"] == "heavy" and heavy_running >= HEAVY_LOCAL_LIMIT:
                _event(conn, cand["id"], "throttled",
                       "heavy local limit reached; run on GitHub Actions")
                continue
            cur = conn.execute(
                "UPDATE tasks SET status='running', owner=?, "
                "lease_expires=?, updated_at=? WHERE id=? AND status='pending'",
                (owner, now + lease_seconds, now, cand["id"]))
            if cur.rowcount == 1:
                _event(conn, cand["id"], "claim", f"owner={owner}")
                return dict(conn.execute(
                    "SELECT * FROM tasks WHERE id=?", (cand["id"],)).fetchone())
        return None


def heartbeat(conn, task_id, owner, lease_seconds=DEFAULT_LEASE_SECONDS):
    cur = conn.execute(
        "UPDATE tasks SET lease_expires=?, updated_at=? WHERE id=? "
        "AND owner=? AND status='running'",
        (time.time() + lease_seconds, time.time(), task_id, owner))
    return cur.rowcount == 1


_SHA_RE = re.compile(r"^[0-9a-fA-F]{7,40}$")
_PLACEHOLDERS = {"", "evidence", "demo evidence", "todo", "tbd", "n/a", "ok"}


def complete(conn, task_id, owner, commit_sha, evidence):
    """Worker completion -> awaiting_review. Never self-closes.

    Evidence is validated: a real commit SHA (7-40 hex) and substantive
    evidence text are required; placeholders are rejected, task stays
    running so the worker can resubmit honestly.
    """
    ev = (evidence or "").strip()
    if not _SHA_RE.match((commit_sha or "").strip()) \
            or len(ev) < 8 or ev.lower() in _PLACEHOLDERS:
        _event(conn, task_id, "complete_rejected",
               "invalid commit SHA or placeholder evidence")
        return False
    cur = conn.execute(
        "UPDATE tasks SET status='awaiting_review', commit_sha=?, "
        "evidence=?, lease_expires=NULL, updated_at=? WHERE id=? "
        "AND owner=? AND status='running'",
        (commit_sha, evidence, time.time(), task_id, owner))
    if cur.rowcount == 1:
        _event(conn, task_id, "complete",
               f"commit={commit_sha} evidence={evidence}")
    return cur.rowcount == 1


def review(conn, task_id, reviewer, passed, note, next_owner=None):
    """QG independent review, atomic under BEGIN IMMEDIATE.

    Pass closes + auto-claims the route's next task (default: back to the
    worker who just delivered, so pass always dispatches; explicit
    next_owner overrides). Fail returns the task as rework. Reviewer must
    differ from the worker owner. Guarded UPDATEs make a concurrent
    second review a no-op rejection, never a double close/dispatch.
    """
    conn.execute("BEGIN IMMEDIATE")
    try:
        row = conn.execute("SELECT * FROM tasks WHERE id=?",
                           (task_id,)).fetchone()
        if row is None or row["status"] != "awaiting_review":
            conn.execute("COMMIT")
            return {"ok": False, "reason": "not awaiting_review"}
        if reviewer == row["owner"]:
            _event(conn, task_id, "review_rejected_self", reviewer)
            conn.execute("COMMIT")
            return {"ok": False, "reason": "self-review forbidden"}
        now = time.time()
        if not passed:
            cur = conn.execute(
                "UPDATE tasks SET status='pending', owner=NULL, "
                "attempts=attempts+1, review=?, updated_at=? WHERE id=? "
                "AND status='awaiting_review'",
                (f"FAIL by {reviewer}: {note}", now, task_id))
            if cur.rowcount != 1:
                conn.execute("COMMIT")
                return {"ok": False, "reason": "not awaiting_review"}
            _event(conn, task_id, "review_fail", note)
            conn.execute("COMMIT")
            return {"ok": True, "closed": False, "rework": True}
        cur = conn.execute(
            "UPDATE tasks SET status='done', review=?, updated_at=? "
            "WHERE id=? AND status='awaiting_review'",
            (f"PASS by {reviewer}: {note}", now, task_id))
        if cur.rowcount != 1:
            conn.execute("COMMIT")
            return {"ok": False, "reason": "not awaiting_review"}
        _event(conn, task_id, "review_pass", note)
        nxt = _claim_locked(conn, row["route"],
                            next_owner or row["owner"],
                            DEFAULT_LEASE_SECONDS, now)
        if nxt:
            conn.execute("UPDATE tasks SET next_task=? WHERE id=?",
                         (nxt["id"], task_id))
        conn.execute("COMMIT")
        return {"ok": True, "closed": True, "next": nxt}
    except Exception:
        conn.execute("ROLLBACK")
        raise


def block(conn, task_id, owner, reason):
    cur = conn.execute(
        "UPDATE tasks SET status='blocked', evidence=?, lease_expires=NULL, "
        "updated_at=? WHERE id=? AND owner=? AND status='running'",
        (f"BLOCKED: {reason}", time.time(), task_id, owner))
    if cur.rowcount == 1:
        _event(conn, task_id, "blocked", reason)
    return cur.rowcount == 1


def status(conn):
    rows = conn.execute(
        "SELECT route, status, COUNT(*) c FROM tasks GROUP BY route, status"
    ).fetchall()
    out = {r: {} for r in ROUTES}
    for row in rows:
        out.setdefault(row["route"], {})[row["status"]] = row["c"]
    return out


def activity(conn, limit=50):
    return [dict(r) for r in conn.execute(
        "SELECT seq, ts, task_id, kind, detail FROM events "
        "ORDER BY seq DESC LIMIT ?", (limit,)).fetchall()]


def demo(db_path=None):
    """One full automatic handover in an isolated temp DB.

    db_path is accepted for compatibility but never opened: demo must
    not claim/close real queue tasks.
    """
    with tempfile.TemporaryDirectory(prefix="jarvis-sched-demo-") as td:
        return _demo_run(str(Path(td) / "demo.db"))


def _demo_run(db_path):
    conn = connect(db_path)
    seed(conn)
    lines = []
    task = claim(conn, "reliability", "worker-A")
    lines.append(f"1. worker-A claimed {task['id']}: {task['title']}")
    dup = claim(conn, "reliability", "worker-B")
    lines.append(f"2. duplicate claim by worker-B got: "
                 f"{dup['id'] if dup else None} (different task, never same)")
    if dup:
        complete(conn, dup["id"], "worker-B", "de00001",
                 "demo evidence: isolated run")
        review(conn, dup["id"], "quality-guardian", True, "demo pass")
    complete(conn, task["id"], "worker-A", "de00123",
             "demo evidence: 12 passed")
    lines.append("3. worker-A completed -> awaiting_review (not self-closed)")
    self_rev = review(conn, task["id"], "worker-A", True, "self")
    lines.append(f"4. self-review rejected: {self_rev['reason']}")
    result = review(conn, task["id"], "quality-guardian", True,
                    "evidence verified")
    nxt = result["next"]
    lines.append(f"5. QG pass -> closed; auto-claimed next for worker-A: "
                 f"{nxt['id'] if nxt else None}: "
                 f"{nxt['title'] if nxt else '-'}")
    lines.append(f"6. route status: {json.dumps(status(conn)['reliability'])}")
    conn.close()
    return lines


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default=".jarvis-autonomous/tasks.db")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init")
    p = sub.add_parser("claim"); p.add_argument("route"); p.add_argument("owner")
    p = sub.add_parser("complete")
    p.add_argument("task"); p.add_argument("owner")
    p.add_argument("commit"); p.add_argument("evidence")
    p = sub.add_parser("review")
    p.add_argument("task"); p.add_argument("reviewer")
    p.add_argument("verdict", choices=("pass", "fail")); p.add_argument("note")
    p.add_argument("--next-owner")
    sub.add_parser("tick")   # patrol: recover leases, replenish, report
    sub.add_parser("status")
    sub.add_parser("demo")
    args = parser.parse_args(argv)
    if args.cmd == "demo":
        print("\n".join(demo()))
        return 0
    Path(args.db).parent.mkdir(parents=True, exist_ok=True)
    conn = connect(args.db)
    if args.cmd == "init":
        print(f"seeded {seed(conn)} tasks; status={json.dumps(status(conn))}")
    elif args.cmd == "claim":
        task = claim(conn, args.route, args.owner)
        print(json.dumps(task, ensure_ascii=False) if task else "NONE")
    elif args.cmd == "complete":
        print(complete(conn, args.task, args.owner, args.commit, args.evidence))
    elif args.cmd == "review":
        print(json.dumps(review(conn, args.task, args.reviewer,
                                args.verdict == "pass", args.note,
                                args.next_owner), ensure_ascii=False,
                         default=str))
    elif args.cmd == "tick":
        recovered = recover_expired(conn)
        promoted = {r: replenish(conn, r) for r in ROUTES}
        print(json.dumps({"recovered": recovered, "promoted": promoted,
                          "status": status(conn)}, ensure_ascii=False))
    elif args.cmd == "status":
        print(json.dumps(status(conn), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
