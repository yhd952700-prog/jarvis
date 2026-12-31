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

对账判定（分类/diff 字段序/孤儿/计数/zero_diff/样本封顶/
apply 目标序与失败封顶）唯一权威是 TS 核心
``sidecar/src/team-reconcile-judgement.ts``（双引擎 222A，
IPC ``team.reconcile``，global_legacy 信封）；本模块只做
适配：按旧序分阶段探针（存量列表、台账分页、逐行 row/
other/diff 相等探针、diff 非空才探 human_hold、本地 apply、
apply 后才转 sample_limit）提取 typed facts（索引/在位与
相等布尔/human_hold 真值/孤儿排序 rank/apply 成败），
task_id/标题/状态/归属/Space/产物原文不进 IPC、按索引
本地回填。核心不可用 fail-closed 抛错，不编造对账结论；
既有 safe/drop 包装照旧捕获。
"""

from __future__ import annotations

import logging
from typing import Any

from src.common.team_value import (
    team_artifacts, team_dict, team_flag, team_id, team_sample_limit,
    team_text, team_total,
)

logger = logging.getLogger(__name__)

_PAGE = 200


def _judge(params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.team_reconcile_judgement import GLOBAL_SPACE, judge

    return judge("team_reconcile", GLOBAL_SPACE, params)


def _ledger_team_rows(ledger: Any) -> dict[str, dict[str, Any]]:
    rows: dict[str, dict[str, Any]] = {}
    offset = 0
    while True:
        page = team_dict(
            ledger.list_tasks(source="team", limit=_PAGE, offset=offset))
        raw = page.get("items")
        items = raw if isinstance(raw, list) else []
        for item in items:
            if isinstance(item, dict) and team_id(item.get("task_id")):
                rows[team_id(item.get("task_id"))] = item
        offset += len(items)
        if not items or offset >= team_total(page.get("total"), offset):
            return rows


def _expected_status(ledger: Any, record: dict[str, Any]) -> str:
    mapper = getattr(ledger, "map_view_status", None)
    if mapper is None:
        return team_text(record.get("status"))
    return team_text(mapper(
        team_text(record.get("status")),
        has_assignee=bool(team_id(record.get("agent_id"))
                          or team_text(record.get("role"))),
    ))


def _diff_facts(
    ledger: Any, record: dict[str, Any], row: dict[str, Any]
) -> dict[str, Any]:
    """旧 _diff_fields 的探针序，只提取相等布尔，字段判定归 TS。"""
    title_eq = team_text(row.get("title")) == team_text(record.get("title"))
    status_eq = team_text(row.get("status")) == _expected_status(ledger, record)
    assignee = team_dict(row.get("assignee"))
    assignee_id_eq = (
        team_id(assignee.get("id")) == team_id(record.get("agent_id")))
    assignee_name_eq = (
        team_text(assignee.get("name")) == team_text(record.get("role")))
    # A 侧 Space 只在 meta 里（派活时也可能只传参不落 meta）：
    # A 为空不算差、绝不据此清台账 Space；A 有值才比。
    meta = team_dict(record.get("meta"))
    space_id = team_id(meta.get("space_id"))
    space_eq = (
        team_id(row.get("space_id")) == space_id) if space_id else None
    artifacts_eq = (
        team_artifacts(row.get("artifacts")) == team_artifacts(record.get("artifacts")))
    return {
        "title_eq": title_eq,
        "status_eq": status_eq,
        "assignee_id_eq": assignee_id_eq,
        "assignee_name_eq": assignee_name_eq,
        "space_present": bool(space_id),
        "space_eq": space_eq,
        "artifacts_eq": artifacts_eq,
    }


def _apply_record(ledger: Any, record: dict[str, Any]) -> None:
    meta = team_dict(record.get("meta"))
    sync_execution = getattr(ledger, "sync_team_execution", None)
    if sync_execution is not None:
        # 存量执行记录一并迁台账 steps/runs（停 A 写后唯一执行面）。
        sync_execution(
            record, space_id=team_id(meta.get("space_id")) or None)
        return
    ledger.sync_view_task(
        task_id=team_id(record.get("task_id")),
        title=team_text(record.get("title")),
        status=team_text(record.get("status")) or "running",
        source="team",
        space_id=team_id(meta.get("space_id")) or None,
        assignee_type="bot" if team_id(record.get("agent_id")) else "none",
        assignee_id=team_id(record.get("agent_id")),
        assignee_name=team_text(record.get("role")),
        created_at=record.get("created_at"),
        artifacts=team_artifacts(record.get("artifacts")),
    )


def reconcile_team_tasks(
    store: Any,
    ledger: Any,
    *,
    apply: bool = False,
    sample_limit: int = 20,
) -> dict[str, Any]:
    """逐行对账 A 存量 ↔ 台账 source=team；apply 时回填/修正。

    返回报告：计数全量、样本封顶。zero_diff 只在缺失/不一致/
    冲突/孤儿全零时为真（人工接管单列，不算差也不冒充零差
    之外的东西）。apply 失败逐条记 failures，不中断其余行。
    """
    raw_records = store.list_all_tasks()
    records = [r for r in raw_records
               if isinstance(r, dict) and team_id(r.get("task_id"))]
    apply = team_flag(apply)
    ledger_rows = _ledger_team_rows(ledger)
    by_id: dict[str, dict[str, Any]] = {}
    record_ids: list[str] = []
    last_index: dict[str, int] = {}
    for index, record in enumerate(records):
        task_id = team_id(record.get("task_id"))
        record_ids.append(task_id)
        by_id[task_id] = record
        last_index[task_id] = index

    facts: list[dict[str, Any]] = []
    for record in records:
        task_id = team_id(record.get("task_id"))
        row = ledger_rows.get(task_id)
        fact: dict[str, Any] = {
            "row_present": row is not None,
            "other_present": None,
            "title_eq": None,
            "status_eq": None,
            "assignee_id_eq": None,
            "assignee_name_eq": None,
            "space_present": None,
            "space_eq": None,
            "artifacts_eq": None,
            "human_hold": None,
            "last_index": last_index[task_id],
        }
        if row is None:
            fact["other_present"] = ledger.get_task(task_id) is not None
        else:
            fact.update(_diff_facts(ledger, record, row))
            # 逐行 diff 阶段：fields 非空才探 human_hold，
            # 探针序与异常优先序与旧逐行循环一致。
            diff = _judge(
                {"phase": "diff", "records": [fact], "ledger": []})
            if diff["fields"][0]:
                fact["human_hold"] = team_flag(row.get("human_hold"))
        facts.append(fact)

    ledger_ids = list(ledger_rows)
    rank = {task_id: position
            for position, task_id in enumerate(sorted(ledger_ids))}
    ledger_facts = [
        {"in_records": task_id in by_id, "rank": rank[task_id]}
        for task_id in ledger_ids
    ]

    classified = _judge(
        {"phase": "classify", "records": facts, "ledger": ledger_facts})
    targets = classified["targets"]

    outcomes: list[bool] = []
    failures: dict[int, dict[str, str]] = {}
    if apply:
        for position, target in enumerate(targets):
            record = records[target]
            try:
                _apply_record(ledger, record)
                outcomes.append(True)
            except Exception as exc:  # noqa: BLE001 - 逐条记，不中断
                outcomes.append(False)
                failures[position] = {
                    "task_id": team_id(record.get("task_id")),
                    "error": type(exc).__name__,
                }
                logger.exception(
                    "team reconcile apply failed: %s", record.get("task_id"))

    cap_raw = team_sample_limit(sample_limit)
    report = _judge({
        "phase": "report",
        "records": facts,
        "ledger": ledger_facts,
        "apply": apply,
        "outcomes": outcomes,
        "cap_raw": cap_raw,
    })
    samples = report["samples"]
    return {
        "apply": report["apply"],
        "store_total": report["store_total"],
        "ledger_team_total": report["ledger_team_total"],
        "matched": report["matched"],
        "missing_in_ledger": report["missing_in_ledger"],
        "mismatched": report["mismatched"],
        "conflicts": report["conflicts"],
        "orphans_in_ledger": report["orphans_in_ledger"],
        "manual_override": report["manual_override"],
        "applied": report["applied"],
        "failures": [failures[position]
                     for position in report["failure_positions"]],
        "failure_total": report["failure_total"],
        "zero_diff": report["zero_diff"],
        "samples": {
            "missing_in_ledger": [
                record_ids[index] for index in samples["missing_in_ledger"]],
            "mismatched": [
                {"task_id": record_ids[entry["index"]],
                 "fields": entry["fields"]}
                for entry in samples["mismatched"]
            ],
            "conflicts": [
                record_ids[index] for index in samples["conflicts"]],
            "orphans_in_ledger": [
                ledger_ids[index] for index in samples["orphans_in_ledger"]],
            "manual_override": [
                record_ids[index] for index in samples["manual_override"]],
        },
    }


def reconcile_team_tasks_safe(
    store: Any, *, apply: bool = True
) -> dict[str, Any | None]:
    """启动钩子版：无存量不碰台账；任何失败只记日志不拖垮派活。"""
    try:
        if not store.list_all_tasks():
            return None
        from src.gateway.task_ledger import get_task_ledger

        report = reconcile_team_tasks(store, get_task_ledger(), apply=team_flag(apply))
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
