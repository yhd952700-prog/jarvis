"""任务合一⑤删 A 旧表 team_tasks 安全迁移守卫（Hughes 2026-12-23 批准）。

新装不建旧表/观察账本；存量库仅当观察 epoch 在本进程打开前已
存在、窗内零写入、对账零差（存量实体+执行记录全迁台账）且
备份校验通过时才 DROP 旧表+触发器+观察账本；任一门失败
fail-closed 不删，修复后可重试，重复执行幂等。
"""
import json
import sqlite3

from src.ai.team_store import TeamStore

_LEGACY_DDL = """
CREATE TABLE team_tasks (
    task_id TEXT PRIMARY KEY, role TEXT NOT NULL, agent_id TEXT NOT NULL,
    title TEXT NOT NULL, plan_id TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'pending',
    step_index INTEGER NOT NULL DEFAULT 0,
    step_total INTEGER NOT NULL DEFAULT 1,
    result_text TEXT NOT NULL DEFAULT '',
    artifacts_json TEXT NOT NULL DEFAULT '[]',
    sources_json TEXT NOT NULL DEFAULT '[]',
    error TEXT NOT NULL DEFAULT '', tokens_used INTEGER,
    tokens_estimated INTEGER NOT NULL DEFAULT 0,
    created_at REAL NOT NULL, started_at REAL, ended_at REAL,
    correlation_id TEXT NOT NULL DEFAULT '',
    meta_json TEXT NOT NULL DEFAULT '{}'
);
CREATE TABLE team_task_write_obs (
    op TEXT PRIMARY KEY, write_count INTEGER NOT NULL DEFAULT 0, last_at REAL
);
CREATE TABLE team_task_write_obs_meta (
    id INTEGER PRIMARY KEY CHECK (id = 1), epoch REAL,
    baseline_json TEXT NOT NULL DEFAULT '{}'
);
CREATE TRIGGER trg_team_tasks_obs_insert AFTER INSERT ON team_tasks BEGIN
    INSERT INTO team_task_write_obs(op, write_count, last_at)
    VALUES ('insert', 1, 1.0) ON CONFLICT(op) DO UPDATE
    SET write_count = write_count + 1, last_at = excluded.last_at;
END;
CREATE TRIGGER trg_team_tasks_obs_update AFTER UPDATE ON team_tasks BEGIN
    INSERT INTO team_task_write_obs(op, write_count, last_at)
    VALUES ('update', 1, 1.0) ON CONFLICT(op) DO UPDATE
    SET write_count = write_count + 1, last_at = excluded.last_at;
END;
CREATE TRIGGER trg_team_tasks_obs_delete AFTER DELETE ON team_tasks BEGIN
    INSERT INTO team_task_write_obs(op, write_count, last_at)
    VALUES ('delete', 1, 1.0) ON CONFLICT(op) DO UPDATE
    SET write_count = write_count + 1, last_at = excluded.last_at;
END;
"""


