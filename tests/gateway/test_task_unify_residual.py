"""任务统一残留只读对账（第三至六期门前观察）：五项残留与台账对账。

只读铁律：报告函数绝不建库/写库——缺失文件报 present=False 且
文件仍不存在；存量库 mtime/内容不被改动。
"""
from __future__ import annotations

import json
import sqlite3

from src.gateway.task_unify_residual import residual_report


def _db(path, script, rows=()):
    conn = sqlite3.connect(str(path))
    conn.executescript(script)
    for sql, params in rows:
        conn.execute(sql, params)
    conn.commit()
    conn.close()
    return str(path)


def _ledger(tmp_path):
    # 直造台账行（状态已是七态）：同步语义由 test_task_unify_20261221
    # 覆盖，本文件只验只读对账，不拉起台账写路径/sidecar 驱动。
    return _db(
        tmp_path / "ledger.db",
        "CREATE TABLE tasks(task_id TEXT, title TEXT, status TEXT,"
        " source TEXT, space_id TEXT, human_hold INTEGER);",
        [
            ("INSERT INTO tasks VALUES(?,?,?,?,?,?)",
             ("stask-ok", "墙上活", "completed", "space_wall",
              "space-1", 0)),
            ("INSERT INTO tasks VALUES(?,?,?,?,?,?)",
             ("stask-orphan", "删空间残留", "pending_assignment",
              "space_wall", "space-gone", 0)),
            ("INSERT INTO tasks VALUES(?,?,?,?,?,?)",
             ("goal-ok", "目标一", "completed", "goal", None, 0)),
            ("INSERT INTO tasks VALUES(?,?,?,?,?,?)",
             ("rrun-ok", "例程", "completed", "routine", None, 0)),
        ])


