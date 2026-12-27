"""注册表形状判定唯一权威（registry-check-b 20261226）。

版本注册表（plugins/version_registry）与迁移注册表
（upgrade/migration_registry）共用本判定：名称/id/摘要只认有界单行
文本，版本只认 packaging 可解析文本（语义相等即重复），分数/时刻
只认有限数，旗标只认真 bool（``"false"``/容器绝不真值读），
容器绝不 repr 骑行、绝不 unhashable 崩。通用文本/旗标判定委托
upgrade_value，分数有限判定委托 money_amount，不另立副本。
坏形状读 None 由调用方按各自错误口径拒绝（ValueError /
MigrationGateError），读面垃圾行跳过 fail-closed。
"""
from __future__ import annotations

import math
from typing import Any, Optional

from packaging.version import InvalidVersion, Version

from src.common.money_amount import finite_nonnegative
from src.common.upgrade_value import judged_flag, judged_required_text

_NAME_CAP = 200
_TEXT_CAP = 2000


def registry_name_or_none(value: Any) -> Optional[str]:
    text = judged_required_text(value)
    if text is None:
        return None
    text = text.strip()
    if not text or len(text) > _NAME_CAP or "\n" in text or "\r" in text:
        return None
    return text


def registry_text_or_none(value: Any) -> Optional[str]:
    text = judged_required_text(value)
    if text is None or len(text) > _TEXT_CAP:
        return None
    return text


def registry_optional_text_or_none(value: Any) -> Optional[str]:
    """空串合法（无 forward_fix）；容器/超长读 None。"""
    if isinstance(value, str) and value == "":
        return ""
    return registry_text_or_none(value)


def version_or_none(value: Any) -> Optional[Version]:
    text = registry_name_or_none(value)
    if text is None:
        return None
    try:
        return Version(text)
    except InvalidVersion:
        return None


def version_text_or_none(value: Any) -> Optional[str]:
    return registry_name_or_none(value) if version_or_none(value) else None


def score_or_none(value: Any) -> Optional[float]:
    """None 原样合法由调用方区分；此处只判有限非负数。"""
    return finite_nonnegative(value)


def timestamp_or_none(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if math.isfinite(number) and number >= 0 else None


def flag_or_none(value: Any) -> Optional[bool]:
    """只认真 bool；"false"/1/容器读 None（调用方拒绝，不静默读假）。"""
    if value is True or value is False:
        return value
    return None


__all__ = [
    "error_code_or_none", "flag_or_none", "http_status_or_none",
    "judged_registry_method", "judged_registry_params",
    "judged_registry_space", "registry_error_parts",
    "judged_flag", "registry_name_or_none",
    "registry_optional_text_or_none", "registry_text_or_none",
    "score_or_none", "timestamp_or_none", "version_or_none",
    "version_text_or_none",
]


def error_code_or_none(value: Any) -> Optional[str]:
    """错误码只认有界单 token 文本（无空白/控制字符）。"""
    text = registry_name_or_none(value)
    if text is None or any(c.isspace() for c in text):
        return None
    return text


def http_status_or_none(value: Any) -> Optional[int]:
    """HTTP 状态只认真 int 100..599，bool/串/容器读 None。"""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 100 <= value <= 599 else None


def judged_registry_space(value: Any) -> Optional[str]:
    """registry-check-e: bounded single-token envelope Space."""
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_registry_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_registry_params(value: Any) -> Optional[dict]:
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def registry_error_parts(error: Any) -> dict:
    """Judged error parts; neutral registry label, no echo."""
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "registry field core refused"
    return parts
