"""残留 A 片复核（2026-12-25）：space_task_wall / goals_json 只读对账盲区。

先红后绿探针实锤的真缺陷：非 dict 墙 payload 崩报告、台账库缺失
报 consistent、goals 顶层非 dict/坏条目静默丢弃报 consistent、
损坏库崩报告、路径含 ?# 静默读错库。另补观察计数：墙重复 item_id、
space/title 漂移、删空间孤儿分类、goal id 字段不一致、human_hold
终态覆盖口径、pending_assignment 有负责人升 pending 的精确期望。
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


def _ledger(tmp_path, rows=()):
    return _db(
        tmp_path / "ledger.db",
        "CREATE TABLE tasks(task_id TEXT, title TEXT, status TEXT,"
        " source TEXT, space_id TEXT, human_hold INTEGER);",
        [("INSERT INTO tasks VALUES(?,?,?,?,?,?)", r) for r in rows])


def _company(tmp_path, records=(), spaces=("space-1",)):
    rows = [("INSERT INTO company_spaces VALUES(?)", (s,))
            for s in spaces]
    rows += [("INSERT INTO space_records VALUES(?,?,?,?,?,?)", r)
             for r in records]
    return _db(
        tmp_path / "company_space.db",
        "CREATE TABLE space_records(record_id TEXT, space_id TEXT,"
        " kind TEXT, payload TEXT, bot_id TEXT, created_at REAL);"
        "CREATE TABLE company_spaces(space_id TEXT);",
        rows)


def _wall_record(rid, space_id, item):
    payload = item if isinstance(item, str) else json.dumps(item)
    return (rid, space_id, "space_task", payload, "", 1.0)


def test_wall_non_dict_payload_bad_not_crash(tmp_path):
    ledger = _ledger(tmp_path)
    company = _company(tmp_path, [
        _wall_record("r1", "space-1", json.dumps(["not", "dict"])),
        _wall_record("r2", "space-1", json.dumps("text")),
    ])
    report = residual_report(ledger_db=ledger, company_space_db=company)
    wall = report["space_task_wall"]
    assert wall["bad_payloads"] == 2
    assert wall["consistent"] is False
    assert {a["kind"] for a in report["alarms"]} >= {"wall_bad_payload"}


def test_missing_ledger_never_consistent(tmp_path):
    goals = tmp_path / "goals.json"
    goals.write_text("{}", encoding="utf-8")
    report = residual_report(
        ledger_db=str(tmp_path / "nope.db"), goals_json=str(goals))
    assert report["ledger_present"] is False
    assert report["consistent"] is False
    assert {a["kind"] for a in report["alarms"]} >= {"ledger_missing"}


def test_corrupt_db_unreadable_not_crash(tmp_path):
    ledger = _ledger(tmp_path)
    bad = tmp_path / "bad.db"
    bad.write_bytes(b"not sqlite at all" * 10)
    report = residual_report(
        ledger_db=ledger, company_space_db=str(bad))
    assert report["space_task_wall"]["unreadable"] is True
    assert report["consistent"] is False
    assert {a["kind"] for a in report["alarms"]} >= {"section_unreadable"}


def test_ledger_path_with_uri_chars_reads_real_file(tmp_path):
    ledger = _ledger(tmp_path, [
        ("stask-1", "墙活", "pending", "space_wall", "space-1", 0)])
    weird = tmp_path / "led?ger#1.db"
    weird.write_bytes((tmp_path / "ledger.db").read_bytes())
    report = residual_report(ledger_db=str(weird))
    assert report["ledger_tasks"] == 1
    assert report["ledger_present"] is True
    assert ledger  # 原文件在位对照


def test_wall_duplicate_space_and_title_drift(tmp_path):
    ledger = _ledger(tmp_path, [
        ("stask-1", "旧标题", "pending", "space_wall", "space-1", 0),
        ("stask-orphan-gone", "删空间残留", "pending_assignment",
         "space_wall", "space-gone", 0),
        ("stask-orphan-alive", "删条目残留", "pending_assignment",
         "space_wall", "space-1", 0),
    ])
    company = _company(tmp_path, [
        _wall_record("r1", "space-1", {
            "item_id": "stask-1", "title": "新标题", "status": "todo",
            "assignee": "alice", "space_id": "space-1"}),
        _wall_record("r2", "space-1", {
            "item_id": "stask-1", "title": "重复条", "status": "done",
            "assignee": "", "space_id": "space-1"}),
    ])
    report = residual_report(ledger_db=ledger, company_space_db=company)
    wall = report["space_task_wall"]
    assert wall["wall_records"] == 2
    assert wall["wall_items"] == 1
    assert wall["duplicate_item_ids"] == ["stask-1"]
    assert wall["title_mismatched_count"] == 1
    assert wall["orphan_space_deleted"] == ["stask-orphan-gone"]
    assert wall["orphan_space_alive"] == ["stask-orphan-alive"]
    assert wall["by_status"] == {"todo": 1, "done": 1}
    kinds = {a["kind"] for a in report["alarms"]}
    assert {"wall_duplicate_item", "wall_title_mismatch"} <= kinds


def test_wall_human_hold_manual_override_not_mismatch(tmp_path):
    ledger = _ledger(tmp_path, [
        ("stask-1", "墙活", "pending", "space_wall", "space-1", 1)])
    company = _company(tmp_path, [
        _wall_record("r1", "space-1", {
            "item_id": "stask-1", "title": "墙活", "status": "done",
            "assignee": "", "space_id": "space-1"})])
    report = residual_report(ledger_db=ledger, company_space_db=company)
    wall = report["space_task_wall"]
    assert wall["manual_override"] == 1
    assert wall["status_mismatched"] == []
    assert wall["consistent"] is True


def test_goals_malformed_never_consistent(tmp_path):
    ledger = _ledger(tmp_path)
    goals = tmp_path / "goals.json"
    goals.write_text(json.dumps([{"goal_id": "x"}]), encoding="utf-8")
    report = residual_report(ledger_db=ledger, goals_json=str(goals))
    assert report["goals_json"]["unreadable"] is True
    assert report["goals_json"]["consistent"] is False

    goals.write_text(json.dumps({
        "goal-bad": "oops",
        "goal-noid": {"state": "pending", "tasks": []},
        "goal-key": {"goal_id": "goal-field", "state": "completed",
                     "natural_language": "目标", "tasks": []},
    }), encoding="utf-8")
    report = residual_report(ledger_db=ledger, goals_json=str(goals))
    section = report["goals_json"]
    assert section["bad_entries"] == ["goal-bad"]
    assert section["entries_without_goal_id"] == ["goal-noid"]
    assert section["id_mismatched_count"] == 1
    # sync_goal 以 entry.goal_id 落账：缺失按 goal-field 报，不按 key
    assert section["missing_in_ledger"] == ["goal-field"]
    assert section["consistent"] is False


def test_goals_expected_status_exact(tmp_path):
    # pending_assignment 但有负责人：sync_goal 升 pending，台账停在
    # pending_assignment 是真漂移，不许旧宽松口径放行。
    # human_hold + goal 已终态：sync_goal 终态覆盖 hold，台账未终态
    # 是真漂移；human_hold + 非终态才算 manual_override。
    ledger = _ledger(tmp_path, [
        ("goal-1", "目标一", "pending_assignment", "goal", None, 0),
        ("goal-2", "目标二", "pending", "goal", None, 1),
        ("goal-3", "目标三", "pending", "goal", None, 1),
    ])
    goals = tmp_path / "goals.json"
    goals.write_text(json.dumps({
        "goal-1": {"goal_id": "goal-1", "state": "created",
                   "natural_language": "目标一",
                   "assigned_employee_id": "bot-1", "tasks": []},
        "goal-2": {"goal_id": "goal-2", "state": "completed",
                   "natural_language": "目标二", "tasks": []},
        "goal-3": {"goal_id": "goal-3", "state": "verifying",
                   "natural_language": "目标三", "tasks": []},
    }), encoding="utf-8")
    report = residual_report(ledger_db=ledger, goals_json=str(goals))
    section = report["goals_json"]
    mismatched = {m["goal_id"] for m in section["status_mismatched"]}
    assert mismatched == {"goal-1", "goal-2"}
    assert section["manual_override"] == 1
    assert section["by_state"] == {
        "created": 1, "completed": 1, "verifying": 1}