def _tables(path):
    conn = sqlite3.connect(str(path))
    try:
        return {r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type IN ('table','trigger')")}
    finally:
        conn.close()


def _seed_legacy(path, *, epoch=1000.0, baseline=None, with_obs=True,
                 rows=(("team_task_legacy", "旧活", "done", "干完了"),)):
    conn = sqlite3.connect(str(path))
    conn.executescript(_LEGACY_DDL if with_obs else _LEGACY_DDL.split(
        "CREATE TABLE team_task_write_obs")[0])
    for task_id, title, status, result in rows:
        conn.execute(
            "INSERT INTO team_tasks(task_id, role, agent_id, title, status,"
            " step_index, step_total, result_text, created_at, ended_at,"
            " correlation_id, meta_json) VALUES (?,?,?,?,?,1,1,?,1000.0,"
            "1001.0,?,'{}')",
            (task_id, "researcher", "agent-1", title, status, result, task_id))
    if with_obs:
        # 存量行是 epoch 前写入：基线含 insert 计数，窗内零写入。
        base = {"insert": len(rows)} if baseline is None else baseline
        conn.execute(
            "INSERT INTO team_task_write_obs_meta(id, epoch, baseline_json)"
            " VALUES (1, ?, ?)", (epoch, json.dumps(base)))
    conn.commit(); conn.close()


def _seed_ledger_entity(ledger_db, *, source="team", title="旧活",
                        status="completed"):
    """直写台账实体行（避 sync_view_task 的 sidecar 判定，稀疏树可跑）。"""
    from src.gateway.task_ledger import TaskLedger
    TaskLedger(str(ledger_db))  # 建 schema
    conn = sqlite3.connect(str(ledger_db))
    conn.execute(
        "INSERT INTO tasks(task_id, goal_id, title, description, status,"
        " status_source, assignee_type, assignee_id, assignee_name,"
        " owner_account_id, space_id, artifacts_json, error, created_at,"
        " started_at, completed_at, updated_at, priority, source,"
        " last_seen_at) VALUES ('team_task_legacy','','" + title + "','',?,"
        " 'team','bot','agent-1','researcher','',NULL,'[]',NULL,1000.0,"
        " NULL,1001.0,1001.0,'medium',?,1001.0)", (status, source))
    conn.commit(); conn.close()


def test_fresh_install_never_creates_legacy_table(tmp_path):
    path = tmp_path / "team.db"
    store = TeamStore(str(path))
    assert "team_tasks" not in _tables(path)
    assert "team_task_write_obs" not in _tables(path)
    assert "team_task_write_obs_meta" not in _tables(path)
    obs = store.task_write_observation()
    assert obs["dropped"] is True and obs["zero_writes"] is True
    task = store.create_task(role="coder", title="新活")
    store.complete_task(task["task_id"], "好")
    store.begin_task_write_observation()  # 不得复活旧表
    assert "team_tasks" not in _tables(path)
    again = TeamStore(str(path))
    assert again.get_task(task["task_id"])["status"] == "done"
    assert "team_tasks" not in _tables(path)
    report = again.drop_legacy_team_tasks_if_safe()
    assert report["dropped"] is True and report["already_dropped"] is True


def test_stock_migrated_backed_up_and_dropped_on_open(tmp_path):
    path = tmp_path / "team.db"
    _seed_legacy(path)
    store = TeamStore(str(path))
    tables = _tables(path)
    assert "team_tasks" not in tables
    assert "team_task_write_obs" not in tables
    assert "team_task_write_obs_meta" not in tables
    assert not any(t.startswith("trg_team_tasks_obs") for t in tables)
    got = store.get_task("team_task_legacy")
    assert got["status"] == "done" and got["result_text"] == "干完了"
    backups = list(tmp_path.glob("team.db.team-tasks-backup-*.db"))
    assert len(backups) == 1
    conn = sqlite3.connect(str(backups[0]))
    row = conn.execute(
        "SELECT title, result_text FROM team_tasks"
        " WHERE task_id='team_task_legacy'").fetchone()
    conn.close()
    assert row == ("旧活", "干完了")
    # 重开幂等：不复活、不重复备份。
    TeamStore(str(path))
    assert "team_tasks" not in _tables(path)
    assert len(list(tmp_path.glob("team.db.team-tasks-backup-*.db"))) == 1


def test_writes_in_window_block_drop(tmp_path):
    path = tmp_path / "team.db"
    _seed_legacy(path, baseline={})  # insert 计数在窗内
    store = TeamStore(str(path))
    assert "team_tasks" in _tables(path)
    assert store.task_write_observation()["zero_writes"] is False
    report = store.drop_legacy_team_tasks_if_safe()
    assert report["dropped"] is False and "team_tasks" in _tables(path)


def test_no_epoch_yet_opens_window_first_drops_next_open(tmp_path):
    path = tmp_path / "team.db"
    _seed_legacy(path, with_obs=False)
    first = TeamStore(str(path))
    assert "team_tasks" in _tables(path)  # 本次只开窗，不假报观察零
    assert first.task_write_observation()["gate_valid"] is True
    assert first.task_write_observation()["zero_writes"] is True
    second = TeamStore(str(path))
    assert "team_tasks" not in _tables(path)
    assert second.get_task("team_task_legacy")["result_text"] == "干完了"


def test_conflict_with_other_source_blocks_drop(tmp_path):
    path = tmp_path / "team.db"
    _seed_legacy(path)
    ledger_db = tmp_path / "jarvis_tasks.db"
    from src.gateway.task_ledger import TaskLedger
    _seed_ledger_entity(ledger_db, source="manual", title="别人的",
                        status="running")
    from src.gateway.task_ledger import TaskLedger
    ledger = TaskLedger(str(ledger_db))
    store = TeamStore(str(path), ledger_path=str(ledger_db))
    assert "team_tasks" in _tables(path)
    assert ledger.get_task("team_task_legacy")["source"] == "manual"


def test_human_hold_mismatch_blocks_drop(tmp_path):
    path = tmp_path / "team.db"
    _seed_legacy(path)
    ledger_db = tmp_path / "jarvis_tasks.db"
    from src.gateway.task_ledger import TaskLedger
    ledger = TaskLedger(str(ledger_db))
    ledger.sync_team_execution({
        "task_id": "team_task_legacy", "role": "researcher",
        "agent_id": "agent-1", "title": "旧活", "status": "done",
        "step_index": 1, "step_total": 1, "result_text": "干完了",
        "artifacts": [], "sources": [], "error": "", "created_at": 1000.0,
        "ended_at": 1001.0, "correlation_id": "team_task_legacy",
        "meta": {}})
    conn = sqlite3.connect(str(ledger_db))
    conn.execute("UPDATE tasks SET title='人工改的', human_hold=1"
                 " WHERE task_id='team_task_legacy'")
    conn.commit(); conn.close()
    TeamStore(str(path), ledger_path=str(ledger_db))
    assert "team_tasks" in _tables(path)


def test_entity_without_execution_record_backfilled_before_drop(tmp_path):
    path = tmp_path / "team.db"
    _seed_legacy(path)
    ledger_db = tmp_path / "jarvis_tasks.db"
    from src.gateway.task_ledger import TaskLedger
    _seed_ledger_entity(ledger_db)
    ledger = TaskLedger(str(ledger_db))
    assert ledger.get_team_execution("team_task_legacy") is None
    store = TeamStore(str(path), ledger_path=str(ledger_db))
    assert "team_tasks" not in _tables(path)
    assert store.get_task("team_task_legacy")["result_text"] == "干完了"


def test_backup_failure_keeps_table_then_retry_drops(tmp_path, monkeypatch):
    path = tmp_path / "team.db"
    _seed_legacy(path)
    ledger_db = tmp_path / "jarvis_tasks.db"
    from src.gateway.task_ledger import TaskLedger
    _seed_ledger_entity(ledger_db, source="manual", title="别人的",
                        status="running")
    store = TeamStore(str(path), ledger_path=str(ledger_db))
    assert "team_tasks" in _tables(path)
    conn = sqlite3.connect(str(ledger_db))
    conn.execute("DELETE FROM tasks WHERE task_id='team_task_legacy'")
    conn.commit(); conn.close()

    def boom(*args, **kwargs):
        raise OSError("disk full")
    monkeypatch.setattr(store, "_backup_legacy_db", boom)
    report = store.drop_legacy_team_tasks_if_safe()
    assert report["dropped"] is False and "team_tasks" in _tables(path)
    monkeypatch.undo()
    report = store.drop_legacy_team_tasks_if_safe()
    assert report["dropped"] is True and "team_tasks" not in _tables(path)
    assert store.get_task("team_task_legacy")["result_text"] == "干完了"


# ── DROP 门核查 2026-12-24：账本损坏/绕过面 fail-closed 守卫 ──

def _ext(path, sql):
    conn = sqlite3.connect(str(path))
    conn.execute(sql)
    conn.commit()
    conn.close()


def test_obs_rows_cleared_after_window_write_blocks_drop(tmp_path):
    path = tmp_path / "team.db"
    _seed_legacy(path)
    _ext(path, "UPDATE team_tasks SET title='窗内改'")
    _ext(path, "DELETE FROM team_task_write_obs")  # 账本行被清
    store = TeamStore(str(path))
    obs = store.task_write_observation()
    assert obs["gate_valid"] is False and obs["zero_writes"] is False
    assert "team_tasks" in _tables(path)


def test_inflated_baseline_blocks_drop(tmp_path):
    path = tmp_path / "team.db"
    _seed_legacy(path, baseline={"insert": 999, "update": 999})
    _ext(path, "UPDATE team_tasks SET title='窗内改'")
    store = TeamStore(str(path))
    assert store.task_write_observation()["gate_valid"] is False
    assert "team_tasks" in _tables(path)


def test_inert_trigger_same_name_blocks_drop(tmp_path):
    path = tmp_path / "team.db"
    _seed_legacy(path)
    _ext(path, "DROP TRIGGER trg_team_tasks_obs_update")
    _ext(path, "CREATE TRIGGER trg_team_tasks_obs_update"
               " AFTER UPDATE ON team_tasks BEGIN SELECT 1; END")
    _ext(path, "UPDATE team_tasks SET title='窗内改'")
    store = TeamStore(str(path))
    assert store.task_write_observation()["gate_valid"] is False
    assert "team_tasks" in _tables(path)


def test_negative_write_count_blocks_drop(tmp_path):
    path = tmp_path / "team.db"
    _seed_legacy(path)
    _ext(path, "UPDATE team_tasks SET title='窗内改'")
    _ext(path, "UPDATE team_task_write_obs SET write_count=-5"
               " WHERE op='update'")
    store = TeamStore(str(path))
    assert store.task_write_observation()["gate_valid"] is False
    assert "team_tasks" in _tables(path)


def test_future_epoch_blocks_drop(tmp_path):
    path = tmp_path / "team.db"
    _seed_legacy(path, epoch=99999999999.0)
    store = TeamStore(str(path))
    assert store.task_write_observation()["gate_valid"] is False
    assert "team_tasks" in _tables(path)


def test_corrupt_obs_ledger_does_not_crash_construction(tmp_path):
    path = tmp_path / "team.db"
    _seed_legacy(path)
    _ext(path, "UPDATE team_task_write_obs_meta SET epoch='abc'")
    store = TeamStore(str(path))  # 不抛错，fail-closed 留表
    assert store.task_write_observation()["gate_valid"] is False
    assert "team_tasks" in _tables(path)

    path2 = tmp_path / "team2.db"
    _seed_legacy(path2)
    _ext(path2, "DROP TABLE team_task_write_obs")
    _ext(path2, "UPDATE team_task_write_obs_meta SET epoch=NULL")
    store2 = TeamStore(str(path2))
    assert store2.task_write_observation()["zero_writes"] is False
    assert "team_tasks" in _tables(path2)


def test_corrupt_existing_backup_quarantined_and_retry_drops(tmp_path):
    # 先在同内容库上生成真备份名，再往目标目录预置同名垃圾。
    donor = tmp_path / "donor"
    donor.mkdir()
    _seed_legacy(donor / "team.db")
    TeamStore(str(donor / "team.db"))
    backup_name = next(donor.glob("team.db.team-tasks-backup-*.db")).name
    path = tmp_path / "team.db"
    _seed_legacy(path)
    (tmp_path / backup_name).write_bytes(b"garbage")
    store = TeamStore(str(path))
    assert "team_tasks" not in _tables(path)  # 隔离坏备份后重建并删
    quarantined = list(tmp_path.glob(backup_name + ".corrupt-*"))
    assert len(quarantined) == 1
    assert quarantined[0].read_bytes() == b"garbage"  # 留底不删
    conn = sqlite3.connect(str(tmp_path / backup_name))
    assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    assert conn.execute(
        "SELECT title FROM team_tasks").fetchone()[0] == "旧活"
    conn.close()


def test_reused_backup_forced_0600(tmp_path):
    import os
    import shutil
    import stat as stat_mod
    donor = tmp_path / "donor"
    donor.mkdir()
    _seed_legacy(donor / "team.db")
    TeamStore(str(donor / "team.db"))
    backup = next(donor.glob("team.db.team-tasks-backup-*.db"))
    path = tmp_path / "team.db"
    _seed_legacy(path)
    reused = tmp_path / backup.name
    shutil.copyfile(backup, reused)
    os.chmod(reused, 0o644)
    TeamStore(str(path))
    assert "team_tasks" not in _tables(path)
    assert stat_mod.S_IMODE(os.stat(reused).st_mode) == 0o600


def test_bad_json_legacy_row_reports_not_raises(tmp_path):
    path = tmp_path / "team.db"
    _seed_legacy(path)
    _ext(path, "UPDATE team_tasks SET artifacts_json='{bad'")
    _ext(path, "UPDATE team_task_write_obs_meta"
               " SET baseline_json='{\"insert\":1,\"update\":1}'")
    store = TeamStore(str(path))
    report = store.drop_legacy_team_tasks_if_safe()
    assert report["dropped"] is False
    assert "unreadable" in report["reason"]
    assert "team_tasks" in _tables(path)


def test_external_drop_reports_already_dropped(tmp_path):
    path = tmp_path / "team.db"
    _seed_legacy(path, baseline={})  # 窗内写入，本进程不删
    store = TeamStore(str(path))
    assert "team_tasks" in _tables(path)
    conn = sqlite3.connect(str(path))
    for trigger in ("trg_team_tasks_obs_insert",
                    "trg_team_tasks_obs_update",
                    "trg_team_tasks_obs_delete"):
        conn.execute(f"DROP TRIGGER {trigger}")
    conn.execute("DROP TABLE team_tasks")
    conn.execute("DROP TABLE team_task_write_obs")
    conn.execute("DROP TABLE team_task_write_obs_meta")
    conn.commit(); conn.close()
    report = store.drop_legacy_team_tasks_if_safe()
    assert report["dropped"] is True and report["already_dropped"] is True
