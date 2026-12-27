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
    "health_error_parts", "judged_health_method",
    "judged_health_params", "judged_health_space",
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
