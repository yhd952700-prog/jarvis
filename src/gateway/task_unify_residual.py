"""任务统一残留只读对账（docs/TASK-UNIFY-PLAN-20261223.md 第三至六期）。

五项残留（空间墙双存 / goal 执行态双存 / legacy 只读 / 草稿中转 /
队列对账）在删旧前必须先有观察与对账证据。本模块只读：所有库以
SQLite ``mode=ro`` 打开，缺失文件/表报 ``present=False``，绝不建库、
绝不写库、绝不迁移。报告供观察窗与删旧门（观察零 + 对账零差）
判定；孤儿/缺失逐条进 ``alarms``，不静默。

结构性差距（草稿无 task 引用列、local_jobs 无 task_id 列、legacy
无读观察计数）如实登记在各节字段与 ``structural_gaps``，不靠猜测
标题匹配伪造对账。
"""
from __future__ import annotations

import json
import logging
import os
import sqlite3
from typing import Any, Dict, List, Optional, Sequence

from .task_ledger import TaskLedger, map_goal_state

logger = logging.getLogger(__name__)

#: 明细清单上限（计数全量，清单截断并在 *_truncated 标明）。
_LIST_CAP = 100


def _ro_connect(path: Optional[str]) -> Optional[sqlite3.Connection]:
    if not path or not os.path.isfile(path):
        return None
    conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def _tables(conn: sqlite3.Connection) -> set:
    return {r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'")}


def _columns(conn: sqlite3.Connection, table: str) -> set:
    return {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}


def _cap(ids: Sequence[str]) -> List[str]:
    return sorted(ids)[:_LIST_CAP]


def _ledger_rows(ledger_db: str) -> Dict[str, Dict[str, Any]]:
    conn = _ro_connect(ledger_db)
    if conn is None:
        return {}
    try:
        if "tasks" not in _tables(conn):
            return {}
        return {str(r["task_id"]): dict(r) for r in conn.execute(
            "SELECT task_id, title, status, source, space_id, human_hold"
            " FROM tasks")}
    finally:
        conn.close()


def _wall_section(company_db: Optional[str],
                  ledger: Dict[str, Dict[str, Any]],
                  alarms: List[Dict[str, Any]]) -> Dict[str, Any]:
    wall: Dict[str, Dict[str, Any]] = {}
    bad = 0
    present = False
    conn = _ro_connect(company_db)
    if conn is not None:
        try:
            if "space_records" in _tables(conn):
                present = True
                for row in conn.execute(
                        "SELECT space_id, payload FROM space_records"
                        " WHERE kind='space_task'"):
                    try:
                        item = json.loads(row["payload"])
                    except (ValueError, TypeError):
                        bad += 1
                        continue
                    item_id = str(item.get("item_id") or "").strip()
                    if not item_id:
                        bad += 1
                        continue
                    item.setdefault("space_id", row["space_id"])
                    wall[item_id] = item
        finally:
            conn.close()
    ledger_wall = {tid: r for tid, r in ledger.items()
                   if r.get("source") == "space_wall"}
    missing = sorted(set(wall) - set(ledger_wall))
    orphan = sorted(set(ledger_wall) - set(wall))
    mismatched = []
    for item_id in sorted(set(wall) & set(ledger_wall)):
        item = wall[item_id]
        expected = TaskLedger.map_view_status(
            item.get("status"),
            has_assignee=bool(str(item.get("assignee") or "").strip()))
        actual = str(ledger_wall[item_id].get("status") or "")
        if expected != actual:
            mismatched.append({"task_id": item_id,
                               "wall_status": str(item.get("status") or ""),
                               "expected": expected, "ledger": actual})
    for tid in missing:
        alarms.append({"kind": "wall_missing_in_ledger", "task_id": tid})
    for tid in orphan:
        alarms.append({"kind": "wall_orphan_in_ledger", "task_id": tid})
    for entry in mismatched:
        alarms.append({"kind": "wall_status_mismatch", **entry})
    return {
        "present": present,
        "wall_items": len(wall),
        "bad_payloads": bad,
        "ledger_items": len(ledger_wall),
        "missing_in_ledger": _cap(missing),
        "missing_in_ledger_count": len(missing),
        "orphan_in_ledger": _cap(orphan),
        "orphan_in_ledger_count": len(orphan),
        "status_mismatched": mismatched[:_LIST_CAP],
        "status_mismatched_count": len(mismatched),
        "consistent": not (missing or orphan or mismatched or bad),
    }


def _goals_section(goals_json: Optional[str],
                   ledger: Dict[str, Dict[str, Any]],
                   alarms: List[Dict[str, Any]]) -> Dict[str, Any]:
    entries: Dict[str, Dict[str, Any]] = {}
    present = bool(goals_json and os.path.isfile(goals_json))
    unreadable = False
    if present:
        try:
            with open(goals_json, encoding="utf-8") as fh:
                data = json.load(fh)
            if isinstance(data, dict):
                entries = {str(k): v for k, v in data.items()
                           if isinstance(v, dict)}
        except (OSError, ValueError):
            unreadable = True
    missing, mismatched = [], []
    manual_override = 0
    for goal_id, entry in entries.items():
        row = ledger.get(goal_id)
        if row is None:
            missing.append(goal_id)
            continue
        if row.get("human_hold"):
            manual_override += 1
            continue
        expected = map_goal_state(entry.get("state")).value
        # sync_goal：有负责人时 pending_assignment 升 pending。
        if expected == "pending_assignment" and \
                str(row.get("status") or "") == "pending":
            continue
        if str(row.get("status") or "") != expected:
            mismatched.append({"goal_id": goal_id,
                               "source_state": str(entry.get("state") or ""),
                               "expected": expected,
                               "ledger": str(row.get("status") or "")})
    ledger_only = sorted(
        tid for tid, r in ledger.items()
        if r.get("source") == "goal" and tid not in entries)
    for tid in sorted(missing):
        alarms.append({"kind": "goal_missing_in_ledger", "task_id": tid})
    for entry in mismatched:
        alarms.append({"kind": "goal_status_mismatch", **entry})
    return {
        "present": present,
        "unreadable": unreadable,
        "goals": len(entries),
        "entries_with_steps": sum(
            1 for e in entries.values() if e.get("tasks")),
        "entries_with_artifacts": sum(
            1 for e in entries.values() if e.get("artifacts")),
        "missing_in_ledger": _cap(missing),
        "missing_in_ledger_count": len(missing),
        "status_mismatched": mismatched[:_LIST_CAP],
        "status_mismatched_count": len(mismatched),
        "manual_override": manual_override,
        # 归档 JSONL 未读：台账独有 goal 可能只是已归档，单列不报警。
        "ledger_only_goal_source": _cap(ledger_only),
        "ledger_only_goal_source_count": len(ledger_only),
        "consistent": present and not unreadable
        and not missing and not mismatched,
    }


def _legacy_section(legacy_db: Optional[str],
                    company_db: Optional[str],
                    alarms: List[Dict[str, Any]]) -> Dict[str, Any]:
    spaces: List[str] = []
    task_counts: Dict[str, int] = {}
    present = False
    conn = _ro_connect(legacy_db)
    if conn is not None:
        try:
            tables = _tables(conn)
            if "spaces" in tables:
                present = True
                spaces = [str(r[0]) for r in conn.execute(
                    "SELECT space_id FROM spaces")]
                if "space_tasks" in tables:
                    task_counts = {
                        str(r[0]): int(r[1]) for r in conn.execute(
                            "SELECT space_id, COUNT(*) FROM space_tasks"
                            " GROUP BY space_id")}
        finally:
            conn.close()
    mapped_ids = set()
    conn = _ro_connect(company_db)
    if conn is not None:
        try:
            if "legacy_space_map" in _tables(conn):
                mapped_ids = {str(r[0]) for r in conn.execute(
                    "SELECT legacy_space_id FROM legacy_space_map")}
        finally:
            conn.close()
    unmapped = sorted(s for s in spaces if s not in mapped_ids)
    for sid in unmapped:
        alarms.append({"kind": "legacy_unmapped", "space_id": sid,
                       "tasks": task_counts.get(sid, 0)})
    return {
        "present": present,
        "spaces": len(spaces),
        "tasks": sum(task_counts.values()),
        "mapped": len([s for s in spaces if s in mapped_ids]),
        "unmapped": _cap(unmapped),
        "unmapped_count": len(unmapped),
        "unmapped_tasks": sum(task_counts.get(s, 0) for s in unmapped),
        # 删只读面前须观察窗零调用；当前无读计数器，如实登记。
        "observation_counter_present": False,
        "consistent": not unmapped,
    }


def _drafts_section(drafts_db: Optional[str],
                    ledger: Dict[str, Dict[str, Any]],
                    alarms: List[Dict[str, Any]]) -> Dict[str, Any]:
    by_status: Dict[str, int] = {}
    by_source: Dict[str, int] = {}
    confirmed: List[str] = []
    ref_column = False
    present = False
    conn = _ro_connect(drafts_db)
    if conn is not None:
        try:
            if "task_drafts" in _tables(conn):
                present = True
                cols = _columns(conn, "task_drafts")
                ref_column = "task_id" in cols
                select_ref = ", task_id" if ref_column else ""
                for row in conn.execute(
                        "SELECT draft_id, source, status" + select_ref
                        + " FROM task_drafts"):
                    status = str(row["status"] or "")
                    by_status[status] = by_status.get(status, 0) + 1
                    source = str(row["source"] or "")
                    by_source[source] = by_source.get(source, 0) + 1
                    if status == "confirmed":
                        ref = str(row["task_id"] or "") if ref_column else ""
                        if not ref or ref not in ledger:
                            confirmed.append(str(row["draft_id"]))
        finally:
            conn.close()
    for did in sorted(confirmed):
        alarms.append({"kind": "draft_confirmed_unreconcilable",
                       "draft_id": did})
    return {
        "present": present,
        "by_status": by_status,
        "by_source": by_source,
        "task_ref_column_present": ref_column,
        "confirmed_unreconcilable": _cap(confirmed),
        "confirmed_unreconcilable_count": len(confirmed),
        "consistent": not confirmed,
    }


def _queue_section(scheduler_db: Optional[str],
                   routines_db: Optional[str],
                   ledger: Dict[str, Dict[str, Any]],
                   alarms: List[Dict[str, Any]]) -> Dict[str, Any]:
    by_status: Dict[str, int] = {}
    refs: List[str] = []
    has_task_id_column = False
    present = False
    conn = _ro_connect(scheduler_db)
    if conn is not None:
        try:
            if "local_jobs" in _tables(conn):
                present = True
                has_task_id_column = "task_id" in _columns(conn, "local_jobs")
                select_ref = ", task_id" if has_task_id_column else ""
                for row in conn.execute(
                        "SELECT status, payload" + select_ref
                        + " FROM local_jobs"):
                    status = str(row["status"] or "")
                    by_status[status] = by_status.get(status, 0) + 1
                    if has_task_id_column and row["task_id"]:
                        refs.append(str(row["task_id"]))
                    try:
                        payload = json.loads(row["payload"] or "{}")
                    except (ValueError, TypeError):
                        payload = {}
                    if isinstance(payload, dict):
                        for key in ("task_id", "goal_id"):
                            if payload.get(key):
                                refs.append(str(payload[key]))
        finally:
            conn.close()
    orphan_refs = sorted({r for r in refs if r not in ledger})
    for ref in orphan_refs:
        alarms.append({"kind": "queue_orphan_task_ref", "task_id": ref})

    runs_missing: List[str] = []
    runs_mismatched: List[Dict[str, Any]] = []
    runs_total = 0
    runs_present = False
    conn = _ro_connect(routines_db)
    if conn is not None:
        try:
            if "routine_runs" in _tables(conn):
                runs_present = True
                for row in conn.execute(
                        "SELECT run_id, status FROM routine_runs"):
                    runs_total += 1
                    run_id = str(row["run_id"])
                    ledger_row = ledger.get(run_id)
                    if ledger_row is None or \
                            ledger_row.get("source") != "routine":
                        runs_missing.append(run_id)
                        continue
                    expected = TaskLedger.map_view_status(
                        row["status"], has_assignee=False)
                    if str(ledger_row.get("status") or "") != expected:
                        runs_mismatched.append({
                            "run_id": run_id,
                            "run_status": str(row["status"] or ""),
                            "expected": expected,
                            "ledger": str(ledger_row.get("status") or "")})
        finally:
            conn.close()
    ledger_routine = {tid for tid, r in ledger.items()
                      if r.get("source") == "routine"}
    source_ids = set()
    if runs_present:
        conn = _ro_connect(routines_db)
        try:
            source_ids = {str(r[0]) for r in conn.execute(
                "SELECT run_id FROM routine_runs")}
        finally:
            conn.close()
    runs_orphan = sorted(ledger_routine - source_ids)
    for rid in sorted(runs_missing):
        alarms.append({"kind": "routine_run_missing_in_ledger",
                       "task_id": rid})
    for rid in runs_orphan:
        alarms.append({"kind": "routine_orphan_in_ledger", "task_id": rid})
    for entry in runs_mismatched:
        alarms.append({"kind": "routine_status_mismatch", **entry})
    return {
        "local_jobs": {
            "present": present,
            "has_task_id_column": has_task_id_column,
            "by_status": by_status,
            "terminal": sum(by_status.get(s, 0) for s in
                            ("completed", "dead", "cancelled")),
            "payload_task_refs": len(refs),
            "orphan_task_refs": _cap(orphan_refs),
            "orphan_task_refs_count": len(orphan_refs),
        },
        "routine_runs": {
            "present": runs_present,
            "runs": runs_total,
            "missing_in_ledger": _cap(runs_missing),
            "missing_in_ledger_count": len(runs_missing),
            "orphan_in_ledger": _cap(runs_orphan),
            "orphan_in_ledger_count": len(runs_orphan),
            "status_mismatched": runs_mismatched[:_LIST_CAP],
            "status_mismatched_count": len(runs_mismatched),
        },
        "consistent": not (orphan_refs or runs_missing or runs_orphan
                           or runs_mismatched),
    }


def residual_report(*, ledger_db: str,
                    company_space_db: Optional[str] = None,
                    goals_json: Optional[str] = None,
                    legacy_spaces_db: Optional[str] = None,
                    drafts_db: Optional[str] = None,
                    scheduler_db: Optional[str] = None,
                    routines_db: Optional[str] = None,
                    log_alarms: bool = False) -> Dict[str, Any]:
    """五项残留只读对账报告。任一源路径为 None/缺失只报 present=False，
    不建库、不写库。``consistent`` 仅当五节全一致且零报警。"""
    ledger = _ledger_rows(ledger_db)
    alarms: List[Dict[str, Any]] = []
    report: Dict[str, Any] = {
        "ledger_tasks": len(ledger),
        "space_task_wall": _wall_section(company_space_db, ledger, alarms),
        "goals_json": _goals_section(goals_json, ledger, alarms),
        "legacy_space_tasks": _legacy_section(
            legacy_spaces_db, company_space_db, alarms),
        "task_drafts": _drafts_section(drafts_db, ledger, alarms),
        "task_queue": _queue_section(
            scheduler_db, routines_db, ledger, alarms),
    }
    gaps = []
    if not report["task_drafts"]["task_ref_column_present"]:
        gaps.append("task_drafts 无 task_id 引用列：confirmed 草稿"
                    "无法与台账任务对账（确认仍经小队中转）")
    if not report["task_queue"]["local_jobs"]["has_task_id_column"]:
        gaps.append("local_jobs 无 task_id 列：调度记录只能靠 payload"
                    " 引用对账，系统 job 无任务归属")
    if not report["legacy_space_tasks"]["observation_counter_present"]:
        gaps.append("legacy 只读面无调用观察计数：删面前观察窗零调用"
                    "尚无证据来源")
    report["structural_gaps"] = gaps
    report["alarms"] = alarms[:_LIST_CAP]
    report["alarm_count"] = len(alarms)
    report["consistent"] = (
        not alarms
        and report["space_task_wall"]["consistent"]
        and report["goals_json"]["consistent"]
        and report["legacy_space_tasks"]["consistent"]
        and report["task_drafts"]["consistent"]
        and report["task_queue"]["consistent"])
    if log_alarms and alarms:
        logger.warning(
            "task unify residual alarms=%d kinds=%s",
            len(alarms), sorted({a["kind"] for a in alarms}))
    return report


__all__ = ["residual_report"]