def test_residual_report_five_sections_and_alarms(tmp_path):
    ledger_db = _ledger(tmp_path)
    company_db = _db(
        tmp_path / "company_space.db",
        "CREATE TABLE space_records(record_id TEXT, space_id TEXT,"
        " kind TEXT, payload TEXT, bot_id TEXT, created_at REAL);"
        "CREATE TABLE legacy_space_map(legacy_space_id TEXT,"
        " space_id TEXT, company_id TEXT, migrated_at REAL);",
        [
            ("INSERT INTO space_records VALUES(?,?,?,?,?,?)",
             ("r1", "space-1", "space_task", json.dumps(
                 {"item_id": "stask-ok", "title": "墙上活",
                  "status": "done", "assignee": ""}), "", 1.0)),
            ("INSERT INTO space_records VALUES(?,?,?,?,?,?)",
             ("r2", "space-1", "space_task", json.dumps(
                 {"item_id": "stask-missing", "title": "没进台账",
                  "status": "todo", "assignee": "alice"}), "", 2.0)),
            ("INSERT INTO space_records VALUES(?,?,?,?,?,?)",
             ("r3", "space-1", "space_task", "{bad json", "", 3.0)),
            ("INSERT INTO legacy_space_map VALUES(?,?,?,?)",
             ("legacy-1", "space-1", "company-1", 1.0)),
        ])
    goals = tmp_path / "jarvis_goals.json"
    goals.write_text(json.dumps({
        "goal-ok": {"goal_id": "goal-ok", "state": "completed",
                    "natural_language": "目标一", "tasks": []},
        "goal-missing": {"goal_id": "goal-missing", "state": "executing",
                         "natural_language": "目标二",
                         "tasks": [{"id": "s1", "status": "running"}]},
    }), encoding="utf-8")
    legacy_db = _db(
        tmp_path / "spaces.db",
        "CREATE TABLE spaces(space_id TEXT, name TEXT, intro TEXT,"
        " owner TEXT, created_at REAL, updated_at REAL);"
        "CREATE TABLE space_tasks(item_id TEXT, space_id TEXT,"
        " title TEXT, status TEXT, assignee TEXT, created_by TEXT,"
        " created_at REAL, updated_at REAL);",
        [
            ("INSERT INTO spaces VALUES(?,?,?,?,?,?)",
             ("legacy-1", "老一", "", "boss", 1.0, 1.0)),
            ("INSERT INTO spaces VALUES(?,?,?,?,?,?)",
             ("legacy-2", "老二", "", "boss", 2.0, 2.0)),
            ("INSERT INTO space_tasks VALUES(?,?,?,?,?,?,?,?)",
             ("lt-1", "legacy-2", "旧活", "todo", "", "boss", 1.0, 1.0)),
        ])
    drafts_db = _db(
        tmp_path / "task_drafts.db",
        "CREATE TABLE task_drafts(draft_id TEXT, source TEXT, title TEXT,"
        " detail TEXT, external_ref TEXT, from_label TEXT, status TEXT,"
        " account_id TEXT, created_at REAL, updated_at REAL);",
        [
            ("INSERT INTO task_drafts VALUES(?,?,?,?,?,?,?,?,?,?)",
             ("draft-1", "gmail", "确认过的", "", "", "", "confirmed",
              "boss", 1.0, 1.0)),
            ("INSERT INTO task_drafts VALUES(?,?,?,?,?,?,?,?,?,?)",
             ("draft-2", "whatsapp", "等确认", "", "", "", "draft",
              "boss", 2.0, 2.0)),
        ])
    scheduler_db = _db(
        tmp_path / "local_scheduler.db",
        "CREATE TABLE local_jobs(id INTEGER, job_key TEXT, job_name TEXT,"
        " payload TEXT, status TEXT, space_id TEXT);",
        [
            ("INSERT INTO local_jobs VALUES(?,?,?,?,?,?)",
             (1, "k1", "sys.tick", "{}", "completed", None)),
            ("INSERT INTO local_jobs VALUES(?,?,?,?,?,?)",
             (2, "k2", "goal.run", json.dumps({"task_id": "goal-ghost"}),
              "dead", None)),
            ("INSERT INTO local_jobs VALUES(?,?,?,?,?,?)",
             (3, "k3", "goal.run", json.dumps({"goal_id": "goal-ok"}),
              "pending", None)),
        ])
    routines_db = _db(
        tmp_path / "routines.db",
        "CREATE TABLE routine_runs(run_id TEXT, routine_id TEXT,"
        " status TEXT, started_at REAL, ended_at REAL);",
        [
            ("INSERT INTO routine_runs VALUES(?,?,?,?,?)",
             ("rrun-ok", "routine-1", "success", 1.0, 2.0)),
            ("INSERT INTO routine_runs VALUES(?,?,?,?,?)",
             ("rrun-missing", "routine-1", "failed", 3.0, 4.0)),
        ])

    report = residual_report(
        ledger_db=ledger_db, company_space_db=company_db,
        goals_json=str(goals), legacy_spaces_db=legacy_db,
        drafts_db=drafts_db, scheduler_db=scheduler_db,
        routines_db=routines_db)

    wall = report["space_task_wall"]
    assert wall["wall_items"] == 2 and wall["bad_payloads"] == 1
    assert wall["missing_in_ledger"] == ["stask-missing"]
    assert wall["orphan_in_ledger"] == ["stask-orphan"]
    assert wall["status_mismatched"] == []

    goal = report["goals_json"]
    assert goal["goals"] == 2
    assert goal["missing_in_ledger"] == ["goal-missing"]
    assert goal["entries_with_steps"] == 1

    legacy = report["legacy_space_tasks"]
    assert legacy["spaces"] == 2 and legacy["mapped"] == 1
    assert legacy["unmapped"] == ["legacy-2"]
    assert legacy["unmapped_tasks"] == 1
    assert legacy["observation_counter_present"] is False

    drafts = report["task_drafts"]
    assert drafts["by_status"] == {"confirmed": 1, "draft": 1}
    assert drafts["task_ref_column_present"] is False
    assert drafts["confirmed_unreconcilable"] == ["draft-1"]

    queue = report["task_queue"]
    assert queue["local_jobs"]["has_task_id_column"] is False
    assert queue["local_jobs"]["by_status"] == {
        "completed": 1, "dead": 1, "pending": 1}
    assert queue["local_jobs"]["payload_task_refs"] == 2
    assert queue["local_jobs"]["orphan_task_refs"] == ["goal-ghost"]
    assert queue["routine_runs"]["missing_in_ledger"] == ["rrun-missing"]

    assert report["consistent"] is False
    kinds = {a["kind"] for a in report["alarms"]}
    assert {"wall_missing_in_ledger", "wall_orphan_in_ledger",
            "goal_missing_in_ledger", "legacy_unmapped",
            "draft_confirmed_unreconcilable",
            "queue_orphan_task_ref",
            "routine_run_missing_in_ledger"} <= kinds
    assert report["alarm_count"] == len(report["alarms"])


def test_residual_report_missing_files_never_created(tmp_path):
    ledger_db = _ledger(tmp_path)
    missing = tmp_path / "nope.db"
    report = residual_report(
        ledger_db=ledger_db, company_space_db=str(missing),
        goals_json=str(tmp_path / "nope.json"),
        legacy_spaces_db=str(missing), drafts_db=str(missing),
        scheduler_db=str(missing), routines_db=str(missing))
    assert not missing.exists()
    assert report["space_task_wall"]["present"] is False
    assert report["goals_json"]["present"] is False
    assert report["legacy_space_tasks"]["present"] is False
    assert report["task_drafts"]["present"] is False
    assert report["task_queue"]["local_jobs"]["present"] is False
    # 台账里有 space_wall/routine 行但源库缺失：如实报孤儿，不静默
    assert report["space_task_wall"]["orphan_in_ledger"] == [
        "stask-ok", "stask-orphan"]


