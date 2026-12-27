"""降级形状判定唯一权威（fallback-check，2026-12-26）。

fallback 本体构造/缓存/降级链归 resilience_value、hints/端点归
failover_value、连通性/本地模型可用性判定归 TS core；本模块只判
模型降级链/路由规则/路由结果与降级适配器的配置/身份/旗标/计数
形状，防假值字符串开闸、裸串逐字拆、repr 身份、无界链与垃圾
形状骑行进降级路径。通用文本/旗标/数值委托 resilience_value。
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional

from src.common import resilience_value as _rv

MAX_FALLBACKS = 32
MAX_RULES = 1000
MAX_PRIORITY = 10 ** 6
MAX_HISTORY_LIMIT = 2000
MAX_PROMPT = 32000
MAX_TOKENS = 8192
MAX_TIMEOUT = 60.0
MAX_AGE = 86400.0

name = _rv.name
flag = _rv.flag


def reason(value: Any, field: str = "reason") -> str:
    return _rv.text(value, field)


def model_ids(value: Any, field: str = "fallback_models") -> List[str]:
    """降级链：裸串是一个模型（不逐字拆），去重保序，封顶拒绝。"""
    if value is None:
        return []
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, (list, tuple)) or len(value) > MAX_FALLBACKS:
        raise ValueError(f"{field} must be a bounded list of model ids")
    out: List[str] = []
    for item in value:
        cleaned = _rv.name(item, field)
        if cleaned not in out:
            out.append(cleaned)
    return out


def model_ids_or_empty(value: Any,
                       exclude: Optional[str] = None) -> List[str]:
    """存量/消费面清洗：垃圾项跳过、去重、排除选中、封顶，不崩主路。"""
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, (list, tuple)):
        return []
    out: List[str] = []
    for item in value:
        try:
            cleaned = _rv.name(item, "fallback_models")
        except ValueError:
            continue
        if cleaned == exclude or cleaned in out:
            continue
        out.append(cleaned)
        if len(out) >= MAX_FALLBACKS:
            break
    return out


def metadata(value: Any, field: str = "metadata") -> Dict[str, Any]:
    if value is None:
        return {}
    if not isinstance(value, dict) or len(value) > 256 or not all(
            isinstance(k, str) for k in value):
        raise ValueError(f"{field} must be a bounded dict with string keys")
    return dict(value)


def estimate(value: Any, field: str) -> float:
    return _rv.number(value, field, lo=0.0, hi=1e18)


def estimate_or_none(value: Any, field: str) -> Optional[float]:
    if value is None:
        return None
    return estimate(value, field)


def confidence(value: Any) -> float:
    return _rv.number(value, "confidence", lo=0.0, hi=1.0)


def priority(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) \
            or abs(value) > MAX_PRIORITY:
        raise ValueError("priority must be a bounded integer")
    return value


def count_or_none(value: Any, field: str,
                  hi: int = 10 ** 12) -> Optional[int]:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int) \
            or value < 0 or value > hi:
        raise ValueError(f"{field} must be a bounded non-negative integer")
    return value


def history_limit(value: Any) -> Optional[int]:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int) \
            or value < 0 or value > MAX_HISTORY_LIMIT:
        raise ValueError("limit must be a bounded non-negative integer")
    return value


def timeout(value: Any, field: str = "timeout") -> float:
    return _rv.number(value, field, lo=0.0, hi=MAX_TIMEOUT, lo_open=True)


def max_age(value: Any) -> float:
    return _rv.number(value, "max_age_seconds", lo=0.0, hi=MAX_AGE)


def callable_or_none(value: Any, field: str) -> Any:
    return _rv.callable_or_none(value, field)


def config_text(value: Any, field: str) -> str:
    """配置文本：None/空读空，垃圾拒绝（不 repr 骑行进路径/模型名）。"""
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError(f"{field} must be a string")
    cleaned = value.strip()
    if len(cleaned) > 4096 or any(
            ord(ch) < 32 or ord(ch) == 127 for ch in cleaned):
        raise ValueError(f"{field} must be single-line bounded text")
    return cleaned


def prompt(value: Any) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError("prompt must be a string")
    if len(value) > MAX_PROMPT:
        raise ValueError("prompt is too long")
    return value.strip()


def max_tokens(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) \
            or value < 1 or value > MAX_TOKENS:
        raise ValueError("max_tokens must be a bounded positive integer")
    return value


def detail(value: Any) -> str:
    """异常详情单行有界，不把无界/多行原文骑行进降级状态面。"""
    text = str(value)
    cleaned = "".join(
        ch if ord(ch) >= 32 and ord(ch) != 127 else " " for ch in text)
    return cleaned[:500]


def finite_or_none(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number_value = float(value)
    return number_value if math.isfinite(number_value) else None


MAX_COUNTER = 10 ** 12


def counter_or_none(value: Any) -> Optional[int]:
    """存量负载/轮询计数判定：bool/负数/天文/容器/字符串读 None。

    篡改计数不得崩排序、不得以负数冒充最闲抢选、不得骑行进
    统计面；调用方对 None 按最忙/归零处置，不回写存量坏行。
    """
    if isinstance(value, bool) or not isinstance(value, int) \
            or value < 0 or value > MAX_COUNTER:
        return None
    return value


def counter_or_zero(value: Any) -> int:
    judged = counter_or_none(value)
    return judged if judged is not None else 0


def benchmark_or_default(value: Any, default: float) -> float:
    """存量 benchmark 值判定：垃圾/NaN/bool 读默认，不崩比较。"""
    judged = finite_or_none(value)
    return judged if judged is not None else default


def label_or_none(value: Any) -> Optional[str]:
    """存量标签判定：只认有界单行文本，容器 repr 不骑行。"""
    try:
        return _rv.name(value, "label")
    except ValueError:
        return None
