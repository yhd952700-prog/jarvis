"""健康形状判定唯一权威（health-check 2026-12-27）。

探针实证的残留缺陷：双引擎健康契约（health judgement /
life health remind）envelope/build/unwrap/transport/sidecar
把容器 space/method/params 的 repr（含 secret）写进 IPC
信封，天文长度照收；unhashable method、裸串 params、
非映射 response/sidecar outcome 直接崩；容器 error
name/message repr 与 transport/sidecar 异常原文回吐；
secret 键 params 原样进请求与拒绝记录。

本模块只判形状，委托 failure_value 既有唯一权威，不另立
副本：垃圾 fail-closed 读 global_legacy/中性文案，绝不把
容器 repr 写进 IPC/审计/前端。健康判定语义仍归 TS 核心。
"""
from __future__ import annotations

from typing import Any, Optional

__all__ = [
    "health_error_parts", "judged_cache_moment", "judged_cache_status",
    "judged_disk_usage", "judged_gateway_port", "judged_health_counter",
    "judged_health_method", "judged_health_params", "judged_health_space",
    "judged_percent_or_unavailable", "judged_uptime_seconds",
]


def judged_health_space(value: Any) -> Optional[str]:
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_health_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_health_params(value: Any) -> Optional[dict]:
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def health_error_parts(error: Any, fallback: str) -> dict:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = fallback
    return parts


# ── health-check-b: persistence counters + host measurements ──

def judged_health_counter(value: Any) -> Optional[int]:
    """True int counter (negative = documented rollback, clamped by
    caller) or None for garbage. Bool/str/float/container/None are
    never coerced -- a str HWM must not fake a verdict."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value


def judged_percent_or_unavailable(value: Any) -> float:
    """0-100 finite percent rounded to 1dp, else -1.0 unavailable."""
    import math
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return -1.0
    number = float(value)
    if not math.isfinite(number) or not 0.0 <= number <= 100.0:
        return -1.0
    return round(number, 1)


def judged_disk_usage(usage: Any) -> tuple:
    """(used_percent, free_gb) from a disk_usage-shaped object, else
    (-1.0, -1.0). Garbage/negative/used>total never fabricate."""
    import math
    parts = []
    for attr in ("total", "used", "free"):
        value = getattr(usage, attr, None)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return -1.0, -1.0
        number = float(value)
        if not math.isfinite(number) or number < 0:
            return -1.0, -1.0
        parts.append(number)
    total, used, free = parts
    if total <= 0 or used > total:
        return -1.0, -1.0
    return round(100.0 * used / total, 1), round(free / (1024 ** 3), 2)


def judged_gateway_port(raw: Any) -> Optional[int]:
    """ASCII-digit port 1-65535 from bounded text, else None.
    Unicode digits int() would accept are not a port file."""
    if not isinstance(raw, str):
        return None
    text = raw.strip()
    if not text or len(text) > 5 or not text.isascii() \
            or not text.isdigit():
        return None
    port = int(text)
    return port if 1 <= port <= 65535 else None


def judged_cache_status(value: Any) -> str:
    return value if value in ("ok", "degraded") else "degraded"


def judged_cache_moment(value: Any) -> Optional[float]:
    import math
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def judged_uptime_seconds(start: Any, now: Any) -> float:
    start_j = judged_cache_moment(start)
    now_j = judged_cache_moment(now)
    if start_j is None or now_j is None or now_j < start_j:
        return 0.0
    return round(now_j - start_j, 1)
