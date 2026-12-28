"""合规证据形状判定唯一权威（evidence-check c 20261226）。

evidence-check 已判定证据链 source/claim 形状，evidence-check-b
已判定 HD-05 bundle 形状；残留面是合规 registry 证据
（add/review/list/report）与框架 mark-implemented 证据追加，及 GDPR/SOC2/ISO 残留面（compliance-check）：
裸串 control_ids 绝不逐字拆后误升单字控件、"false" 绝不批准
证据、容器绝不以 repr 骑行进证据/活动日志、篡改行绝不崩报告
或虚增分数。通用判定委托 memory_value，不另造第二权威。
"""
from __future__ import annotations

from typing import Any, Optional

from src.common.memory_value import (
    clean_context,
    judged_count,
    judged_enum,
    judged_flag,
    judged_id,
    judged_limit,
    judged_str_list,
    judged_text,
    judged_timestamp,
    judged_text_or_none,
)

__all__ = [
    "compliance_approved",
    "compliance_category_key",
    "compliance_erased_count",
    "compliance_risk_level",
    "exact_store_get",
    "exact_store_values",
    "compliance_count",
    "compliance_details",
    "compliance_enum_list",
    "compliance_epoch",
    "compliance_flag",
    "compliance_scale",
    "compliance_str_list",
    "compliance_text_dict",
    "compliance_control_ids",
    "compliance_enum",
    "compliance_id",
    "compliance_limit",
    "compliance_optional_text",
    "compliance_priority",
    "compliance_text",
    "valid_enum_member",
]

_PRIORITIES = ("critical", "high", "medium", "low")


def compliance_text(value: Any, what: str) -> str:
    """Required evidence/control text: true text only, else ValueError."""
    return judged_text(value, what)


def compliance_optional_text(value: Any, what: str) -> str:
    """Optional text: empty stays empty, garbage is refused."""
    if value is None or value == "":
        return ""
    text = judged_text_or_none(value)
    if text is None:
        raise ValueError(f"invalid compliance {what}")
    return text


def compliance_id(value: Any) -> Optional[str]:
    return judged_id(value)


def compliance_control_ids(value: Any) -> list:
    """Bare string is one control id; garbage entries dropped, deduped."""
    seen: list = []
    for cid in judged_str_list(value, cap=200):
        if cid not in seen:
            seen.append(cid)
    return seen


def compliance_enum(value: Any, enum_cls: Any, what: str) -> Any:
    return judged_enum(value, enum_cls, what)


def valid_enum_member(value: Any, enum_cls: Any) -> bool:
    """Tampered-row check: only a real enum member counts."""
    return isinstance(value, enum_cls)


def compliance_approved(value: Any) -> bool:
    """Only exactly True approves evidence."""
    return judged_flag(value)


def compliance_priority(value: Any) -> str:
    text = judged_text_or_none(value)
    return text if text in _PRIORITIES else "medium"


def compliance_limit(value: Any, default: int = 50) -> int:
    return judged_limit(value, default=default, cap=10000)


def compliance_flag(value: Any) -> bool:
    """Only exactly True is true ("false" never reads true)."""
    return judged_flag(value)


def compliance_count(value: Any, default: int = 0) -> int:
    """True int count clamped [0, 10_000_000]; garbage reads default."""
    return judged_count(value, default, lo=0, hi=10_000_000)


def compliance_scale(value: Any, default: int = 3) -> int:
    """1-5 likelihood/impact scale; garbage reads default."""
    return judged_count(value, default, lo=1, hi=5)


def compliance_epoch(value: Any) -> Optional[float]:
    """Finite non-negative epoch, else None (NaN/container never rides)."""
    number = judged_timestamp(value, default=-1.0)
    return number if number >= 0 else None


def compliance_str_list(value: Any) -> list:
    """Bare string is one entry, never char-split; garbage dropped."""
    return judged_str_list(value, cap=200)


def compliance_enum_list(value: Any, enum_cls: Any) -> list:
    """Bare string/enum is one member; garbage entries dropped, deduped."""
    if value is None:
        return []
    items = [value] if isinstance(value, (str, enum_cls)) else value
    if isinstance(items, (set, frozenset)):
        items = sorted(items, key=lambda v: v.value if isinstance(v, enum_cls) else str(v))
    if not isinstance(items, (list, tuple)):
        return []
    out: list = []
    for item in items[:200]:
        try:
            member = judged_enum(item, enum_cls, "enum")
        except ValueError:
            continue
        if member not in out:
            out.append(member)
    return out


def compliance_text_dict(value: Any) -> dict:
    """Only true-text key/value pairs survive; containers never ride."""
    if not isinstance(value, dict):
        return {}
    out = {}
    for key, item in list(value.items())[:200]:
        k = judged_text_or_none(key)
        v = judged_text_or_none(item)
        if k and v:
            out[k] = v
    return out


def compliance_details(value: Any) -> dict:
    """Details mapping: None reads {}, non-dict refused, secrets stripped."""
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise ValueError("invalid compliance details")
    return clean_context(value)


_RISK_LEVELS = ("low", "medium", "high")


def compliance_risk_level(value: Any) -> Optional[str]:
    """Exact risk text only; an evil-eq str never reads medium/high."""
    return value if type(value) is str and value in _RISK_LEVELS else None


def compliance_category_key(value: Any) -> Optional[str]:
    """Erasure-report category: judged id, secret-shaped never rides."""
    key = judged_id(value)
    if key is None:
        return None
    from src.common.redaction import contains_secret

    return None if contains_secret(key) else key


def compliance_erased_count(value: Any) -> int:
    """Erased item count without running evil __len__ hooks."""
    if type(value) is dict:
        return min(len(value), 10_000_000)
    if type(value) in (list, tuple, set, frozenset, str, bytes):
        return min(len(value), 10_000_000)
    return 1


def exact_store_get(store: Any, key: Any, row_cls: Any,
                    id_attr: str) -> Any:
    """Stored row only from an exact dict holding an exact row whose
    identity matches the key; evil stores/rows fabricate nothing."""
    if type(store) is not dict or type(key) is not str:
        return None
    row = dict.get(store, key)
    if type(row) is not row_cls:
        return None
    return row if getattr(row, id_attr, None) == key else None


def exact_store_values(store: Any, row_cls: Any,
                       cap: int = 10000) -> list:
    """Exact rows from an exact store, bounded; garbage rows skipped."""
    if type(store) is not dict:
        return []
    return [row for row in list(dict.values(store))[:cap]
            if type(row) is row_cls]
