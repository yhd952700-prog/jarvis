"""任务统一残留只读对账（docs/TASK-UNIFY-PLAN-20261223.md 第三至六期）。

五项残留（空间墙双存 / goal 执行态双存 / legacy 只读 / 草稿中转 /
队列对账）在删旧前必须先有观察与对账证据。本模块只读：所有库以
SQLite ``mode=ro`` 打开，缺失文件/表报 ``present=False``，绝不建库、
绝不写库、绝不迁移。报告供观察窗与删旧门（观察零 + 对账零差）
判定；孤儿/缺失逐条进 ``alarms``，不静默。

结构性差距（草稿无 task 引用列、local_jobs 无 task_id 列）如实
登记在各节字段与 ``structural_gaps``，不靠猜测标题匹配伪造对账。
legacy 读观察计数已接线（api_usage.legacy_space_read_counts），
本报告经 ``observation_db`` 只读其证据，未给路径如实报无证据。
"""
from __future__ import annotations

from src.common.atomic_write import load_json_file

import json
import logging
import os
import sqlite3
from typing import Any, Dict, List, Optional, Sequence, Tuple
from urllib.parse import quote

from .task_ledger import TaskLedger, _resolve_task_assignee, map_goal_state

logger = logging.getLogger(__name__)

#: 明细清单上限（计数全量，清单截断并在 *_truncated 标明）。
_LIST_CAP = 100


