"""任务优先级唯一语义（调度排序 / aging 单一权威）。

判定（归一四档/别名/数值档、strict 两式文案、有效档
aging 升档封顶、排序键选取）唯一权威是 TS 核心
``sidecar/src/task-priority-judgement.ts``（IPC
``task.priority``，global_legacy 信封，双引擎第
179 批 A）；本模块旧判定已删，只做适配：按 TS
phase 步进提取 typed facts（kind/转换 outcome/
真值探针/数值 fact/归一词），tie id 原文与 value
repr 本地回填不进 IPC，探针异常按 TS 选定来源
旧序本地重抛，核心不可用 fail-closed 绝不编造
优先级。导出常量为数据留 Python；SQL 排序式
（task_ledger / local_scheduler）为数据面排序
镜像登记。

档位与既有 ``src/ai/goal_task_graph.GoalDefinition.priority``
逐字对齐：``low / medium / high / critical``，默认 ``medium``，
不造第二套。输入别名仅在边界归一：``urgent -> critical``、
``normal -> medium``（派单口语），落盘一律 canonical 四档。
``goal_task_graph.TaskNode.priority`` 的 int 0-10 映射：
>=9 critical、7-8 high、4-6 medium、<=3 low。

调度口径（写死可测）：
* 有效优先级 = 基础档 + aging 升档；每等待
  ``AGING_PROMOTION_SECONDS``（4 小时）升一档，封顶 critical；
* 排序：有效档降序，同有效档按创建时间升序（FIFO），
  再按 id 升序定序；
* 封顶后老任务靠 FIFO 排在新 critical 前面，低优先级
  不会被源源不断的高优先级饿死。
"""

from __future__ import annotations

from src.common.policy_value import SEVERITY_WORDS as _SEVERITY_WORDS

import math
import time
from typing import Any

PRIORITIES = _SEVERITY_WORDS
DEFAULT_PRIORITY = "medium"
PRIORITY_RANK = {name: rank for rank, name in enumerate(PRIORITIES)}
AGING_PROMOTION_SECONDS = 4 * 3600


def _judge(method, params):
    from src.dual_engine import task_priority_judgement as _core

    return _core.judge(method, params)


def _float_fact(raw):
    try:
        number = float(raw)
    except BaseException as exc:  # noqa: BLE001 - TS selects source
        return {"error": True}, exc
    if math.isnan(number):
        return {"special": "nan"}, None
    if math.isinf(number):
        return {"special": "inf" if number > 0 else "-inf"}, None
    fact = {"value": number}
    if number == 0 and math.copysign(1.0, number) < 0:
        fact["neg_zero"] = True
    return fact, None


def _decode_fact(fact):
    if fact.get("special") == "inf":
        return float("inf")
    if fact.get("special") == "-inf":
        return float("-inf")
    if fact.get("special") == "nan":
        return float("nan")
    if fact.get("neg_zero"):
        return -0.0
    return float(fact["value"])


def _bool_fact(raw):
    try:
        return {"truthy": bool(raw)}, None
    except BaseException as exc:  # noqa: BLE001 - TS selects source
        return {"error": True}, exc


def normalize_priority(value: Any, *, strict: bool = False) -> str | None:
    """归一到 canonical 四档；认不出时 strict 抛 ValueError，
    否则返回 None（调用方决定保留旧值或落默认）。"""
    errors = {}
    if value is None or isinstance(value, bool):
        params: dict[str, Any] = {"kind": "none_bool"}
    elif isinstance(value, (int, float)):
        fact, exc = _float_fact(value)
        params = {"kind": "number", "fact": fact}
        errors["float"] = exc
    else:
        params = {"kind": "text"}
        try:
            params["normalized"] = str(value).strip().lower()
        except BaseException as exc:  # noqa: BLE001 - TS selects
            params["text_error"] = True
            errors["text"] = exc
    verdict = _judge("normalize", params)
    if verdict.get("action") == "raise":
        raise errors[verdict["source"]]
    if verdict.get("action") == "probe_strict":
        strict_params: dict[str, Any] = {"variant": verdict["variant"]}
        try:
            strict_params["strict"] = bool(strict)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            strict_params["strict_error"] = True
            errors["strict"] = exc
        verdict = _judge("normalize_strict", strict_params)
        if verdict.get("action") == "raise":
            raise errors[verdict["source"]]
        if verdict.get("action") == "raise_unknown":
            suffix = "（别名 urgent/normal）" \
                if verdict.get("alias_suffix") else ""
            raise ValueError(
                f"未知优先级："
                f"{value[:64] if type(value) is str else type(value).__name__}"
                f"；可选 {', '.join(PRIORITIES)}"
                f"{suffix}")
    return verdict["value"]


