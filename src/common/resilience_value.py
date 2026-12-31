"""韧性形状判定唯一权威（resilience-check，2026-12-26）。

重试循环归 tenacity、熔断状态机归 pybreaker、限流计数归 limits、
舱壁配置归 bulk_value、熔断配置归 circuit_value；本模块只判
fallback/rate/retry 残留面的配置/身份/旗标/计数形状，防假值
字符串开闸、repr 身份、无界配置与垃圾形状骑行。
"""
from __future__ import annotations
from src.common.policy_value import clamped_int, int_in_range_or_raise
from src.common.policy_value import finite_number_or_none

import inspect
from typing import Any, Callable, List, Optional, Tuple, Type

MAX_NAME = 512
MAX_TEXT = 2000
MAX_COUNT = 10 ** 12
MAX_CALLABLES = 64
MAX_LEVELS = 64
MAX_CACHE_ENTRIES = 100000
MAX_TTL = 86400.0
MAX_TIMEOUT = 86400.0
MAX_RATE = 1e9


def name(value: Any, field: str = "name") -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field} must be a string")
    cleaned = value.strip()
    if not cleaned or len(cleaned) > MAX_NAME or any(
            ord(ch) < 32 or ord(ch) == 127 for ch in cleaned):
        raise ValueError(f"{field} must be single-line bounded text")
    return cleaned


def text(value: Any, field: str = "description") -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field} must be a string")
    if len(value) > MAX_TEXT or any(
            (ord(ch) < 32 and ch not in "\n\t") or ord(ch) == 127
            for ch in value):
        raise ValueError(f"{field} must be bounded text")
    return value


def flag(value: Any, field: str) -> bool:
    if not isinstance(value, bool):
        raise ValueError(f"{field} must be a bool")
    return value


def number(value: Any, field: str, *, lo: float, hi: float,
           lo_open: bool = False) -> float:
    if type(value) not in (int, float):
        raise ValueError(f"{field} must be a number")
    number_value = finite_number_or_none(value)
    lo_n, hi_n = finite_number_or_none(lo), finite_number_or_none(hi)
    if number_value is None or lo_n is None or hi_n is None \
            or number_value > hi_n or (
            number_value <= lo_n if lo_open
            else number_value < lo_n):
        raise ValueError(f"{field} out of range")
    return number_value


def clamped_number(value: Any, field: str, *, lo: float, hi: float) -> float:
    """有限真数钳制（既有 delay/jitter 钳制口径）；垃圾/字符串拒绝。"""
    if type(value) not in (int, float):
        raise ValueError(f"{field} must be a number")
    number_value = finite_number_or_none(value)
    lo_n, hi_n = finite_number_or_none(lo), finite_number_or_none(hi)
    if number_value is None or lo_n is None or hi_n is None:
        raise ValueError(f"{field} must be finite")
    return min(max(number_value, lo_n), hi_n)


def clamped_or_default(value: Any, field: str, *, lo: float, hi: float,
                       default: float) -> float:
    """既有 retry 口径：非有限真数回默认，垃圾形状拒绝，有限钳制。"""
    if type(value) not in (int, float):
        raise ValueError(f"{field} must be a number")
    number_value = finite_number_or_none(value)
    lo_n, hi_n = finite_number_or_none(lo), finite_number_or_none(hi)
    if number_value is None:
        return default
    if lo_n is None or hi_n is None:
        raise ValueError(f"{field} must be finite")
    return min(max(number_value, lo_n), hi_n)


def timeout_or_none(value: Any, field: str = "timeout") -> Optional[float]:
    if value is None:
        return None
    return number(value, field, lo=0.0, hi=MAX_TIMEOUT)


def exception_tuple(value: Any, field: str) -> Tuple[Type[Exception], ...]:
    """只认 Exception 子类：进程控制信号不得被吞/重试。裸类与
    list 规范化为 tuple，空/垃圾拒绝（不静默读全部）。"""
    if isinstance(value, type):
        value = (value,)
    if type(value) not in (list, tuple) or not value \
            or len(value) > MAX_CALLABLES or not all(
                isinstance(e, type) and issubclass(e, Exception)
                for e in value):
        raise ValueError(
            f"{field} must be a non-empty tuple of Exception types")
    return tuple(value)


def is_async_callable(value: Any) -> bool:
    """Async function / partial / async-__call__ object detection."""
    if inspect.iscoroutinefunction(value):
        return True
    call = getattr(value, "__call__", None)
    return inspect.iscoroutinefunction(call)


def _sync(value: Any, field: str) -> Callable:
    # Sync resilience patterns never await: an async target would
    # return an un-awaited coroutine counted as success (fallback
    # never fires, retry never retries, bulkhead slot released
    # before the work runs). Refuse the wiring error up front.
    if not callable(value):
        raise TypeError(f"{field} must be callable")
    if is_async_callable(value):
        raise TypeError(
            f"{field} must be a synchronous callable; "
            "async targets are not executed here")
    return value


def callable_list(value: Any, field: str) -> List[Callable]:
    if value is None:
        return []
    if callable(value):
        return [_sync(value, field)]
    if type(value) not in (list, tuple) \
            or len(value) > MAX_CALLABLES:
        raise ValueError(f"{field} must be a list of callables")
    return [_sync(v, field) for v in value]


def callable_or_none(value: Any, field: str) -> Optional[Callable]:
    if value is None:
        return None
    try:
        return _sync(value, field)
    except TypeError:
        raise ValueError(
            f"{field} must be a synchronous callable or None") from None


def callable_func(value: Any, field: str = "call target") -> Callable:
    return _sync(value, field)


def reject_awaitable(value: Any, field: str = "call target") -> Any:
    """Sync target returning a coroutine is the same wiring error:
    close it (no never-awaited warning) and refuse, never count
    the un-run coroutine as success."""
    if inspect.iscoroutine(value):
        value.close()
        raise TypeError(
            f"{field} returned a coroutine; "
            "async targets are not executed here")
    return value


def close_awaitable(value: Any) -> bool:
    """Close a stray coroutine result; True if one was closed."""
    if inspect.iscoroutine(value):
        value.close()
        return True
    return False


def error_name(value: Any, default: str) -> str:
    try:
        return name(value)
    except ValueError:
        return default


def error_message(value: Any, default: str) -> str:
    """Only bounded single-line text rides an error; container
    repr (which can carry secrets) reads as the default."""
    if not isinstance(value, str) or not value.strip() \
            or len(value) > MAX_TEXT or any(
                ord(ch) < 32 or ord(ch) == 127 for ch in value):
        return default
    return value


def cache_entries(value: Any) -> int:
    return int_in_range_or_raise(value, 1, MAX_CACHE_ENTRIES, f"cache_max_entries must be an int in 1..{MAX_CACHE_ENTRIES}")


def count(value: Any) -> int:
    """指标计数读面清洗：垃圾/负数/bool 读 0，封顶。"""
    return clamped_int(value, 0, 0, MAX_COUNT)


def duration(value: Any) -> float:
    number_value = finite_number_or_none(value)
    return number_value if number_value is not None \
        and number_value >= 0 else 0.0


def source(value: Any) -> str:
    try:
        return name(value, "source")
    except ValueError:
        return "none"


def fallback_index(value: Any) -> int:
    from src.common.policy_value import clamped_int
    return clamped_int(value, -1, -1, 10000)
