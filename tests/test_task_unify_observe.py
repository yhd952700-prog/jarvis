"""任务合一④观察窗 + ⑤删旧表后口径守卫。

新装不建 A team_tasks/观察账本，观察读数报已删；存量库观察
epoch 不因重开重置，外部写 A 仍被触发器计数使 gate 失效，
触发器缺失 fail-closed 且重开不悄悄补建掩盖。
"""
import json
import sqlite3

from src.ai.team_store import TeamStore, _OBS_SCHEMA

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
"""


def _seed_legacy(path, *, baseline):
    conn = sqlite3.connect(str(path))
    conn.executescript(_LEGACY_DDL)
    conn.executescript(_OBS_SCHEMA)
    conn.execute(
        "INSERT INTO team_tasks(task_id, role, agent_id, title, status,"
        " created_at) VALUES ('team_task_old', 'coder', 'a', '旧活',"
        " 'done', 1.0)")
    conn.execute(
        "INSERT INTO team_task_write_obs_meta(id, epoch, baseline_json)"
        " VALUES (1, 1000.0, ?)", (json.dumps(baseline),))
    conn.commit(); conn.close()


def test_fresh_install_no_legacy_lifecycle_zero_a_writes(tmp_path):
    path = tmp_path / "team.db"
    s = TeamStore(str(path))
    obs = s.task_write_observation()
    assert obs["dropped"] is True and obs["zero_writes"] is True
    t = s.create_task(role="researcher", title="新活")
    s.update_progress(t["task_id"], 1)
    s.complete_task(t["task_id"], "干完")
    conn = sqlite3.connect(str(path))
    tables = {r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'")}
    conn.close()
    assert "team_tasks" not in tables


def test_stock_epoch_not_reset_on_reopen(tmp_path):
    path = tmp_path / "team.db"
    _seed_legacy(path, baseline={})  # 窗内有写入，表保留观察
    first = TeamStore(str(path))
    assert first.task_write_observation()["epoch"] == 1000.0
    second = TeamStore(str(path))
    assert second.task_write_observation()["epoch"] == 1000.0


def test_external_a_write_invalidates(tmp_path):
    path = tmp_path / "team.db"
    _seed_legacy(path, baseline={})
    s = TeamStore(str(path))
    s.begin_task_write_observation()
    assert s.task_write_observation()["zero_writes"] is True
    conn = sqlite3.connect(str(path))
    conn.execute(
        "INSERT INTO team_tasks(task_id, role, agent_id, title, status,"
        " created_at) VALUES ('team_task_ext', 'coder', 'a', '外写',"
        " 'running', 1.0)")
    conn.execute(
        "UPDATE team_tasks SET status='done' WHERE task_id='team_task_ext'")
    conn.execute("DELETE FROM team_tasks WHERE task_id='team_task_ext'")
    conn.commit(); conn.close()
    obs = s.task_write_observation()
    assert obs["zero_writes"] is False
    assert obs["by_op"]["insert"] >= 1
    assert obs["by_op"]["update"] >= 1
    assert obs["by_op"]["delete"] >= 1
    # epoch 已重置：本进程内即使再开窗也不删表。
    s.begin_task_write_observation()
    assert s.drop_legacy_team_tasks_if_safe()["dropped"] is False


def test_missing_trigger_fail_closed_not_recreated(tmp_path):
    path = tmp_path / "team.db"
    _seed_legacy(path, baseline={"insert": 1})
    conn = sqlite3.connect(str(path))
    conn.execute("DROP TRIGGER trg_team_tasks_obs_update")
    conn.commit(); conn.close()
    s = TeamStore(str(path))
    obs = s.task_write_observation()
    assert obs["gate_valid"] is False and obs["zero_writes"] is False
    conn = sqlite3.connect(str(path))
    triggers = {r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='trigger'")}
    tables = {r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'")}
    conn.close()
    assert "trg_team_tasks_obs_update" not in triggers  # 不掩盖缺失
    assert "team_tasks" in tables  # gate 失效不删表
