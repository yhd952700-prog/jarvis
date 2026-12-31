"""任务合一⑤：执行记录迁台账 runs/steps + 删 A team_tasks。

新派活/进度/终态/待批全生命周期只写统一台账（tasks 实体 +
task_steps 执行记录 + task_runs 事件）；新装不建 A 旧表，
存量行在观察窗内只读、状态变化只进台账（删表门见
test_task_unify_drop_old_table）。
"""
import json
import sqlite3

from src.ai.team_store import TeamStore


def _tables(tmp_path):
    conn = sqlite3.connect(str(tmp_path / "team.db"))
    try:
        return {r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
    finally:
        conn.close()


def test_lifecycle_writes_ledger_not_a_table(tmp_path):
    store = TeamStore(str(tmp_path / "team.db"))
    held = store.create_held_task(
        role="analyst", title="发外部邮件", step_total=3,
        meta={"space_id": "space-1", "danger_kind": "send_message"})
    assert held["status"] == "awaiting_approval"
    running = store.mark_running(held["task_id"])
    assert running["status"] == "running" and running["started_at"]
    assert store.update_progress(held["task_id"], 2)["step_index"] == 2
    done = store.complete_task(
        held["task_id"], "发完了", artifacts=[{"name": "a.md"}],
        sources=["src-1"], tokens_used=42)
    assert done["status"] == "done" and done["step_index"] == 3
    assert done["result_text"] == "发完了" and done["sources"] == ["src-1"]
    # 终态守卫：晚归结果不改写。
    assert store.fail_task(held["task_id"], "晚归")["status"] == "done"

    assert "team_tasks" not in _tables(tmp_path)
    obs = store.task_write_observation()
    assert obs["dropped"] is True and obs["zero_writes"] is True

    ledger = store._ledger()  # 同进程复用，避免稀疏树 sidecar 归一
    conn = sqlite3.connect(str(tmp_path / "jarvis_tasks.db"))
    task = conn.execute(
        "SELECT source, status, space_id FROM tasks WHERE task_id=?",
        (held["task_id"],)).fetchone()
    conn.close()
    assert task == ("team", "completed", "space-1")
    steps = ledger.list_steps(held["task_id"])
    assert len(steps) == 1
    exec_rec = steps[0]["inputs"]["team_execution"]
    assert exec_rec["status"] == "done"
    assert exec_rec["result_text"] == "发完了"
    assert exec_rec["meta"]["danger_kind"] == "send_message"
    runs = ledger.list_runs(held["task_id"])
    assert any(r["event"] == "team_execution" for r in runs)


def test_reopen_reads_execution_from_ledger(tmp_path):
    path = str(tmp_path / "team.db")
    first = TeamStore(path)
    task = first.create_task(role="coder", title="写脚本", step_total=2)
    first.update_progress(task["task_id"], 1)
    second = TeamStore(path)
    got = second.get_task(task["task_id"])
    assert got["status"] == "running" and got["step_index"] == 1
    assert [t["task_id"] for t in second.list_tasks(role="coder")] == [
        task["task_id"]]
    member = second.get_member("coder")
    assert member["current_task"]["task_id"] == task["task_id"]
    assert "team_tasks" not in _tables(tmp_path)
    assert second.task_write_observation()["dropped"] is True


def test_legacy_stock_readable_and_transition_stops_a_write(tmp_path):
    path = str(tmp_path / "team.db")
    # 存量库播种：旧表 + 观察账本（窗内有写入，暂不删表）。
    from src.ai.team_store import _OBS_SCHEMA
    conn = sqlite3.connect(path)
    conn.executescript(
        "CREATE TABLE team_tasks (task_id TEXT PRIMARY KEY,"
        " role TEXT NOT NULL, agent_id TEXT NOT NULL, title TEXT NOT NULL,"
        " plan_id TEXT NOT NULL DEFAULT '',"
        " status TEXT NOT NULL DEFAULT 'pending',"
        " step_index INTEGER NOT NULL DEFAULT 0,"
        " step_total INTEGER NOT NULL DEFAULT 1,"
        " result_text TEXT NOT NULL DEFAULT '',"
        " artifacts_json TEXT NOT NULL DEFAULT '[]',"
        " sources_json TEXT NOT NULL DEFAULT '[]',"
        " error TEXT NOT NULL DEFAULT '', tokens_used INTEGER,"
        " tokens_estimated INTEGER NOT NULL DEFAULT 0,"
        " created_at REAL NOT NULL, started_at REAL, ended_at REAL,"
        " correlation_id TEXT NOT NULL DEFAULT '',"
        " meta_json TEXT NOT NULL DEFAULT '{}');")
    conn.executescript(_OBS_SCHEMA)
    conn.execute(
        "INSERT INTO team_task_write_obs_meta(id, epoch, baseline_json)"
        " VALUES (1, 1000.0, ?)", (json.dumps({}),))
    conn.execute(
        "INSERT INTO team_tasks(task_id, role, agent_id, title, status,"
        " step_index, step_total, created_at, correlation_id, meta_json)"
        " VALUES ('team_task_legacy', 'researcher', 'agent-1', '旧活',"
        " 'running', 1, 2, 1000.0, 'corr-legacy', '{}')")
    conn.commit(); conn.close()
    store = TeamStore(path)
    assert store.get_task("team_task_legacy")["title"] == "旧活"
    store.begin_task_write_observation()
    done = store.complete_task("team_task_legacy", "旧活干完")
    assert done["status"] == "done"
    # 存量行原样保留（不删不改），新状态只进台账，观察窗零 A 写。
    conn = sqlite3.connect(path)
    row = conn.execute(
        "SELECT status FROM team_tasks WHERE task_id='team_task_legacy'"
    ).fetchone()
    conn.close()
    assert row[0] == "running"
    assert store.get_task("team_task_legacy")["status"] == "done"
    assert store.task_write_observation()["zero_writes"] is True