def effective_priority(
    priority: Any,
    created_at_epoch: float | None,
    *,
    now: float | None = None,
) -> str:
    """基础档 + aging 升档（4 小时/档，封顶 critical）。"""
    normalized = normalize_priority(priority)
    verdict = _judge(
        "effective", {"phase": "base", "normalized": normalized})
    base = verdict["base"]
    errors = {}
    created_fact, exc = _bool_fact(created_at_epoch)
    errors["created_bool"] = exc
    verdict = _judge("effective", {
        "phase": "created", "base": base, "created": created_fact})
    if verdict.get("action") == "raise":
        raise errors[verdict["source"]]
    if verdict.get("action") == "done":
        return verdict["value"]
    if now is None:
        try:
            now_fact, exc = _float_fact(time.time())
        except BaseException as time_exc:  # noqa: BLE001 - TS selects
            now_fact, exc = {"error": True}, time_exc
    else:
        now_fact, exc = _float_fact(now)
    errors["now_float"] = exc
    verdict = _judge("effective", {
        "phase": "now", "base": base, "now_fact": now_fact})
    if verdict.get("action") == "raise":
        raise errors[verdict["source"]]
    created_num_fact, exc = _float_fact(created_at_epoch)
    errors["created_float"] = exc
    verdict = _judge("effective", {
        "phase": "aging", "base": base,
        "now_fact": verdict["now_fact"],
        "created_fact": created_num_fact})
    if verdict.get("action") == "raise":
        raise errors[verdict["source"]]
    if verdict.get("action") == "raise_nan_int":
        raise ValueError("cannot convert float NaN to integer")
    return verdict["value"]


def priority_sort_key(
    priority: Any,
    created_at_epoch: float | None,
    tie_id: str = "",
    *,
    now: float | None = None,
) -> tuple:
    """升序 sort key = 调度顺序（有效档降序、FIFO、id 定序）。"""
    effective = effective_priority(priority, created_at_epoch, now=now)
    verdict = _judge(
        "sort_key", {"phase": "effective", "effective": effective})
    neg_rank = verdict["neg_rank"]
    errors = {}
    created_fact, exc = _bool_fact(created_at_epoch)
    errors["created_bool"] = exc
    verdict = _judge("sort_key", {
        "phase": "created", "neg_rank": neg_rank,
        "created": created_fact})
    if verdict.get("action") == "raise":
        raise errors[verdict["source"]]
    if verdict.get("action") == "probe_epoch":
        epoch_fact, exc = _float_fact(created_at_epoch)
        errors["epoch_float"] = exc
        verdict = _judge("sort_key", {
            "phase": "epoch", "neg_rank": neg_rank,
            "epoch_fact": epoch_fact})
        if verdict.get("action") == "raise":
            raise errors[verdict["source"]]
    epoch = verdict["epoch"]
    tie: dict[str, Any] = {}
    tie_text = ""
    try:
        tie_truthy = bool(tie_id)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        tie = {"error": "bool"}
        errors["tie_bool"] = exc
    else:
        if tie_truthy:
            try:
                tie_text = str(tie_id)
            except BaseException as exc:  # noqa: BLE001 - TS selects
                tie = {"error": "str"}
                errors["tie_str"] = exc
    verdict = _judge("sort_key", {
        "phase": "tie", "neg_rank": neg_rank,
        "epoch": epoch, "tie": tie})
    if verdict.get("action") == "raise":
        raise errors[verdict["source"]]
    return (verdict["neg_rank"], _decode_fact(verdict["epoch"]), tie_text)


__all__ = [
    "AGING_PROMOTION_SECONDS",
    "DEFAULT_PRIORITY",
    "PRIORITIES",
    "PRIORITY_RANK",
    "effective_priority",
    "normalize_priority",
    "priority_sort_key",
]