def _ro_connect(path: Optional[str]) -> Optional[sqlite3.Connection]:
    if not path or not os.path.isfile(path):
        return None
    # 路径含 ?/#/% 时不转义会静默打开错文件（实测 ledger_tasks=0
    # 而非报错），URI 路径段必须 quote。
    conn = sqlite3.connect(f"file:{quote(path)}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def _tables(conn: sqlite3.Connection) -> set:
    return {r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'")}


def _columns(conn: sqlite3.Connection, table: str) -> set:
    return {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}


def _cap(ids: Sequence[str]) -> List[str]:
    return sorted(ids)[:_LIST_CAP]


def _ledger_rows(
        ledger_db: str) -> Tuple[Dict[str, Dict[str, Any]], bool, bool]:
    """(rows, present, unreadable)。台账是全报告的对账基准：库缺失/
    损坏/无 tasks 表时绝不能让空对账冒充 consistent（删旧门证据
    必须 fail-closed），由调用方报警并压 consistent=False。"""
    conn = _ro_connect(ledger_db)
    if conn is None:
        return {}, False, False
    try:
        if "tasks" not in _tables(conn):
            return {}, True, True
        return ({str(r["task_id"]): dict(r) for r in conn.execute(
            "SELECT task_id, title, status, source, space_id, human_hold"
            " FROM tasks")}, True, False)
    except sqlite3.Error:
        return {}, True, True
    finally:
        conn.close()


def _wall_section(company_db: Optional[str],
                  ledger: Dict[str, Dict[str, Any]],
                  alarms: List[Dict[str, Any]]) -> Dict[str, Any]:
    wall: Dict[str, Dict[str, Any]] = {}
    bad = 0
    records = 0
    duplicates: List[str] = []
    by_status: Dict[str, int] = {}
    live_spaces: Optional[set] = None
    present = False
    conn = _ro_connect(company_db)
    if conn is not None:
        try:
            tables = _tables(conn)
            if "company_spaces" in tables:
                live_spaces = {str(r[0]) for r in conn.execute(
                    "SELECT space_id FROM company_spaces")}
            if "space_records" in tables:
                present = True
                for row in conn.execute(
                        "SELECT space_id, payload FROM space_records"
                        " WHERE kind='space_task'"):
                    records += 1
                    try:
                        item = json.loads(row["payload"])
                    except (ValueError, TypeError):
                        item = None
                    # 非 dict JSON（list/str/数字）与坏 JSON 同口径：
                    # 计 bad + 报警，绝不崩整份报告。
                    if not isinstance(item, dict):
                        bad += 1
                        alarms.append({
                            "kind": "wall_bad_payload",
                            "space_id": str(row["space_id"] or "")})
                        continue
                    item_id = str(item.get("item_id") or "").strip()
                    if not item_id:
                        bad += 1
                        alarms.append({
                            "kind": "wall_bad_payload",
                            "space_id": str(row["space_id"] or "")})
                        continue
                    status = str(item.get("status") or "")
                    by_status[status] = by_status.get(status, 0) + 1
                    if item_id in wall:
                        # 同 item_id 两条墙记录：台账只能投影一条，
                        # 旧实现 dict 覆盖静默吞掉一条。
                        duplicates.append(item_id)
                        alarms.append({"kind": "wall_duplicate_item",
                                       "task_id": item_id})
                        continue
                    item["_record_space_id"] = str(row["space_id"] or "")
                    wall[item_id] = item
        finally:
            conn.close()
    ledger_wall = {tid: r for tid, r in ledger.items()
                   if r.get("source") == "space_wall"}
    missing = sorted(set(wall) - set(ledger_wall))
    orphan = sorted(set(ledger_wall) - set(wall))
    # 孤儿分类（第三期处置证据）：空间已删（删空间不删台账行的
    # 存量）与空间仍在但墙条目已删（同步删除失败）处置不同；
    # 无 company_spaces 表时如实记 unknown，不猜。
    orphan_deleted, orphan_alive, orphan_unknown = [], [], []
    for tid in orphan:
        space_id = str(ledger_wall[tid].get("space_id") or "")
        if live_spaces is None:
            orphan_unknown.append(tid)
        elif space_id in live_spaces:
            orphan_alive.append(tid)
        else:
            orphan_deleted.append(tid)
    mismatched, title_mismatched, space_mismatched = [], [], []
    manual_override = 0
    for item_id in sorted(set(wall) & set(ledger_wall)):
        item = wall[item_id]
        row = ledger_wall[item_id]
        record_space = str(item.get("_record_space_id") or "")
        payload_space = str(item.get("space_id") or "")
        ledger_space = str(row.get("space_id") or "")
        if (payload_space and payload_space != record_space) or \
                (ledger_space and record_space
                 and ledger_space != record_space):
            space_mismatched.append({
                "task_id": item_id, "record_space_id": record_space,
                "payload_space_id": payload_space,
                "ledger_space_id": ledger_space})
        if str(item.get("title") or "") != str(row.get("title") or ""):
            title_mismatched.append({"task_id": item_id})
        if row.get("human_hold"):
            # 人工接管后状态有意偏离墙面（与 goals 节同口径），
            # 单独计数不算漂移；标题/Space 漂移仍照报。
            manual_override += 1
            continue
        expected = TaskLedger.map_view_status(
            item.get("status"),
            has_assignee=bool(str(item.get("assignee") or "").strip()))
        actual = str(row.get("status") or "")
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
    for entry in title_mismatched:
        alarms.append({"kind": "wall_title_mismatch", **entry})
    for entry in space_mismatched:
        alarms.append({"kind": "wall_space_mismatch", **entry})
    return {
        "present": present,
        "unreadable": False,
        "wall_records": records,
        "wall_items": len(wall),
        "by_status": by_status,
        "spaces_with_wall_tasks": len({
            str(i.get("_record_space_id") or "") for i in wall.values()}),
        "bad_payloads": bad,
        "duplicate_item_ids": _cap(sorted(set(duplicates))),
        "duplicate_item_count": len(duplicates),
        "ledger_items": len(ledger_wall),
        "missing_in_ledger": _cap(missing),
        "missing_in_ledger_count": len(missing),
        "orphan_in_ledger": _cap(orphan),
        "orphan_in_ledger_count": len(orphan),
        "orphan_space_deleted": _cap(orphan_deleted),
        "orphan_space_deleted_count": len(orphan_deleted),
        "orphan_space_alive": _cap(orphan_alive),
        "orphan_space_alive_count": len(orphan_alive),
        "orphan_space_unknown_count": len(orphan_unknown),
        "status_mismatched": mismatched[:_LIST_CAP],
        "status_mismatched_count": len(mismatched),
        "title_mismatched": title_mismatched[:_LIST_CAP],
        "title_mismatched_count": len(title_mismatched),
        "space_mismatched": space_mismatched[:_LIST_CAP],
        "space_mismatched_count": len(space_mismatched),
        "manual_override": manual_override,
        "consistent": not (missing or orphan or mismatched or bad
                           or duplicates or title_mismatched
                           or space_mismatched),
    }


def _goals_section(goals_json: Optional[str],
                   ledger: Dict[str, Dict[str, Any]],
                   alarms: List[Dict[str, Any]]) -> Dict[str, Any]:
    entries: Dict[str, Dict[str, Any]] = {}
    bad_entries: List[str] = []
    present = bool(goals_json and os.path.isfile(goals_json))
    unreadable = False
    if present:
        try:
            data = load_json_file(goals_json)
            if isinstance(data, dict):
                for key, value in data.items():
                    if isinstance(value, dict):
                        entries[str(key)] = value
                    else:
                        # 非 dict 条目旧实现静默丢弃、consistent
                        # 照绿；如实登记坏条目。
                        bad_entries.append(str(key))
            else:
                # 顶层非 dict（list/str）= 文件形态已坏，绝不
                # 当空目标集报一致。
                unreadable = True
        except (OSError, ValueError):
            unreadable = True
    missing, mismatched = [], []
    without_id, id_mismatched, title_mismatched = [], [], []
    by_state: Dict[str, int] = {}
    manual_override = 0
    seen_ids = set()
    for key, entry in entries.items():
        state = str(entry.get("state") or "")
        by_state[state] = by_state.get(state, 0) + 1
        # sync_goal 以 entry.goal_id 落账、无 goal_id 直接跳过
        # （永不投影）；对账必须按同一口径，旧实现按 JSON key
        # 查台账会误报/漏报。
        goal_id = str(entry.get("goal_id") or "").strip()
        if not goal_id:
            without_id.append(key)
            continue
        if goal_id != key:
            id_mismatched.append({"key": key, "goal_id": goal_id})
        seen_ids.add(goal_id)
        row = ledger.get(goal_id)
        if row is None:
            missing.append(goal_id)
            continue
        expected_title = str(entry.get("natural_language") or "") or goal_id
        if expected_title != str(row.get("title") or ""):
            title_mismatched.append({"goal_id": goal_id})
        expected = map_goal_state(entry.get("state")).value
        steps = [t for t in (entry.get("tasks") or [])
                 if isinstance(t, dict)]
        # 与 sync_goal 同一负责人判定（单一权威，不复刻字段表）：
        # pending_assignment 有负责人升 pending，台账停在
        # pending_assignment 是真漂移。
        if expected == "pending_assignment" and \
                _resolve_task_assignee(entry, steps)[0] != "none":
            expected = "pending"
        if row.get("human_hold") and expected not in (
                "running", "completed", "cancelled"):
            # sync_goal：hold 只挡非运行/非终态投影；goal 已
            # running/completed/cancelled 时投影覆盖 hold，
            # 台账未跟上是真漂移，不算 manual_override。
            manual_override += 1
            continue
        if str(row.get("status") or "") != expected:
            mismatched.append({"goal_id": goal_id,
                               "source_state": state,
                               "expected": expected,
                               "ledger": str(row.get("status") or "")})
    ledger_only = sorted(
        tid for tid, r in ledger.items()
        if r.get("source") == "goal" and tid not in seen_ids)
    for tid in sorted(missing):
        alarms.append({"kind": "goal_missing_in_ledger", "task_id": tid})
    for entry in mismatched:
        alarms.append({"kind": "goal_status_mismatch", **entry})
    for key in sorted(bad_entries):
        alarms.append({"kind": "goal_bad_entry", "task_id": key})
    for key in sorted(without_id):
        alarms.append({"kind": "goal_entry_without_id", "task_id": key})
    for entry in id_mismatched:
        alarms.append({"kind": "goal_id_mismatch", **entry})
    for entry in title_mismatched:
        alarms.append({"kind": "goal_title_mismatch", **entry})
    if unreadable:
        alarms.append({"kind": "goal_file_unreadable"})
    return {
        "present": present,
        "unreadable": unreadable,
        "goals": len(entries),
        "by_state": by_state,
        "archived_entries": sum(
            1 for e in entries.values() if e.get("archived")),
        "entries_with_steps": sum(
            1 for e in entries.values() if e.get("tasks")),
        "entries_with_artifacts": sum(
            1 for e in entries.values() if e.get("artifacts")),
        "bad_entries": _cap(bad_entries),
        "bad_entries_count": len(bad_entries),
        "entries_without_goal_id": _cap(without_id),
        "entries_without_goal_id_count": len(without_id),
        "id_mismatched": id_mismatched[:_LIST_CAP],
        "id_mismatched_count": len(id_mismatched),
        "missing_in_ledger": _cap(missing),
        "missing_in_ledger_count": len(missing),
        "status_mismatched": mismatched[:_LIST_CAP],
        "status_mismatched_count": len(mismatched),
        "title_mismatched": title_mismatched[:_LIST_CAP],
        "title_mismatched_count": len(title_mismatched),
        "manual_override": manual_override,
        # 归档 JSONL 未读：台账独有 goal 可能只是已归档，单列不报警。
        "ledger_only_goal_source": _cap(ledger_only),
        "ledger_only_goal_source_count": len(ledger_only),
        "consistent": present and not unreadable and not bad_entries
        and not without_id and not id_mismatched and not missing
        and not mismatched and not title_mismatched,
    }


def _legacy_read_observation(
        observation_db: Optional[str]) -> Dict[str, Any]:
    """读 api_usage 观察库的 legacy 读计数（mode=ro，不建库）。

    计数器已接线（ConvergedSpaces 服务 legacy 视图时经
    record_legacy_space_read 落库），但证据以观察库实盘为准：
    未给路径/库缺失/表缺失一律 present=False，不伪造零调用；
    读数损坏报 error 且 present=False（fail-closed）。"""
    out: Dict[str, Any] = {"present": False, "started_at": None,
                           "total": None, "by_kind": {},
                           "last_seen": None, "error": None}
    conn = _ro_connect(observation_db)
    if conn is None:
        return out
    try:
        if "legacy_space_read_counts" not in _tables(conn):
            return out
        by_kind = {}
        last_seen = None
        for kind, count, first, last in conn.execute(
                "SELECT kind, count, first_seen, last_seen"
                " FROM legacy_space_read_counts"):
            if int(count) < 0 or float(first) > float(last):
                raise ValueError("legacy_space_read count row invalid")
            by_kind[str(kind)] = int(count)
            last_seen = max(last_seen or 0.0, float(last))
        started = None
        if "api_usage_meta" in _tables(conn):
            row = conn.execute(
                "SELECT value FROM api_usage_meta WHERE key ="
                " 'legacy_space_read_observation_started_at'").fetchone()
            started = float(row[0]) if row else None
            if started is not None and not started > 0:
                raise ValueError("legacy observation start invalid")
        out.update({"present": True, "started_at": started,
                    "total": sum(by_kind.values()), "by_kind": by_kind,
                    "last_seen": last_seen})
        return out
    except Exception as exc:  # noqa: BLE001 - 不可读不读成零
        out["error"] = f"{type(exc).__name__}: {exc}"
        return out
    finally:
        conn.close()


def _legacy_section(legacy_db: Optional[str],
                    company_db: Optional[str],
                    alarms: List[Dict[str, Any]],
                    observation_db: Optional[str] = None) -> Dict[str, Any]:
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
    read_observation = _legacy_read_observation(observation_db)
    return {
        "present": present,
        "spaces": len(spaces),
        "tasks": sum(task_counts.values()),
        "mapped": len([s for s in spaces if s in mapped_ids]),
        "unmapped": _cap(unmapped),
        "unmapped_count": len(unmapped),
        "unmapped_tasks": sum(task_counts.get(s, 0) for s in unmapped),
        # 删只读面前须观察窗零调用；计数器已接线，证据以观察库
        # 实盘为准（未给 observation_db 时如实报无证据）。
        "observation_counter_present": read_observation["present"],
        "read_observation": read_observation,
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


#: local_jobs 已知状态（src/tasks/local_scheduler.py 常量）：未知状态
#: 说明 schema/写入方已漂移，对账必须报警不静默归类。
_JOB_STATUSES = ("pending", "running", "retry_wait",
                 "completed", "dead", "cancelled")
_JOB_TERMINAL = ("completed", "dead", "cancelled")
#: payload 引用键：task_id/goal_id 是台账 task_id；routine_id 是例程
#: 定义 id（台账挂的是 run_id）、reminder_id 是提醒 id——后两者只
#: 计数可见，绝不拿去对台账报孤儿（生产入队 payload 实盘只有
#: routine_id/reminder_id/系统键，无 task_id/goal_id 写入方）。
_PAYLOAD_REF_KEYS = ("task_id", "goal_id", "routine_id", "reminder_id")


def _queue_section(scheduler_db: Optional[str],
                   routines_db: Optional[str],
                   ledger: Dict[str, Dict[str, Any]],
                   alarms: List[Dict[str, Any]]) -> Dict[str, Any]:
    by_status: Dict[str, int] = {}
    by_job_name: Dict[str, int] = {}
    unknown_statuses: Dict[str, int] = {}
    payload_ref_keys = {k: 0 for k in _PAYLOAD_REF_KEYS}
    refs = set()
    jobs_total = 0
    jobs_with_task_ref = 0
    bad_payloads = 0
    terminal_mismatched: List[Dict[str, Any]] = []
    space_mismatched: List[Dict[str, Any]] = []
    has_task_id_column = False
    present = False
    conn = _ro_connect(scheduler_db)
    if conn is not None:
        try:
            if "local_jobs" in _tables(conn):
                present = True
                cols = _columns(conn, "local_jobs")
                has_task_id_column = "task_id" in cols
                select = ["status", "payload"]
                for opt in ("id", "job_name", "space_id", "task_id"):
                    if opt in cols:
                        select.append(opt)
                for row in conn.execute(
                        "SELECT " + ", ".join(select) + " FROM local_jobs"):
                    jobs_total += 1
                    status = str(row["status"] or "")
                    by_status[status] = by_status.get(status, 0) + 1
                    if status not in _JOB_STATUSES:
                        unknown_statuses[status] = \
                            unknown_statuses.get(status, 0) + 1
                    if "job_name" in cols:
                        name = str(row["job_name"] or "")
                        by_job_name[name] = by_job_name.get(name, 0) + 1
                    job_refs = set()
                    if has_task_id_column and row["task_id"]:
                        job_refs.add(str(row["task_id"]))
                    try:
                        payload = json.loads(row["payload"] or "{}")
                    except (ValueError, TypeError):
                        payload = None
                    if not isinstance(payload, dict):
                        # 坏 payload 不得静默当无引用（墙节同口径）。
                        bad_payloads += 1
                        alarms.append({
                            "kind": "queue_bad_payload",
                            "job_id": row["id"] if "id" in cols else None})
                        payload = {}
                    for key in _PAYLOAD_REF_KEYS:
                        if payload.get(key):
                            payload_ref_keys[key] += 1
                            if key in ("task_id", "goal_id"):
                                job_refs.add(str(payload[key]))
                    if job_refs:
                        jobs_with_task_ref += 1
                    refs |= job_refs
                    job_space = str(row["space_id"] or "") \
                        if "space_id" in cols else ""
                    for ref in sorted(job_refs):
                        ledger_row = ledger.get(ref)
                        if ledger_row is None:
                            continue
                        ledger_status = str(
                            ledger_row.get("status") or "")
                        # 终态矛盾才报警：job 完成而台账失败/取消，
                        # 或 job 死信/取消而台账完成。活动 job 对
                        # 终态台账可能是重跑，不猜。
                        if (status == "completed" and ledger_status
                                in ("failed", "cancelled")) or (
                                status in ("dead", "cancelled")
                                and ledger_status == "completed"):
                            entry = {"task_id": ref,
                                     "job_status": status,
                                     "ledger": ledger_status}
                            terminal_mismatched.append(entry)
                            alarms.append({
                                "kind": "queue_terminal_mismatch",
                                **entry})
                        ledger_space = str(
                            ledger_row.get("space_id") or "")
                        if job_space and ledger_space \
                                and job_space != ledger_space:
                            entry = {"task_id": ref,
                                     "job_space_id": job_space,
                                     "ledger_space_id": ledger_space}
                            space_mismatched.append(entry)
                            alarms.append({
                                "kind": "queue_space_mismatch", **entry})
        finally:
            conn.close()
    for status in sorted(unknown_statuses):
        alarms.append({"kind": "queue_unknown_status", "status": status,
                       "count": unknown_statuses[status]})
    orphan_refs = sorted(r for r in refs if r not in ledger)
    for ref in orphan_refs:
        alarms.append({"kind": "queue_orphan_task_ref", "task_id": ref})

    runs_missing: List[str] = []
    runs_mismatched: List[Dict[str, Any]] = []
    runs_total = 0
    runs_present = False
    source_ids = set()
    conn = _ro_connect(routines_db)
    if conn is not None:
        try:
            if "routine_runs" in _tables(conn):
                runs_present = True
                for row in conn.execute(
                        "SELECT run_id, status FROM routine_runs"):
                    runs_total += 1
                    run_id = str(row["run_id"])
                    source_ids.add(run_id)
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
            "jobs_total": jobs_total,
            "jobs_with_task_ref": jobs_with_task_ref,
            "jobs_without_task_ref": jobs_total - jobs_with_task_ref,
            "bad_payloads": bad_payloads,
            "by_status": by_status,
            "by_job_name": by_job_name,
            "unknown_statuses": unknown_statuses,
            "terminal": sum(by_status.get(s, 0) for s in _JOB_TERMINAL),
            "payload_ref_keys": payload_ref_keys,
            # 唯一引用数（列引用与 payload 同 id 不重复计）。
            "payload_task_refs": len(refs),
            "orphan_task_refs": _cap(orphan_refs),
            "orphan_task_refs_count": len(orphan_refs),
            "terminal_mismatched": terminal_mismatched[:_LIST_CAP],
            "terminal_mismatched_count": len(terminal_mismatched),
            "space_mismatched": space_mismatched[:_LIST_CAP],
            "space_mismatched_count": len(space_mismatched),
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
                           or runs_mismatched or bad_payloads
                           or unknown_statuses or terminal_mismatched
                           or space_mismatched),
    }


def residual_report(*, ledger_db: str,
                    company_space_db: Optional[str] = None,
                    goals_json: Optional[str] = None,
                    legacy_spaces_db: Optional[str] = None,
                    drafts_db: Optional[str] = None,
                    scheduler_db: Optional[str] = None,
                    routines_db: Optional[str] = None,
                    observation_db: Optional[str] = None,
                    log_alarms: bool = False) -> Dict[str, Any]:
    """五项残留只读对账报告。任一源路径为 None/缺失只报 present=False，
    不建库、不写库。``consistent`` 仅当五节全一致且零报警。"""
    ledger, ledger_present, ledger_unreadable = _ledger_rows(ledger_db)
    alarms: List[Dict[str, Any]] = []
    if not ledger_present:
        alarms.append({"kind": "ledger_missing"})
    elif ledger_unreadable:
        alarms.append({"kind": "ledger_unreadable"})

    def _section(name, fn, *args):
        # 损坏库（file is not a database 等）旧实现崩整份报告；
        # 单节 fail-closed：unreadable + 报警，其余节照常出。
        try:
            return fn(*args)
        except sqlite3.Error:
            alarms.append({"kind": "section_unreadable", "section": name})
            return {"present": True, "unreadable": True,
                    "consistent": False}

    report: Dict[str, Any] = {
        "ledger_tasks": len(ledger),
        "ledger_present": ledger_present,
        "ledger_unreadable": ledger_unreadable,
        "space_task_wall": _section(
            "space_task_wall", _wall_section,
            company_space_db, ledger, alarms),
        "goals_json": _goals_section(goals_json, ledger, alarms),
        "legacy_space_tasks": _section(
            "legacy_space_tasks", lambda: _legacy_section(
                legacy_spaces_db, company_space_db, alarms,
                observation_db=observation_db)),
        "task_drafts": _section(
            "task_drafts", _drafts_section, drafts_db, ledger, alarms),
        "task_queue": _section(
            "task_queue", _queue_section,
            scheduler_db, routines_db, ledger, alarms),
    }
    gaps = []
    if not report["task_drafts"].get("task_ref_column_present"):
        gaps.append("task_drafts 无 task_id 引用列：confirmed 草稿"
                    "无法与台账任务对账（确认仍经小队中转）")
    if not report["task_queue"].get("local_jobs", {}).get(
            "has_task_id_column"):
        gaps.append("local_jobs 无 task_id 列且生产入队 payload 无"
                    " task_id/goal_id 写入方（只有 routine_id/"
                    "reminder_id/系统键）：调度记录与台账无引用可"
                    "对账，覆盖率见 jobs_with_task_ref/jobs_total")
    if not report["legacy_space_tasks"].get(
            "observation_counter_present"):
        gaps.append("legacy 只读面观察计数无实盘证据（计数器已接线，"
                    "须传 observation_db 读 api_usage 观察库）："
                    "删面前观察窗零调用尚无证据")
    report["structural_gaps"] = gaps
    report["alarms"] = alarms[:_LIST_CAP]
    report["alarm_count"] = len(alarms)
    report["consistent"] = (
        ledger_present and not ledger_unreadable
        and not alarms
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
