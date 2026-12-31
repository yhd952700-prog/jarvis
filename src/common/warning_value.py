"""警告判定（warning-check 20261226；dual336 A）。

分级/状态/类型枚举、epoch、有限阈值数、评估次数判定归
TS 核心 ``warning.value``
（sidecar/src/warning-value-judgement.ts），本模块只留探针
（kind + float() repr / 整数字符串、封顶枚举标签串；告警
原文/id/标签/tags 不跨 IPC）。身份/正文/标签文本塑形因此
留本地。核心不可用 fail-closed 读 None，调用方拒绝或跳行。
阈值算子真值仍归 TS 核心 alert-rule.ts，投递形状仍归
delivery_value，本模块不重判。
"""
from __future__ import annotations

from decimal import Decimal
from fractions import Fraction

import math
import unicodedata
from typing import Any, Optional
from src.common.policy_value import CONTROL_FORMAT_SURROGATE_CATEGORIES
from src.common.policy_value import FORMAT_SURROGATE_CATEGORIES

_ID_MAX = 128
_LABEL_MAX = 200
_MESSAGE_MAX = 8000
_TAG_MAX = 50


def _clean_single(value: Any, limit: int) -> Optional[str]:
    if type(value) is not str:
        return None
    text = value.strip()
    if not text or len(text) > limit:
        return None
    if any(unicodedata.category(ch) in CONTROL_FORMAT_SURROGATE_CATEGORIES for ch in text):
        return None
    return text


def alert_id_or_none(value: Any) -> Optional[str]:
    """告警/规则 id：单行有界字符串，list/换行/空读 None。"""
    return _clean_single(value, _ID_MAX)


def label_or_none(value: Any, *, allow_empty: bool = False) -> Optional[str]:
    """名称/来源/指标/接收渠道：单行有界。"""
    if allow_empty is True and type(value) is str and not value.strip():
        return ""
    return _clean_single(value, _LABEL_MAX)


def message_or_none(value: Any) -> Optional[str]:
    """告警正文：可多行，拒控制/格式/孤立代理，有界。"""
    if type(value) is not str or len(value) > _MESSAGE_MAX:
        return None
    if any(unicodedata.category(ch) in FORMAT_SURROGATE_CATEGORIES
           or (unicodedata.category(ch) == "Cc" and ch not in "\n\t")
           for ch in value):
        return None
    return value


def _judge(method: str, params: dict):
    from src.dual_engine.warning_value_judgement import judge

    try:
        verdict = judge(method, "global_legacy", params)
    except Exception:
        return None
    return verdict if isinstance(verdict, dict) else None


def _enum_or_none(value: Any, enum_cls, method: str):
    if isinstance(value, enum_cls):
        return value
    label = value if isinstance(value, str) \
        and len(value) <= 64 else None
    verdict = _judge(method, {"name": label})
    raw = verdict.get("name") if verdict else None
    return enum_cls.__members__.get(raw) \
        if isinstance(raw, str) else None


def severity_or_none(value: Any):
    from src.observability.alerts.models import AlertSeverity
    return _enum_or_none(value, AlertSeverity, "severity")


def state_or_none(value: Any):
    from src.observability.alerts.models import AlertState
    return _enum_or_none(value, AlertState, "state")


def alert_type_or_none(value: Any):
    from src.observability.alerts.models import AlertType
    return _enum_or_none(value, AlertType, "type")


def _fact(value: Any):
    """Probe: kind + float() repr string; verdict in TS."""
    if value is None:
        return {"kind": "none", "value": None}
    if isinstance(value, bool):
        return {"kind": "bool_true" if value else "bool_false",
                "value": None}
    if isinstance(value, str):
        return {"kind": "str", "value": None}
    if type(value) not in (int, float, Decimal, Fraction):
        return {"kind": "invalid", "value": None}
    try:
        return {"kind": "value", "value": repr(float(value))}
    except (TypeError, ValueError, OverflowError):
        return {"kind": "invalid", "value": None}


def _number(method: str, value: Any) -> Optional[float]:
    verdict = _judge(method, {"value": _fact(value)})
    raw = verdict.get("value") if verdict else None
    if isinstance(raw, str):
        try:
            return float(raw)
        except ValueError:
            pass
    return None


def epoch_or_none(value: Any) -> Optional[float]:
    """时间戳：有限非负真数值，bool/字符串/inf 读 None。

    判定归 TS warning.value，核心不可用读 None。
    """
    # 探针只送 int/float 本体事实，Decimal 等旧面同样拒绝。
    if not isinstance(value, (int, float)):
        value = None
    return _number("epoch", value)


def finite_or_none(value: Any) -> Optional[float]:
    """阈值数值：有限真数值（可负），垃圾字符串读 None。

    Decimal 等可转数值保留旧宽容面，bool 保留旧 float()
    读法（True=1.0）；判定归 TS，核心不可用读 None。
    """
    return _number("finite", value)


def _bound_fact(value: Any, rounding) -> str:
    """Probe: integer bound string; junk reads invalid in TS."""
    if isinstance(value, bool):
        return str(int(value))
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float) and math.isfinite(value):
        return str(rounding(value))
    return "invalid"


def count_or_none(value: Any, *, low: int = 1, high: int = 1000):
    """评估次数：真整数有界，bool/inf/浮点读 None。

    判定归 TS warning.value，核心不可用读 None。
    """
    fact = {"kind": "int", "value": str(value)} \
        if isinstance(value, int) \
        and not isinstance(value, bool) \
        else {"kind": "other", "value": None}
    verdict = _judge("count", {
        "value": fact,
        "low": _bound_fact(low, math.ceil),
        "high": _bound_fact(high, math.floor)})
    raw = verdict.get("value") if verdict else None
    if isinstance(raw, str):
        try:
            return int(raw)
        except ValueError:
            pass
    return None


def tags_or_none(value: Any) -> Optional[dict]:
    """tags 必须是 str->str 有界 dict，list/非字符串值读 None。"""
    if not isinstance(value, dict) or dict.__len__(value) > _TAG_MAX:
        return None
    out = {}
    for key, item in dict.items(value):
        clean_key = _clean_single(key, _LABEL_MAX)
        if clean_key is None or not isinstance(item, str) \
                or len(item) > _LABEL_MAX:
            return None
        out[clean_key] = item
    return out


def extra_or_none(value: Any) -> Optional[dict]:
    return value if isinstance(value, dict) else None
