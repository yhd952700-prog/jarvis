"""成本智能路由质量闭环（V3-V10 下一档 E，2026-12-19）。

此前成本路由只有分级（cost_routing.grade_turn）+ 省档优先链
（model_router.resolve_light_first_chain）+ 价格护栏，没有质量
反馈：轻档模型答砸/被迫升档多少次无人统计，省钱可能以质量
为代价还不自知。

本模块补闭环。双引擎唯一权威（第七十一批 A）：质量判定
（light/hard 分桶、trials/successes/escalated 计数且升档不算
成功、节省估算累积与未知价永不报 0、0.8 质量线与只有可信
regressed 才停降级；成功率 Beta 后验判定由 TS rate 核内嵌）
只在 TS 核心 ``sidecar/src/routing-quality.ts``（IPC
``routing.quality``），本模块的 Python 判定已删除、只剩适配：
质量账本文件、锁、时间戳与未触碰的账本键/行留 Python 单一
真相，只送 grade 是否 light / success / escalated 布尔与计数、
节省的 int()/float() 转换事实进 IPC，用户内容、model id/name、
路径、密钥不进。核心不可用时 record/status fail-closed 抛错、
不编造判定（light_allowed 的既有聊天契约不变：质量账故障
不拦聊天、按允许，也不编造判定）。

账本单文件原子写，只记计数与估算节省，不记消息原文。
"""

from __future__ import annotations

import logging
import os
import threading
import time
from typing import Any

from src.common.atomic_write import atomic_write_json, load_json_state
from src.common.data_paths import workspace_store_path
from src.common.router_value import (
    grade as _judged_grade,
    outcome_flag,
    savings_or_none,
    state_path as _judged_state_path,
)

logger = logging.getLogger(__name__)

_STATE_ENV = "JARVIS_ROUTING_QUALITY_FILE"
_LOCK = threading.Lock()
#: 轻档质量线展示常量；判定阈值本身在 TS 核心（0.8）。
QUALITY_BASELINE = 0.8


def _state_path(path: str | None = None) -> str:
    if path is not None:
        return _judged_state_path(path)
    return _judged_state_path(
        os.environ.get(_STATE_ENV) or workspace_store_path(
            "jarvis_routing_quality.json"
        ))


def _load(path: str | None = None) -> dict[str, Any]:
    state = load_json_state(_state_path(path), lambda: {})
    if not isinstance(state, dict):
        state = {}
    state.setdefault("light", {"successes": 0, "trials": 0, "escalated": 0})
    state.setdefault("hard", {"successes": 0, "trials": 0, "escalated": 0})
    state.setdefault("estimated_savings_usd", 0.0)
    state.setdefault("savings_known_turns", 0)
    state.setdefault("updated_at", 0.0)
    return state


# ─── 双引擎适配（形状转换 only，判定在 TS 核心） ─────────────


def _int_fact(value: Any) -> dict[str, Any]:
    """int(value or 0) 转换事实：错误名或十进制文本（巨整数保真）。"""
    try:
        return {"error": None, "text": str(int(value or 0))}
    except Exception as exc:  # noqa: BLE001 - error name is the fact
        return {"error": type(exc).__name__, "text": None}


def _float_fact(value: Any, *, or_zero: bool) -> dict[str, Any]:
    """float(value or 0) / float(value) 转换事实，不送原值文本。"""
    try:
        number = float(value or 0) if or_zero else float(value)
    except Exception as exc:  # noqa: BLE001 - error name is the fact
        return {"error": type(exc).__name__, "kind": "finite",
                "value": None, "neg_zero": False}
    if number != number:
        kind, num = "nan", None
    elif number in (float("inf"), float("-inf")):
        kind, num = ("inf" if number > 0 else "-inf"), None
    else:
        kind, num = "finite", number
    return {"error": None, "kind": kind, "value": num,
            "neg_zero": num == 0 and str(number).startswith("-")}


def _row_fact(row: Any) -> dict[str, Any]:
    """账本行 → typed fact；非 dict 行由 TS 在旧触点判 AttributeError。"""
    if not isinstance(row, dict):
        return {"kind": "other"}
    return {
        "kind": "dict",
        "successes": _int_fact(row.get("successes")),
        "trials": _int_fact(row.get("trials")),
        "escalated": _int_fact(row.get("escalated")),
    }


