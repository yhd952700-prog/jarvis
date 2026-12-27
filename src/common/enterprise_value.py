"""企业应用生产面判定唯一权威（hubspot-check 20261226）。

Jira/HubSpot/Zendesk 生产调用面（enterprise_apps）入参形状与
出参 JSON 安全化同走本模块；各适配器本体判定归各自权威
（HubSpot 归 crm_value），不重判。垃圾形状抛 ValueError，
调用方映射 config_error，绝不 AttributeError 崩面、绝不
str() 化 repr 身份骑行。
"""
from __future__ import annotations

import dataclasses
import datetime
import decimal
import math
import unicodedata
import uuid
from enum import Enum
from typing import Any, Optional

_MAX_DEPTH = 20
_MAX_ITEMS = 1000
_MAX_TEXT = 20000


def ent_text(value: Any, what: str, limit: int = 1000,
             required: bool = False, multiline: bool = False,
             no_space: bool = False) -> str:
    """单行有界文字：None/空在非必填读空，容器/控制字符拒绝。

    no_space（凭据/账号/键类）：内部空白与格式字符（双向控制、
    零宽）一律拒绝——此前 token="a b"/带 U+202E 照收进请求头。
    """
    if value is None:
        if required:
            raise ValueError(f"invalid enterprise {what}")
        return ""
    if not isinstance(value, str):
        raise ValueError(f"invalid enterprise {what}")
    text = value.strip()
    if required and not text:
        raise ValueError(f"invalid enterprise {what}")
    allowed = "\n\t\r" if multiline else ""
    if len(text) > limit or any(
            unicodedata.category(ch) in ("Cc", "Cs")
            and ch not in allowed for ch in text):
        raise ValueError(f"invalid enterprise {what}")
    if no_space and any(
            ch.isspace() or unicodedata.category(ch) == "Cf"
            for ch in text):
        raise ValueError(f"invalid enterprise {what}")
    return text


def ent_service(value: Any, services: tuple) -> str:
    text = ent_text(value, "service", 64, required=True,
                    no_space=True)
    if text not in services:
        raise ValueError("unsupported enterprise service")
    return text


def ent_limit(value: Any) -> int:
    """列表 limit：真整数钳 1..100，bool/字符串/容器拒绝。"""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("invalid enterprise limit")
    return max(1, min(value, 100))


def ent_allow_private(value: Any) -> bool:
    """本地放行开关只认真 True，假值字符串绝不开 SSRF 守卫。"""
    return value is True


def ent_approval_id(value: Any) -> Optional[str]:
    text = ent_text(value, "approval_id", 256, no_space=True)
    return text or None


def ent_count(value: Any) -> int:
    """列表 total/pages 清洗：真整数非负封顶，垃圾读 0 不骑行。"""
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return max(0, min(value, 10 ** 12))


def ent_cursor(value: Any) -> Optional[str]:
    """分页游标：有界无空白文字才保留，容器/垃圾读 None。"""
    try:
        text = ent_text(value, "cursor", 1024, no_space=True)
    except ValueError:
        return None
    return text or None


_CREDENTIAL_KEYS = frozenset({
    "token", "access_token", "api_key", "apikey", "password",
    "secret", "authorization", "cookie", "credential",
    "credentials", "private_key", "refresh_token",
})


def ent_error_message(value: Any) -> str:
    """上游错误消息进网关前脱敏有界：token/userinfo 不原样回显。"""
    text = value if isinstance(value, str) else ""
    from src.common.redaction import redact_text
    return redact_text(text)[:500] or "企业应用上游调用失败"


def ent_plain(value: Any, _depth: int = 0,
              _seen: Optional[set] = None) -> Any:
    """出参 JSON 安全化：dataclass/Enum/容器深转换，环读 None，
    set/bytes/非有限数/未知类型不骑行进网关 JSON。"""
    if _depth > _MAX_DEPTH:
        return None
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, Enum):
        return ent_plain(value.value, _depth + 1, _seen)
    if isinstance(value, int):
        # 巨 int 此前原样进网关 JSON，json.dumps 触 4300 位上限崩面。
        return value if abs(value) <= 10 ** 15 else None
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, str):
        return value[:_MAX_TEXT]
    if isinstance(value, (bytes, bytearray)):
        return bytes(value)[:_MAX_TEXT].decode("utf-8", "replace")
    if isinstance(value, (datetime.datetime, datetime.date,
                          datetime.time)):
        return value.isoformat()
    if isinstance(value, decimal.Decimal):
        return str(value) if value.is_finite() else None
    if isinstance(value, uuid.UUID):
        return str(value)
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        value = {f.name: getattr(value, f.name)
                 for f in dataclasses.fields(value)}
    if isinstance(value, dict):
        seen = _seen if _seen is not None else set()
        if id(value) in seen:
            return None
        seen = seen | {id(value)}
        out = {}
        for key, item in list(value.items())[:_MAX_ITEMS]:
            # 只认字符串键：nan/inf/巨 int 键此前 str() 化骑行。
            if not isinstance(key, str):
                continue
            name = key[:256]
            if name.strip().lower() in _CREDENTIAL_KEYS:
                out[name] = "[REDACTED]"
            elif name.strip().lower() in ("base_url", "url") \
                    and isinstance(item, str):
                out[name] = ent_error_message(item) \
                    if "@" in item else item[:_MAX_TEXT]
            else:
                out[name] = ent_plain(item, _depth + 1, seen)
        return out
    if isinstance(value, (list, tuple, set, frozenset)):
        seen = _seen if _seen is not None else set()
        if id(value) in seen:
            return None
        seen = seen | {id(value)}
        items = list(value)[:_MAX_ITEMS]
        if isinstance(value, (set, frozenset)):
            items.sort(key=repr)
        return [ent_plain(item, _depth + 1, seen) for item in items]
    return None
