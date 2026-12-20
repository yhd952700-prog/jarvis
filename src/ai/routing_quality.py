"""成本智能路由质量闭环（V3-V10 下一档 E，2026-12-19）。

此前成本路由只有分级（cost_routing.grade_turn）+ 省档优先链
（model_router.resolve_light_first_chain）+ 价格护栏，没有质量
反馈：轻档模型答砸/被迫升档多少次无人统计，省钱可能以质量
为代价还不自知。

本模块补闭环，判定不自研：成功率判定唯一权威 =
src/common/rate_judgement.judge_rate（TS 双引擎核心 Beta 后验判定）。轻档
成功率可信跌破质量线（verdict=regressed 对 0.8 基线）时，
light_allowed() 返回 False，聊天分级自动停降级回默认模型；
样本不足/判不准时不阻断（不拿噪声关功能），状态如实展示。

账本单文件原子写，只记计数与估算节省，不记消息原文。
"""

from __future__ import annotations

import os
import threading
import time
from typing import Any, Dict, Optional

from src.common.atomic_write import atomic_write_json, load_json_state
from src.common.data_paths import workspace_store_path
from src.common.rate_judgement import judge_rate

_STATE_ENV = "JARVIS_ROUTING_QUALITY_FILE"
_LOCK = threading.Lock()
#: 轻档质量线：成功率可信低于八成即停降级。
QUALITY_BASELINE = 0.8


def _state_path(path: Optional[str] = None) -> str:
    return path or os.environ.get(_STATE_ENV) or workspace_store_path(
        "jarvis_routing_quality.json"
    )


def _load(path: Optional[str] = None) -> Dict[str, Any]:
    state = load_json_state(_state_path(path), lambda: {})
    if not isinstance(state, dict):
        state = {}
    state.setdefault("light", {"successes": 0, "trials": 0, "escalated": 0})
    state.setdefault("hard", {"successes": 0, "trials": 0, "escalated": 0})
    state.setdefault("estimated_savings_usd", 0.0)
    state.setdefault("savings_known_turns", 0)
    state.setdefault("updated_at", 0.0)
    return state


def record_outcome(
    grade: str,
    *,
    success: bool,
    escalated: bool = False,
    estimated_savings_usd: Optional[float] = None,
    path: Optional[str] = None,
) -> Dict[str, Any]:
    """记一轮路由结果。escalated（轻档被迫升档）按轻档失败计。"""
    bucket = "light" if grade == "light" else "hard"
    with _LOCK:
        state = _load(path)
        row = state[bucket]
        row["trials"] = int(row.get("trials") or 0) + 1
        if success and not escalated:
            row["successes"] = int(row.get("successes") or 0) + 1
        if escalated:
            row["escalated"] = int(row.get("escalated") or 0) + 1
        if estimated_savings_usd is not None:
            state["estimated_savings_usd"] = round(
                float(state.get("estimated_savings_usd") or 0.0)
                + float(estimated_savings_usd),
                6,
            )
            state["savings_known_turns"] = (
                int(state.get("savings_known_turns") or 0) + 1
            )
        state["updated_at"] = time.time()
        atomic_write_json(_state_path(path), state)
        return dict(state)


def quality_status(path: Optional[str] = None) -> Dict[str, Any]:
    """质量状态面：计数 + Beta 后验判定 + 是否允许继续降级。"""
    with _LOCK:
        state = _load(path)
    light = state["light"]
    judgement = judge_rate(
        int(light.get("successes") or 0),
        int(light.get("trials") or 0),
        QUALITY_BASELINE,
    )
    return {
        "light": dict(light),
        "hard": dict(state["hard"]),
        "judgement": judgement,
        "quality_baseline": QUALITY_BASELINE,
        # 只有可信跌破质量线才停降级；样本不足/判不准不阻断。
        "light_allowed": judgement["verdict"] != "regressed",
        "estimated_savings_usd": (
            float(state["estimated_savings_usd"])
            if int(state.get("savings_known_turns") or 0) > 0
            else None
        ),
        "savings_known_turns": int(state.get("savings_known_turns") or 0),
        "updated_at": float(state.get("updated_at") or 0.0),
    }


def light_allowed(path: Optional[str] = None) -> bool:
    """聊天分级门：质量账故障时按允许（不拖垮聊天），判定在案。"""
    try:
        return bool(quality_status(path)["light_allowed"])
    except Exception:  # noqa: BLE001 - 质量账故障不拦聊天主链
        return True