def _quality_call(method: str, facts: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.routing_quality import GLOBAL_SPACE, default_client

    return default_client().call(method, GLOBAL_SPACE, facts)


def _quality_raise(verdict: dict[str, Any]) -> None:
    error = verdict.get("error")
    if error:
        raise {"ValueError": ValueError, "TypeError": TypeError,
               "OverflowError": OverflowError,
               "AttributeError": AttributeError}.get(
                   error, ValueError)(
                       verdict.get("error_message")
                       or f"routing quality conversion failed: {error}")


def _num_value(fact: dict[str, Any] | None) -> float | None:
    if fact is None:
        return None
    kind = fact.get("kind")
    if kind == "nan":
        return float("nan")
    if kind == "inf":
        return float("inf")
    if kind == "-inf":
        return float("-inf")
    if fact.get("neg_zero"):
        return -0.0
    return float(fact.get("value") or 0.0)


def _txn(path: str | None = None):
    """账本写事务：进程内锁 + 跨进程文件锁，_load/落盘须在内。"""
    from src.common.atomic_write import json_ledger_write_txn

    return json_ledger_write_txn(
        _state_path(path), lock=_LOCK, description="路由质量账本")


def record_outcome(
    grade: str,
    *,
    success: bool,
    escalated: bool = False,
    estimated_savings_usd: float | None = None,
    path: str | None = None,
) -> dict[str, Any]:
    """记一轮路由结果。escalated（轻档被迫升档）按轻档失败计。"""
    judged_grade = _judged_grade(grade)
    judged_success = outcome_flag(success, "success")
    judged_escalated = outcome_flag(escalated, "escalated")
    judged_savings = savings_or_none(estimated_savings_usd)
    with _txn(path):
        state = _load(path)
        verdict = _quality_call("record", {
            "grade_is_light": judged_grade == "light",
            "success": judged_success,
            "escalated": judged_escalated,
            "light": _row_fact(state.get("light")),
            "hard": _row_fact(state.get("hard")),
            "savings_present": judged_savings is not None,
            "savings": _float_fact(judged_savings, or_zero=False),
            "state_savings": _float_fact(
                state.get("estimated_savings_usd"), or_zero=True),
            "savings_known": _int_fact(state.get("savings_known_turns")),
        })
        _quality_raise(verdict)
        row = state[verdict["bucket"]]
        row["trials"] = int(verdict["trials_text"])
        if verdict.get("successes_text") is not None:
            row["successes"] = int(verdict["successes_text"])
        if verdict.get("escalated_text") is not None:
            row["escalated"] = int(verdict["escalated_text"])
        if verdict.get("estimated_savings") is not None:
            state["estimated_savings_usd"] = _num_value(
                verdict["estimated_savings"])
            state["savings_known_turns"] = int(
                verdict["savings_known_text"])
        state["updated_at"] = time.time()
        atomic_write_json(_state_path(path), state)
        return dict(state)


def quality_status(path: str | None = None) -> dict[str, Any]:
    """质量状态面：计数 + Beta 后验判定 + 是否允许继续降级。"""
    with _LOCK:
        state = _load(path)
    try:
        dict(state["hard"])
        hard_dict_error = None
    except Exception as exc:  # noqa: BLE001 - error name is the fact
        hard_dict_error = type(exc).__name__
    verdict = _quality_call("status", {
        "light": _row_fact(state.get("light")),
        "hard_dict_error": hard_dict_error,
        "estimated_savings": _float_fact(
            state.get("estimated_savings_usd"), or_zero=False),
        "savings_known": _int_fact(state.get("savings_known_turns")),
        "updated_at": _float_fact(state.get("updated_at"), or_zero=True),
    })
    _quality_raise(verdict)
    judgement = verdict["judgement"]
    return {
        "light": dict(state["light"]),
        "hard": dict(state["hard"]),
        "judgement": {
            "successes": int(judgement["successes_text"]),
            "trials": int(judgement["trials_text"]),
            "baseline": float(judgement["baseline"]),
            "rate": judgement["rate"],
            "posterior_mean": float(judgement["posterior_mean"]),
            "ci_low": float(judgement["ci_low"]),
            "ci_high": float(judgement["ci_high"]),
            "prob_above_baseline": float(
                judgement["prob_above_baseline"]),
            "verdict": judgement["verdict"],
        },
        "quality_baseline": float(verdict["quality_baseline"]),
        # 只有可信跌破质量线才停降级；样本不足/判不准不阻断。
        "light_allowed": bool(verdict["light_allowed"]),
        "estimated_savings_usd": _num_value(
            verdict.get("estimated_savings_usd")),
        "savings_known_turns": int(verdict["savings_known_text"]),
        "updated_at": _num_value(verdict["updated_at"]),
    }


def light_allowed(path: str | None = None) -> bool:
    """聊天分级门：质量账故障时按允许（不拖垮聊天），判定在案。

    Fail-open is the documented chat contract, not a success claim:
    the ledger fault is logged as degraded and no quality verdict
    is fabricated (record/status still fail closed)."""
    allowed = True
    try:
        allowed = bool(quality_status(path)["light_allowed"])
    except Exception:  # noqa: BLE001 - 质量账故障不拦聊天主链
        logger.warning(
            "routing quality ledger unavailable; light tier allowed "
            "by fail-open chat contract (degraded, no verdict)",
            exc_info=True)
    return allowed
