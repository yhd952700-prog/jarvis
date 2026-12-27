"""知识形状判定唯一权威（knowledge-check 20261226）。

KnowledgeScope 的 include_unowned/owns_legacy/unowned_writes
``"false"`` 绝不真值读成放行无归属文档、owners 裸串绝不子串
匹配、容器 principal/space 绝不 repr 匹配、scoped id 容器
owner/space 绝不铸 repr 命名空间、命中文本容器绝不 repr 骑行、
对外 metadata 敏感键绝不骑行、S2 平台模型直构垃圾绝不照存、
mock 发送绝不假报 sent。通用旗标/文本判定委托 upgrade_value。
"""
from __future__ import annotations
from typing import Any, Optional
from src.common.upgrade_value import judged_flag, judged_required_text

__all__ = [
    "clean_metadata",
    "judged_content",
    "judged_enum",
    "judged_label",
    "judged_optional_label",
    "judged_owners",
    "judged_page",
    "judged_scope_flag",
    "judged_scope_text",
    "scope_text_or_raise",
    "judged_tags",
    "judged_text_or_empty",
    "judged_confidence",
    "judged_db_flag",
]
_SENSITIVE = {
    "token",
    "approval_id",
    "password",
    "secret",
    "api_key",
    "apikey",
    "authorization",
    "credential",
    "credentials",
    "private_key",
    "access_token",
    "refresh_token",
}


def judged_scope_flag(value: Any) -> bool:
    return judged_flag(value)


def judged_scope_text(value: Any) -> Optional[str]:
    if value is None:
        return None
    text = judged_required_text(value)
    return text.strip() if text else None


def scope_text_or_raise(value: Any, what: str) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError(f"invalid knowledge {what}")
    return value.strip()


def judged_owners(value: Any) -> Optional[tuple]:
    if value is None:
        return None
    if not isinstance(value, (tuple, list)):
        return ()
    out = []
    for item in value:
        text = judged_scope_text(item)
        if text:
            out.append(text)
    return tuple(out)


def judged_label(value: Any, what: str, cap: int = 200) -> str:
    text = judged_required_text(value)
    if text is None or len(text.strip()) > cap:
        raise ValueError(f"invalid knowledge {what}")
    return text.strip()


def judged_optional_label(value: Any, what: str, cap: int = 200) -> Optional[str]:
    if value is None:
        return None
    return judged_label(value, what, cap)


def judged_content(value: Any, cap: int = 200000) -> str:
    text = judged_required_text(value)
    if text is None or len(text) > cap:
        raise ValueError("invalid knowledge content")
    return text


def judged_enum(value: Any, enum_cls: Any, what: str) -> Any:
    if isinstance(value, enum_cls):
        return value
    if isinstance(value, str):
        try:
            return enum_cls(value.strip())
        except ValueError:
            pass
    raise ValueError(f"invalid knowledge {what}")


def judged_page(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0 or value > 100000:
        return None
    return value


def _clean(value: Any, depth: int = 0) -> Any:
    if depth > 6:
        return None
    if isinstance(value, dict):
        return {
            str(k): _clean(v, depth + 1)
            for k, v in value.items()
            if isinstance(k, str) and k.lower() not in _SENSITIVE
        }
    if isinstance(value, (list, tuple)):
        return [_clean(v, depth + 1) for v in value[:100]]
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return None


def clean_metadata(value: Any) -> dict:
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise ValueError("invalid knowledge metadata")
    return _clean(value)


def judged_text_or_empty(value: Any) -> str:
    """真文本 strip，None/垃圾读空（绝不 str() 容器骑行）。"""
    if value is None:
        return ""
    text = judged_required_text(value)
    return text.strip() if text else ""


def judged_tags(value: Any, cap: int = 50, chars: int = 64) -> list:
    """标签只认 list/tuple 真文本项，裸串/容器项丢弃，有界。"""
    if not isinstance(value, (list, tuple)):
        return []
    out = []
    for item in value:
        text = judged_text_or_empty(item)
        if text:
            out.append(text[:chars])
        if len(out) >= cap:
            break
    return out


def judged_confidence(value: Any) -> float:
    """confidence 只认真有限数（bool/NaN/inf/串拒绝），钳 0..1。"""
    import math
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("invalid knowledge confidence")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("invalid knowledge confidence")
    return max(0.0, min(number, 1.0))


def judged_db_flag(value: Any) -> bool:
    """DB 旗标只认真 True 或整数 1；"false"/"true"/2/容器 False。"""
    return value is True or (type(value) is int and value == 1)
