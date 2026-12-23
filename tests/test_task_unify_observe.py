"""任务合一④观察窗 + ⑤前置停写：A team_tasks 零写入门守卫。

停写落地后 TeamStore 建实例即自动开窗（已有 epoch 不重置）；
正常派活/进度只写台账，窗内零 A 写入；外部连接写 A 仍被
触发器计数使 gate 失效；触发器缺失 fail-closed。
"""
import sqlite3

from src.ai.team_store import TeamStore


def _store(tmp_path):
    return TeamStore(str(tmp_path / "team.db"))


def test_auto_epoch_on_stop_write_and_lifecycle_zero_a_writes(tmp_path):
    s = _store(tmp_path)
    obs = s.task_write_observation()
    assert obs["gate_valid"] is True and obs["zero_writes"] is True
    t = s.create_task(role="researcher", title="新活")
    s.update_progress(t["task_id"], 1)
    s.complete_task(t["task_id"], "干完")
    obs = s.task_write_observation()
    assert obs["gate_valid"] is True and obs["zero_writes"] is True
    assert obs["writes_since_epoch"] == 0
    s2 = _store(tmp_path)
    assert s2.task_write_observation()["epoch"] == obs["epoch"]


def test_external_a_write_invalidates(tmp_path):
    s = _store(tmp_path)
    s.begin_task_write_observation()
    assert s.task_write_observation()["zero_writes"] is True
    conn = sqlite3.connect(str(tmp_path / "team.db"))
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


def test_missing_trigger_fail_closed(tmp_path):
    s = _store(tmp_path)
    conn = sqlite3.connect(str(tmp_path / "team.db"))
    conn.execute("DROP TRIGGER trg_team_tasks_obs_update")
    conn.commit(); conn.close()
    obs = s.task_write_observation()
    assert obs["gate_valid"] is False and obs["zero_writes"] is False
