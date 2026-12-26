"""警告判定唯一权威（warning-check 20261226）。

系统告警的身份/分级/状态/类型/时间/标签形状只在这里判定：
大小写与空白规范化、未知分级/状态不冒充已知档、坏形状读
None 由调用方拒绝或跳行。阈值算子真值仍归 TS 核心
alert-rule.ts，投递形状仍归 delivery_value，本模块不重判。
"""
from __future__ import annotations

import math
import unicodedata
from typing import Any, Optional

_ID_MAX = 128
_LABEL_MAX = 200
_MESSAGE_MAX = 8000
_TAG_MAX = 50


def _clean_single(value: Any, limit: int) -> Optional[str]:
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > limit:
        return None
    if any(unicodedata.category(ch) in ("Cc", "Cf", "Cs") for ch in text):
        return None
    return text


def alert_id_or_none(value: Any) -> Optional[str]:
    """告警/规则 id：单行有界字符串，list/换行/空读 None。"""
    return _clean_single(value, _ID_MAX)


def label_or_none(value: Any, *, allow_empty: bool = False) -> Optional[str]:
    """名称/来源/指标/接收渠道：单行有界。"""
    if allow_empty and isinstance(value, str) and not value.strip():
        return ""
    return _clean_single(value, _LABEL_MAX)


def message_or_none(value: Any) -> Optional[str]:
    """告警正文：可多行，拒控制/格式/孤立代理，有界。"""
    if not isinstance(value, str) or len(value) > _MESSAGE_MAX:
        return None
    if any(unicodedata.category(ch) in ("Cf", "Cs")
           or (unicodedata.category(ch) == "Cc" and ch not in "\n\t")
           for ch in value):
        return None
    return value


def _enum_or_none(value: Any, enum_cls, *, by_value: bool = False):
    if isinstance(value, enum_cls):
        return value
    if not isinstance(value, str):
        return None
    text = value.strip()
    for member in enum_cls:
        if by_value and text.casefold() == str(member.value).casefold():
            return member
        if text.casefold() == member.name.casefold():
            return member
    return None


def severity_or_none(value: Any):
    from src.observability.alerts.models import AlertSeverity
    return _enum_or_none(value, AlertSeverity)


def state_or_none(value: Any):
    from src.observability.alerts.models import AlertState
    return _enum_or_none(value, AlertState)


def alert_type_or_none(value: Any):
    from src.observability.alerts.models import AlertType
    return _enum_or_none(value, AlertType, by_value=True)


def epoch_or_none(value: Any) -> Optional[float]:
    """时间戳：有限非负真数值，bool/字符串/inf 读 None。"""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if not math.isfinite(number) or number < 0:
        return None
    return number


def finite_or_none(value: Any) -> Optional[float]:
    """阈值数值：有限真数值（可负），bool/垃圾字符串读 None。"""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        # Decimal 等可转数值保留旧宽容面，字符串不认。
        if isinstance(value, str):
            return None
        try:
            number = float(value)
        except (TypeError, ValueError):
            return None
    else:
        number = float(value)
    return number if math.isfinite(number) else None


def count_or_none(value: Any, *, low: int = 1, high: int = 1000):
    """评估次数：真整数有界，bool/inf/浮点读 None。"""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if low <= value <= high else None


def tags_or_none(value: Any) -> Optional[dict]:
    """tags 必须是 str->str 有界 dict，list/非字符串值读 None。"""
    if not isinstance(value, dict) or len(value) > _TAG_MAX:
        return None
    out = {}
    for key, item in value.items():
        clean_key = _clean_single(key, _LABEL_MAX)
        if clean_key is None or not isinstance(item, str) \
                or len(item) > _LABEL_MAX:
            return None
        out[clean_key] = item
    return out


def extra_or_none(value: Any) -> Optional[dict]:
    return value if isinstance(value, dict) else None
