#!/usr/bin/env python
"""S3-1 upgrade / migration / rollback drill (see docs/UPGRADE-MIGRATION-ROLLBACK.md).

Repeatable, parameterised drill:

  1. Build an "old-form" sample data dir: main SQLite DB migrated only up to
     --old-revision (default: one step below head), seeded with sentinel rows
     in the five acceptance categories (accounts, bots/employees, ledger,
     knowledge, settings), plus a non-DB settings.json file.
  2. Take a pre-upgrade backup of the whole data dir and verify it is readable
     (manifest match, sqlite integrity_check, row counts) -- rule section 1.
  3. Copy the data dir, run this tree's alembic chain `upgrade head` on the
     copy, then run the section-4 acceptance checks item by item.
  4. Simulate a migration failure (stamp the DB at an unknown revision so the
     migration must refuse/fail), then execute the section-6 rollback:
     park the failed dir, restore the backup wholesale.
  5. Verify the restored dir is back to the exact pre-upgrade state
     (file manifest hashes, revision, integrity, sentinel rows).

Old-form provenance: the 0.6.0 release tree (YHD-release2) ships the same
alembic chain 001..008 as this tree, so "old form" here means the same chain
stopped at the previous revision -- i.e. exactly the state a 0.6.0 user who
has not yet received the newest revision is in. Sentinel values use the
DRILL- prefix so they can never be confused with real user data.

Usage:
  python scripts/upgrade_drill.py --repo <tree> --work-dir <scratch dir>
      [--python <interpreter>] [--old-revision 006] [--report <json path>]

Exit code 0 iff every check PASSes. A human-readable per-item report is
printed to stdout; with --report it is also written as JSON.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

RESULTS: list[dict] = []


def check(name: str, ok: bool, detail: str = "") -> bool:
    RESULTS.append({"check": name, "result": "PASS" if ok else "FAIL",
                    "detail": detail})
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" -- {detail}" if detail else ""))
    return ok


def sha256(p: Path) -> str:
    with open(p, "rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def manifest(root: Path) -> dict:
    out = {}
    for p in sorted(root.rglob("*")):
        if p.is_file():
            out[str(p.relative_to(root))] = {"size": p.stat().st_size,
                                             "sha256": sha256(p)}
    return out


def alembic(repo: Path, python: str, db: Path, *args: str) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env["DATABASE_URL"] = "sqlite:///" + str(db).replace("\\", "/")
    env.setdefault("TMPDIR", str(db.parent))
    return subprocess.run(
        [python, "-m", "alembic", "-c", str(repo / "alembic.ini"), *args],
        cwd=str(repo), env=env, capture_output=True, text=True, timeout=600)


# Deliberately bare (census batch 9 terminal disposition,
# database-0840cb322792): all 3 connects in this script (sql()
# read probe, seed() sentinel writer, failure-sim revision stamp)
# stay bare because this drill is cross-tree stdlib-only by
# design -- --repo drills any checkout, including old-form trees
# that predate src.common.sqlite_connection, so importing the
# sole connection entry from the drilled or own tree would break
# the contract the drill exists to verify. Every DB touched is a
# throwaway drill copy under --work-dir, never a live store, so
# no dual-write authority is created. Registered as drill in
# tests/test_h_bare_connect_fk_audit.py.
def sql(db: Path, q: str, args=()):
    con = sqlite3.connect(str(db))
    try:
        return con.execute(q, args).fetchall()
    finally:
        con.close()


def revision_of(db: Path):
    try:
        rows = sql(db, "SELECT version_num FROM alembic_version")
        return rows[0][0] if rows else None
    except sqlite3.Error:
        return None


def integrity_ok(db: Path) -> bool:
    try:
        return sql(db, "PRAGMA integrity_check")[0][0] == "ok"
    except sqlite3.Error:
        return False


def tables_of(db: Path) -> set:
    return {r[0] for r in sql(db, "SELECT name FROM sqlite_master WHERE type='table'")}


def seed(db: Path) -> dict:
    """Insert one sentinel row per acceptance category; return {table: count}."""
    con = sqlite3.connect(str(db))
    tables = {r[0] for r in con.execute(
        "SELECT name FROM sqlite_master WHERE type='table'")}
    wanted = {
        "rbac_users": {"id": "DRILL-user-1", "username": "drill_admin",
                       "email": "drill@example.invalid",
                       "password_hash": "DRILL-hash", "is_active": 1,
                       "is_superuser": 1, "metadata": "{}"},
        "agent_sessions": {"id": "DRILL-session-1", "agent_id": "DRILL-bot-1",
                           "status": "active"},
        "cost_tracking": {"id": "DRILL-cost-1", "user_id": "DRILL-user-1",
                          "model": "DRILL-model", "prompt_tokens": 11,
                          "completion_tokens": 7, "total_tokens": 18,
                          "cost_usd": 0.42, "metadata": "{}"},
        "memory_items": {"id": "DRILL-mem-1",
                         "content": "DRILL knowledge sentinel zebra-731",
                         "tier": "semantic", "metadata": "{}", "tags": "[]",
                         "user_id": "DRILL-user-1"},
        "system_configurations": {"id": "DRILL-cfg-1", "key": "drill_setting",
                                  "value": "DRILL-value-1"},
        "user_preferences": {"id": "DRILL-pref-1", "user_id": "DRILL-user-1",
                             "preferences": "{}"},
        "goals": {"id": "DRILL-goal-1", "title": "DRILL goal",
                  "description": "drill", "status": "active"},
        "tasks": {"id": "DRILL-task-1", "goal_id": "DRILL-goal-1",
                  "description": "DRILL task", "task_type": "general",
                  "status": "pending", "depends_on": "[]", "metadata": "{}"},
    }
    counts = {}
    for table, vals in wanted.items():
        if table not in tables:
            continue
        cols = {r[1]: r for r in con.execute(f"PRAGMA table_info({table})")}
        row = {k: v for k, v in vals.items() if k in cols}
        for name, r in cols.items():
            if name in row:
                continue
            notnull, dflt, pk = r[3], r[4], r[5]
            if notnull and dflt is None and not pk:
                typ = (r[2] or "").upper()
                row[name] = 0 if ("INT" in typ or "REAL" in typ or "FLOA" in typ) else "DRILL"
            elif pk and name not in row and (r[2] or "").upper().startswith("INT"):
                pass  # autoincrement
        if not row:
            continue
        con.execute(
            f"INSERT INTO {table} ({','.join(row)}) VALUES ({','.join('?' * len(row))})",
            list(row.values()))
        counts[table] = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    con.commit()
    con.close()
    return counts


def row_counts(db: Path, tables) -> dict:
    return {t: sql(db, f"SELECT COUNT(*) FROM {t}")[0][0] for t in tables}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True, help="code tree to test (any checkout)")
    ap.add_argument("--work-dir", required=True, help="scratch dir for drill data")
    ap.add_argument("--python", default=sys.executable)
    ap.add_argument("--old-revision", default="006",
                    help="revision the old-form sample is built at (default 006)")
    ap.add_argument("--report", default=None, help="optional JSON report path")
    a = ap.parse_args()
    repo, work = Path(a.repo).resolve(), Path(a.work_dir).resolve()
    if work.exists():
        shutil.rmtree(work)
    (work / "data-old").mkdir(parents=True)
    data_old = work / "data-old"
    db_old = data_old / "app.db"
    (data_old / "settings.json").write_text(
        json.dumps({"drill_setting": "DRILL-value-1", "theme": "drill"}),
        encoding="utf-8")

    # -- 1. old-form sample -------------------------------------------------
    r = alembic(repo, a.python, db_old, "upgrade", a.old_revision)
    if not check("old-form: alembic upgrade to old revision exits 0",
                 r.returncode == 0, (r.stderr or r.stdout).strip().splitlines()[-1:] and
                 (r.stderr or "").strip().splitlines()[-1] if r.returncode else
                 f"at revision {a.old_revision}"):
        return finish(a, work)
    check("old-form: revision stamped", revision_of(db_old) == a.old_revision,
          f"revision={revision_of(db_old)}")
    counts_before = seed(db_old)
    check("old-form: sentinel rows seeded in >=4 categories",
          len(counts_before) >= 4, f"seeded tables={sorted(counts_before)}")
    man_before = manifest(data_old)
    (work / "manifest-before.json").write_text(json.dumps(man_before, indent=1))

    # -- 2. backup + readability verification (rule section 1) --------------
    backup = work / "backup-pre-upgrade"
    shutil.copytree(data_old, backup)
    man_backup = manifest(backup)
    check("backup: manifest matches source",
          {k: v["sha256"] for k, v in man_backup.items()} ==
          {k: v["sha256"] for k, v in man_before.items()},
          f"{len(man_backup)} files")
    check("backup: sqlite integrity_check ok", integrity_ok(backup / "app.db"))
    check("backup: row counts match pre-upgrade snapshot",
          row_counts(backup / "app.db", counts_before) == counts_before)

    # -- 3. migrate a copy to head + section-4 acceptance -------------------
    data_new = work / "data-new"
    shutil.copytree(data_old, data_new)
    db_new = data_new / "app.db"
    r = alembic(repo, a.python, db_new, "upgrade", "head")
    check("migration: upgrade head exits 0", r.returncode == 0,
          (r.stderr or "").strip().splitlines()[-1] if r.returncode else "rc=0")
    head = alembic(repo, a.python, db_new, "heads")
    head_rev = (head.stdout.strip().split() or ["?"])[0]
    check("migration: alembic_version == head",
          revision_of(db_new) == head_rev, f"rev={revision_of(db_new)} head={head_rev}")
    check("acceptance/structure: integrity_check ok after migration",
          integrity_ok(db_new))
    counts_after = row_counts(db_new, counts_before)
    check("acceptance: row counts preserved for all seeded categories",
          counts_after == counts_before,
          f"before={counts_before} after={counts_after}")
    if "rbac_users" in counts_before:
        rows = sql(db_new, "SELECT username FROM rbac_users WHERE id='DRILL-user-1'")
        check("acceptance/accounts: sentinel account intact",
              rows == [("drill_admin",)], str(rows))
    if "memory_items" in counts_before:
        rows = sql(db_new, "SELECT id FROM memory_items WHERE content LIKE '%zebra-731%'")
        check("acceptance/knowledge: sentinel retrievable by keyword",
              rows == [("DRILL-mem-1",)], str(rows))
    if "cost_tracking" in counts_before:
        rows = sql(db_new, "SELECT cost_usd FROM cost_tracking WHERE id='DRILL-cost-1'")
        check("acceptance/ledger: sentinel ledger value intact",
              rows == [(0.42,)], str(rows))
    if "tasks" in counts_before:
        cols = {r[1] for r in sql(db_new, "PRAGMA table_info(tasks)")}
        rows = sql(db_new, "SELECT due_date FROM tasks WHERE id='DRILL-task-1'") \
            if "due_date" in cols else []
        check("acceptance/structure: new column present, old rows get NULL (no fabricated data)",
              "due_date" in cols and rows == [(None,)],
              f"due_date in cols={'due_date' in cols}, rows={rows}")
    check("acceptance/files: non-DB files untouched by migration",
          json.loads((data_new / "settings.json").read_text())["drill_setting"]
          == "DRILL-value-1")

    # -- 4. downgrade path (secondary rollback mechanism) -------------------
    r = alembic(repo, a.python, db_new, "downgrade", a.old_revision)
    check("rollback-path: alembic downgrade to old revision exits 0 and keeps data",
          r.returncode == 0 and revision_of(db_new) == a.old_revision
          and row_counts(db_new, counts_before) == counts_before,
          f"rc={r.returncode} rev={revision_of(db_new)}")

    # -- 5. simulated failure + section-6 rollback --------------------------
    data_fail = work / "data-fail"
    shutil.copytree(data_old, data_fail)
    db_fail = data_fail / "app.db"
    con = sqlite3.connect(str(db_fail))
    con.execute("UPDATE alembic_version SET version_num='999_unknown'")
    con.commit(); con.close()
    r = alembic(repo, a.python, db_fail, "upgrade", "head")
    check("failure-sim: migration on unknown revision fails loudly (rc != 0)",
          r.returncode != 0, f"rc={r.returncode}")
    # rollback: park failed dir, restore backup wholesale
    parked = work / "data.failed-drill"
    data_fail.rename(parked)
    restored = work / "data-restored"
    shutil.copytree(backup, restored)
    man_restored = manifest(restored)
    check("rollback: restored manifest identical to pre-upgrade manifest",
          {k: v["sha256"] for k, v in man_restored.items()} ==
          {k: v["sha256"] for k, v in man_before.items()},
          f"{len(man_restored)} files")
    check("rollback: revision back to old revision",
          revision_of(restored / "app.db") == a.old_revision,
          f"rev={revision_of(restored / 'app.db')}")
    check("rollback: integrity ok + sentinel rows intact after restore",
          integrity_ok(restored / "app.db")
          and row_counts(restored / "app.db", counts_before) == counts_before)
    return finish(a, work)


def finish(a, work) -> int:
    failed = [r for r in RESULTS if r["result"] == "FAIL"]
    verdict = "PASS" if not failed else "FAIL"
    print(f"\nRESULT: {verdict} ({len(RESULTS) - len(failed)}/{len(RESULTS)} checks passed)")
    if a.report:
        Path(a.report).parent.mkdir(parents=True, exist_ok=True)
        Path(a.report).write_text(json.dumps(
            {"verdict": verdict, "repo": a.repo, "checks": RESULTS}, indent=1,
            ensure_ascii=False), encoding="utf-8")
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
