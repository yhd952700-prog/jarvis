"""黄金门形状判定唯一权威（golden-check 20261227）。

残留面：GoldenRegression 构造/run/provider/status 回显、
golden_gate 适配层 facts/verdict、双引擎 golden wrapper
信封/请求/回包。垃圾形状曾崩溃、容器 repr 骑行进账本/
日志/错误、NaN tolerance 让回落判定永不触发、容器
provider 答案被 str() 后照常评分。通用判定委托
gate_value，不另立副本；TS 判定核心不动。
"""
from __future__ import annotations

import math
from typing import Any, Dict, Mapping, Optional

from src.common.gate_value import (
    gate_flag, gate_identity_or_none, gate_text)

__all__ = [
    "golden_context", "golden_detail", "golden_envelope_space",
    "golden_finite_or_none", "golden_flag", "golden_identity",
    "golden_max_age_days", "golden_params", "golden_reasons",
    "golden_state", "golden_store_path", "golden_text",
    "golden_tolerance", "golden_unwrap_error",
]

_STATES = frozenset({"passed", "blocked", "no_baseline", "unknown"})


def golden_text(value: Any, cap: int = 500) -> str:
    return gate_text(value, cap)


def golden_identity(value: Any) -> Optional[str]:
    return gate_identity_or_none(value)


def golden_flag(value: Any) -> bool:
    return gate_flag(value)


def golden_context(value: Any) -> str:
    return gate_text(value, 200)


def golden_state(value: Any) -> str:
    text = gate_text(value, 50).lower()
    return text if text in _STATES else "unknown"


def golden_finite_or_none(value: Any) -> Optional[float]:
    if type(value) not in (int, float):
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def golden_store_path(value: Any) -> Optional[str]:
    if value is None:
        return None
    if (type(value).__module__ == "pathlib" and type(value).__name__ in ("PosixPath", "WindowsPath")):
        text = str(value)
    elif type(value) is str:
        text = value.strip()
    else:
        raise TypeError("golden store_path must be text or Path")
    if not text or "\x00" in text:
        raise ValueError("golden store_path must be non-empty text")
    return text


def golden_tolerance(value: Any) -> float:
    number = golden_finite_or_none(value)
    if number is None or not 0.0 <= number <= 1.0:
        raise ValueError(
            "golden tolerance must be a finite number in [0, 1]")
    return number


def golden_max_age_days(value: Any) -> Optional[float]:
    if value is None:
        return None
    number = golden_finite_or_none(value)
    if number is None or number <= 0:
        raise ValueError(
            "golden max_age_days must be a finite positive number")
    return number


def golden_detail(data: Mapping[str, Any]) -> str:
    if type(data) is not dict:
        return ""
    for key in ("detail", "reason", "message"):
        text = gate_text(data.get(key), 1000)
        if text:
            return text
    reasons = data.get("reasons")
    if isinstance(reasons, str):
        return gate_text(reasons, 1000)
    if type(reasons) in (list, tuple):
        parts = [gate_text(item, 300) for item in reasons]
        return "; ".join(p for p in parts if p)[:1000]
    return ""


def golden_reasons(value: Any) -> list:
    if isinstance(value, str):
        text = gate_text(value, 500)
        return [text] if text else []
    if type(value) in (list, tuple):
        return [text for item in value
                if (text := gate_text(item, 500))]
    return []


def golden_envelope_space(value: Any, fallback: str) -> str:
    return gate_identity_or_none(value) or fallback


def golden_params(value: Any) -> Dict[str, Any]:
    if value is None:
        return {}
    if not isinstance(value, Mapping):
        raise TypeError("golden params must be a mapping")
    return dict(value)


def golden_unwrap_error(response: Any, default_message: str):
    """回包错误形状判定：(name, message, reason) 全判定，
    垃圾不回吐；ok 真 True 时返回 None。"""
    if type(response) is not dict:
        return "Error", default_message, None
    if response.get("ok") is True:
        return None
    error = response.get("error")
    if type(error) is not dict:
        return "Error", default_message, None
    name = gate_identity_or_none(error.get("name")) or "Error"
    message = gate_text(error.get("message"), 1000) \
        or default_message
    reason = gate_identity_or_none(error.get("reason"))
    return name, message, reason
