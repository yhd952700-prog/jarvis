"""熔断形状判定唯一权威（circuit-check，2026-12-26）。

熔断状态机判定仍归 pybreaker（经 circuit_breaking.BreakerCore）；
本模块只判配置/身份/计数/时刻形状，防 repr 身份、无界阈值、
假值与垃圾形状骑行进状态机、指标与健康面。
"""
from __future__ import annotations

import math
from typing import Any, Callable, Optional, Tuple, Type

MAX_NAME = 512
MAX_THRESHOLD = 1000
MAX_RESET_TIMEOUT = 86400.0
MAX_COUNT = 10 ** 12
MAX_LISTENERS = 1000


def name(value: Any) -> str:
    if not isinstance(value, str):
        raise ValueError("circuit breaker name must be a string")
    cleaned = value.strip()
    if not cleaned or len(cleaned) > MAX_NAME or any(
            ord(ch) < 32 or ord(ch) == 127 for ch in cleaned):
        raise ValueError("circuit breaker name must be single-line bounded text")
    return cleaned


def name_or_empty(value: Any) -> str:
    try:
        return name(value)
    except ValueError:
        return ""


def threshold(field: str, value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) \
            or not 1 <= value <= MAX_THRESHOLD:
        raise ValueError(f"{field} must be an int in 1..{MAX_THRESHOLD}")
    return value


def reset_timeout(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("reset_timeout must be a positive number")
    number = float(value)
    if not math.isfinite(number) or not 0 < number <= MAX_RESET_TIMEOUT:
        raise ValueError(
            f"reset_timeout must be in (0, {MAX_RESET_TIMEOUT:g}] seconds")
    return number


def expected_exceptions(
        value: Any) -> Tuple[Type[Exception], ...]:
    # 只认 Exception 子类：KeyboardInterrupt/SystemExit 等 BaseException
    # 不得被计入熔断失败（进程控制信号不是下游故障）。
    if not isinstance(value, tuple) or not value or len(value) > 64 or not all(
            isinstance(e, type) and issubclass(e, Exception) for e in value):
        raise ValueError(
            "expected_exceptions must be a non-empty tuple of Exception types")
    return value


def listener(value: Any) -> Optional[Callable]:
    if value is None:
        return None
    if not callable(value):
        raise ValueError("on_state_change must be callable or None")
    return value


def callable_func(value: Any) -> Callable:
    if not callable(value):
        raise TypeError("circuit breaker call target must be callable")
    return value


def count(value: Any) -> int:
    """存量/指标计数读面清洗：垃圾/负数/bool 读 0，封顶。"""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return 0
    return min(value, MAX_COUNT)


def restore_count(field: str, value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) \
            or not 0 <= value <= MAX_COUNT:
        raise ValueError(f"{field} must be a non-negative int")
    return value


def epoch(field: str, value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field} must be a finite number")
    number = float(value)
    if not math.isfinite(number) or number < 0:
        raise ValueError(f"{field} must be a finite non-negative number")
    return number


def moment(value: Any) -> Optional[float]:
    """指标时刻读面清洗：垃圾/非有限/负数读 None。"""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if math.isfinite(number) and number >= 0 else None
