"""任务合一第二期③：A 存量任务与统一台账逐行对账。

A 表（team_tasks）删表前只是存量句柄，任务实体以统一台账
（source=team，旧 team_task_ 编号原样作 task_id）为准。本模块
按旧编号逐行比对两边：

* 缺失（A 有、台账无）：apply 时经台账 sync_view_task 回填，
  与日常派活同步同一条路，不造第二账本；
* 不一致（标题/状态映射/归属/Space/产物不同）：apply 时同路
  修正；人工接管（human_hold）是有意覆盖，只计数不覆盖；
* 冲突（同编号台账行 source 不是 team）：只报不碰，绝不抢
  别域任务；
* 孤儿（台账 team 行在 A 无执行记录）：只报不删。删 A 旧表
  的门在 team_store.drop_legacy_team_tasks_if_safe：本对账
  missing/mismatched/conflicts/manual_override 全零且每条
  存量有台账执行记录才删（孤儿是停写后新任务，不阻断）。

默认只读对账（apply=False）；apply 幂等，第二次跑应零差
（孤儿/冲突/人工接管除外，如实留在报告里）。
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

_PAGE = 200


def _ledger_team_rows(ledger: Any) -> Dict[str, Dict[str, Any]]:
    rows: Dict[str, Dict[str, Any]] = {}
    offset = 0
    while True:
        page = ledger.list_tasks(source="team", limit=_PAGE, offset=offset)
        items = list(page.get("items") or [])
        for item in items:
            rows[str(item["task_id"])] = item
        offset += len(items)
        if not items or offset >= int(page.get("total") or 0):
            return rows


def _expected_status(ledger: Any, record: Dict[str, Any]) -> str:
    mapper = getattr(ledger, "map_view_status", None)
    if mapper is None:
        return str(record.get("status") or "")
    return str(mapper(
        record.get("status"),
        has_assignee=bool(record.get("agent_id") or record.get("role")),
    ))


def _diff_fields(
    ledger: Any, record: Dict[str, Any], row: Dict[str, Any]
) -> List[str]:
    fields: List[str] = []
    if str(row.get("title") or "") != str(record.get("title") or ""):
        fields.append("title")
    if str(row.get("status") or "") != _expected_status(ledger, record):
        fields.append("status")
    assignee = row.get("assignee") or {}
    if str(assignee.get("id") or "") != str(record.get("agent_id") or ""):
        fields.append("assignee_id")
    if str(assignee.get("name") or "") != str(record.get("role") or ""):
        fields.append("assignee_name")
    # A 侧 Space 只在 meta 里（派活时也可能只传参不落 meta）：
    # A 为空不算差、绝不据此清台账 Space；A 有值才比。
    meta = record.get("meta") or {}
    space_id = str(meta.get("space_id") or "")
    if space_id and str(row.get("space_id") or "") != space_id:
        fields.append("space_id")
    if list(row.get("artifacts") or []) != list(record.get("artifacts") or []):
        fields.append("artifacts")
    return fields


def _apply_record(ledger: Any, record: Dict[str, Any]) -> None:
    meta = record.get("meta") or {}
    sync_execution = getattr(ledger, "sync_team_execution", None)
    if sync_execution is not None:
        # 存量执行记录一并迁台账 steps/runs（停 A 写后唯一执行面）。
        sync_execution(
            record, space_id=str(meta.get("space_id") or "") or None)
        return
    ledger.sync_view_task(
        task_id=str(record["task_id"]),
        title=str(record.get("title") or ""),
        status=str(record.get("status") or "running"),
        source="team",
        space_id=str(meta.get("space_id") or "") or None,
        assignee_type="bot" if record.get("agent_id") else "none",
        assignee_id=str(record.get("agent_id") or ""),
        assignee_name=str(record.get("role") or ""),
        created_at=record.get("created_at"),
        artifacts=list(record.get("artifacts") or []),
    )


def reconcile_team_tasks(
    store: Any,
    ledger: Any,
    *,
    apply: bool = False,
    sample_limit: int = 20,
) -> Dict[str, Any]:
    """逐行对账 A 存量 ↔ 台账 source=team；apply 时回填/修正。

    返回报告：计数全量、样本封顶。zero_diff 只在缺失/不一致/
    冲突/孤儿全零时为真（人工接管单列，不算差也不冒充零差
    之外的东西）。apply 失败逐条记 failures，不中断其余行。
    """
    records = list(store.list_all_tasks())
    ledger_rows = _ledger_team_rows(ledger)
    by_id = {str(r["task_id"]): r for r in records}

    missing: List[str] = []
    mismatched: List[Dict[str, Any]] = []
    conflicts: List[str] = []
    manual_override: List[str] = []
    matched = 0
    for record in records:
        task_id = str(record["task_id"])
        row = ledger_rows.get(task_id)
        if row is None:
            other = ledger.get_task(task_id)
            if other is not None:
                conflicts.append(task_id)
            else:
                missing.append(task_id)
            continue
        fields = _diff_fields(ledger, record, row)
        if not fields:
            matched += 1
        elif row.get("human_hold"):
            manual_override.append(task_id)
        else:
            mismatched.append({"task_id": task_id, "fields": fields})
    orphans = sorted(set(ledger_rows) - set(by_id))

    applied = 0
    failures: List[Dict[str, str]] = []
    if apply:
        targets = [by_id[t] for t in missing]
        targets += [by_id[m["task_id"]] for m in mismatched]
        for record in targets:
            try:
                _apply_record(ledger, record)
                applied += 1
            except Exception as exc:  # noqa: BLE001 - 逐条记，不中断
                failures.append({
                    "task_id": str(record["task_id"]),
                    "error": type(exc).__name__,
                })
                logger.exception(
                    "team reconcile apply failed: %s", record.get("task_id"))

    cap = max(0, int(sample_limit))
    return {
        "apply": bool(apply),
        "store_total": len(records),
        "ledger_team_total": len(ledger_rows),
        "matched": matched,
        "missing_in_ledger": len(missing),
        "mismatched": len(mismatched),
        "conflicts": len(conflicts),
        "orphans_in_ledger": len(orphans),
        "manual_override": len(manual_override),
        "applied": applied,
        "failures": failures[:cap],
        "failure_total": len(failures),
        "zero_diff": not (missing or mismatched or conflicts or orphans),
        "samples": {
            "missing_in_ledger": missing[:cap],
            "mismatched": mismatched[:cap],
            "conflicts": conflicts[:cap],
            "orphans_in_ledger": orphans[:cap],
            "manual_override": manual_override[:cap],
        },
    }


def reconcile_team_tasks_safe(
    store: Any, *, apply: bool = True
) -> Optional[Dict[str, Any]]:
    """启动钩子版：无存量不碰台账；任何失败只记日志不拖垮派活。"""
    try:
        if not store.list_all_tasks():
            return None
        from src.gateway.task_ledger import get_task_ledger

        report = reconcile_team_tasks(store, get_task_ledger(), apply=apply)
        if not report["zero_diff"] or report["applied"]:
            logger.info("team task reconcile: %s", {
                k: report[k] for k in (
                    "store_total", "ledger_team_total", "matched",
                    "missing_in_ledger", "mismatched", "conflicts",
                    "orphans_in_ledger", "manual_override", "applied",
                    "failure_total", "zero_diff")
            })
        return report
    except Exception:  # noqa: BLE001 - 对账不拖垮建队/派活
        logger.exception("team task reconcile failed")
        return None
