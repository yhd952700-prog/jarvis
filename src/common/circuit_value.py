"""熔断形状判定唯一权威（circuit-check，2026-12-26）。

熔断状态机判定仍归 pybreaker（经 circuit_breaking.BreakerCore）；
本模块只判配置/身份/计数/时刻形状，防 repr 身份、无界阈值、
假值与垃圾形状骑行进状态机、指标与健康面。

Numeric verdicts (threshold/reset_timeout/count/
restore_count/epoch/moment) live in the TS core
``circuit.value``
(sidecar/src/circuit-value-judgement.ts, dual343 A);
this module keeps probes only (kind plus int/float
repr). Name text, exception types and callables stay
local. Core unavailable: write faces refuse
(ValueError), count reads 0, moment reads None, fail
closed. Former Python numeric verdicts deleted.
"""
from __future__ import annotations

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


def _fact(value: Any) -> dict:
    """Probe: kind + int/float repr; verdict in TS.

    Only true int/float shapes carry facts (bool, str
    and containers are invalid, as before)."""
    if value is None:
        return {"kind": "none", "int": None, "float": None}
    if isinstance(value, bool):
        return {"kind": "bool", "int": None, "float": None}
    if isinstance(value, int):
        text = str(value)
        int_fact = text if len(text.lstrip("-")) <= 19 else (
            "overflow_neg" if value < 0 else "overflow_pos")
        try:
            float_fact = repr(float(value))
        except OverflowError:
            float_fact = "overflow"
        return {"kind": "int", "int": int_fact,
                "float": float_fact}
    if isinstance(value, float):
        return {"kind": "float", "int": None,
                "float": repr(value)}
    return {"kind": "invalid", "int": None, "float": None}


def _judge(method: str, value: Any):
    from src.dual_engine.circuit_value_judgement import judge

    try:
        verdict = judge(method, "global_legacy",
                        {"value": _fact(value)})
    except Exception:
        return None
    if not isinstance(verdict, dict) \
            or verdict.get("ok") is not True:
        return None
    raw = verdict.get("value")
    return raw if isinstance(raw, str) else None


def threshold(field: str, value: Any) -> int:
    raw = _judge("threshold", value)
    if raw is None:
        raise ValueError(f"{field} must be an int in 1..{MAX_THRESHOLD}")
    return int(raw)


def reset_timeout(value: Any) -> float:
    raw = _judge("reset_timeout", value)
    if raw is None:
        raise ValueError(
            f"reset_timeout must be in (0, {MAX_RESET_TIMEOUT:g}] seconds")
    return float(raw)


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
    from src.common import resilience_value as _rv

    return _rv.callable_or_none(value, "on_state_change")


def callable_func(value: Any) -> Callable:
    from src.common import resilience_value as _rv

    return _rv.callable_func(value, "circuit breaker call target")


def count(value: Any) -> int:
    """存量/指标计数读面清洗：垃圾/负数/bool 读 0，封顶。"""
    raw = _judge("count", value)
    return 0 if raw is None else int(raw)


def restore_count(field: str, value: Any) -> int:
    raw = _judge("restore_count", value)
    if raw is None:
        raise ValueError(f"{field} must be a non-negative int")
    return int(raw)


def epoch(field: str, value: Any) -> float:
    raw = _judge("epoch", value)
    if raw is None:
        raise ValueError(f"{field} must be a finite non-negative number")
    return float(raw)


def moment(value: Any) -> Optional[float]:
    """指标时刻读面清洗：垃圾/非有限/负数读 None。"""
    raw = _judge("moment", value)
    return None if raw is None else float(raw)


def judged_circuit_space(value: Any) -> Optional[str]:
    """Bounded single-token envelope Space; garbage reads None
    (circuit-check-b: container space repr rode IPC)."""
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_circuit_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_circuit_params(value: Any) -> Optional[dict]:
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def circuit_error_parts(error: Any) -> dict:
    """Judged error parts; neutral circuit label, nothing echoes."""
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "circuit value core refused"
    return parts


_STATE_NAMES = {
    "CircuitClosedState": "closed",
    "CircuitOpenState": "open",
    "CircuitHalfOpenState": "half_open",
    "closed": "closed",
    "open": "open",
    "half-open": "half_open",
    "half_open": "half_open",
}


def judged_state(value: Any) -> str:
    """Known breaker state or fail-closed ``open``.

    Garbage/tampered state shapes (container repr, huge text,
    unknown labels) must never read as executable or ride into
    listeners/health; unknown rejects like an open breaker.
    """
    if isinstance(value, str):
        raw = value
    else:
        raw = getattr(value, "name", None)
        if not isinstance(raw, str):
            raw = type(value).__name__
    return _STATE_NAMES.get(raw, "open")