def test_queue_section_terminal_space_and_payload_blind_spots(tmp_path):
    # 残留⑤复核（2026-12-25）：坏 payload 不得静默、终态矛盾/跨 Space
    # 引用/未知状态必须报警、无引用覆盖率与 routine_id 引用须可见。
    ledger_db = _db(
        tmp_path / "ledger.db",
        "CREATE TABLE tasks(task_id TEXT, title TEXT, status TEXT,"
        " source TEXT, space_id TEXT, human_hold INTEGER);",
        [
            ("INSERT INTO tasks VALUES(?,?,?,?,?,?)",
             ("goal-done", "目标", "completed", "goal", "space-1", 0)),
            ("INSERT INTO tasks VALUES(?,?,?,?,?,?)",
             ("goal-failed", "目标二", "failed", "goal", "space-1", 0)),
        ])
    scheduler_db = _db(
        tmp_path / "local_scheduler.db",
        "CREATE TABLE local_jobs(id INTEGER, job_key TEXT, job_name TEXT,"
        " payload TEXT, status TEXT, space_id TEXT);",
        [
            # job 死信但台账已完成：终态矛盾
            ("INSERT INTO local_jobs VALUES(?,?,?,?,?,?)",
             (1, "k1", "goal.run", json.dumps({"goal_id": "goal-done"}),
              "dead", "space-1")),
            # job 完成但台账失败 + 跨 Space 引用
            ("INSERT INTO local_jobs VALUES(?,?,?,?,?,?)",
             (2, "k2", "goal.run", json.dumps({"goal_id": "goal-failed"}),
              "completed", "space-2")),
            # 坏 payload：不得静默当无引用
            ("INSERT INTO local_jobs VALUES(?,?,?,?,?,?)",
             (3, "k3", "sys.tick", "{bad json", "pending", None)),
            # routine 触发 job 只带 routine_id（非 run_id）：计数可见、
            # 不得误报孤儿
            ("INSERT INTO local_jobs VALUES(?,?,?,?,?,?)",
             (4, "k4", "routine.fire",
              json.dumps({"routine_id": "routine-1"}), "pending", None)),
            # 未知状态
            ("INSERT INTO local_jobs VALUES(?,?,?,?,?,?)",
             (5, "k5", "sys.tick", "{}", "weird", None)),
            # 同一引用重复行：payload_task_refs 按唯一引用计
            ("INSERT INTO local_jobs VALUES(?,?,?,?,?,?)",
             (6, "k6", "goal.run", json.dumps({"goal_id": "goal-done"}),
              "completed", "space-1")),
        ])
    report = residual_report(ledger_db=ledger_db,
                             scheduler_db=scheduler_db)
    jobs = report["task_queue"]["local_jobs"]
    assert jobs["jobs_total"] == 6
    assert jobs["jobs_with_task_ref"] == 3
    assert jobs["jobs_without_task_ref"] == 3
    assert jobs["bad_payloads"] == 1
    assert jobs["payload_task_refs"] == 2
    assert jobs["payload_ref_keys"] == {
        "task_id": 0, "goal_id": 3, "routine_id": 1, "reminder_id": 0}
    assert jobs["orphan_task_refs"] == []
    assert jobs["unknown_statuses"] == {"weird": 1}
    assert jobs["terminal_mismatched_count"] == 2
    assert jobs["space_mismatched_count"] == 1
    assert jobs["by_job_name"] == {
        "goal.run": 3, "routine.fire": 1, "sys.tick": 2}
    kinds = {a["kind"] for a in report["alarms"]}
    assert {"queue_bad_payload", "queue_unknown_status",
            "queue_terminal_mismatch", "queue_space_mismatch"} <= kinds
    assert report["task_queue"]["consistent"] is False
    assert report["ledger_present"] is True


def test_residual_report_missing_ledger_alarms_not_all_orphan(tmp_path):
    # 台账缺失时孤儿报警无意义：必须显式报 ledger_missing，
    # 不得把全部引用误报成孤儿后仍看似在对账。
    scheduler_db = _db(
        tmp_path / "local_scheduler.db",
        "CREATE TABLE local_jobs(id INTEGER, job_key TEXT, job_name TEXT,"
        " payload TEXT, status TEXT, space_id TEXT);",
        [("INSERT INTO local_jobs VALUES(?,?,?,?,?,?)",
          (1, "k1", "goal.run", json.dumps({"goal_id": "goal-x"}),
           "pending", None))])
    missing = tmp_path / "no-ledger.db"
    report = residual_report(ledger_db=str(missing),
                             scheduler_db=scheduler_db)
    assert not missing.exists()
    assert report["ledger_present"] is False
    assert report["consistent"] is False
    assert "ledger_missing" in {a["kind"] for a in report["alarms"]}
