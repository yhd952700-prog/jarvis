"""企业应用生产面判定唯一权威（hubspot-check 20261226）。

Jira/HubSpot/Zendesk 生产调用面（enterprise_apps）入参形状与
出参 JSON 安全化同走本模块；各适配器本体判定归各自权威
（HubSpot 归 crm_value），不重判。垃圾形状抛 ValueError，
调用方映射 config_error，绝不 AttributeError 崩面、绝不
str() 化 repr 身份骑行。
"""
from __future__ import annotations
from .enum_value import enum_raw_or_none

import dataclasses
import datetime
import decimal
import math
import unicodedata
import uuid
from enum import Enum
from typing import Any, Optional
from src.common.policy_value import true_bool as _true_bool
from src.common.policy_value import CONTROL_SURROGATE_CATEGORIES
ent_allow_private = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)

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
    if not type(value) is str:
        raise ValueError(f"invalid enterprise {what}")
    text = value.strip()
    if required and not text:
        raise ValueError(f"invalid enterprise {what}")
    allowed = "\n\t\r" if multiline is True else ""
    if type(limit) is not int or len(text) > limit or any(
            unicodedata.category(ch) in CONTROL_SURROGATE_CATEGORIES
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
    if type(services) not in (tuple, list, frozenset, set) \
            or text not in services:
        raise ValueError("unsupported enterprise service")
    return text


def ent_limit(value: Any) -> int:
    """列表 limit：真整数钳 1..100，bool/字符串/容器拒绝。"""
    if type(value) is not int:
        raise ValueError("invalid enterprise limit")
    return max(1, min(value, 100))


def ent_approval_id(value: Any) -> Optional[str]:
    text = ent_text(value, "approval_id", 256, no_space=True)
    return text or None


def ent_count(value: Any) -> int:
    """列表 total/pages 清洗：真整数非负封顶，垃圾读 0 不骑行。"""
    from src.common.policy_value import clamped_int
    return clamped_int(value, 0, 0, 10 ** 12)


def ent_cursor(value: Any) -> Optional[str]:
    """分页游标：有界无空白文字才保留，容器/垃圾读 None。"""
    from src.common.cursor_value import cursor_or_none
    return cursor_or_none(value, 1024)


def ent_mail_host(value: Any, required: bool = True) -> str:
    """邮箱主机形状：DNS 标签逐段合法或 IPv6 字面量。

    此前下划线/首连字符/空标签照收进 DNS 与 SSRF 守卫，
    容器 str() 化 repr 骑行。尾点 FQDN 归一去尾点。
    """
    text = ent_text(value, "mail host", 253, required=required is not False,
                    no_space=True)
    if not text:
        return ""
    if ":" in text:
        import ipaddress
        try:
            return str(ipaddress.IPv6Address(text))
        except ValueError:
            raise ValueError("invalid enterprise mail host") from None
    host = text[:-1] if text.endswith(".") else text
    labels = host.split(".")
    import re
    if not host or len(host) > 253 or any(
            not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}"
                             r"[A-Za-z0-9])?", label)
            for label in labels):
        raise ValueError("invalid enterprise mail host")
    return host


def ent_mail_username(value: Any) -> str:
    """邮箱账号：无空白/格式字符（双向、零宽）有界文字。

    此前容器 repr 与 U+202E/U+200B 照收进登录与 From 信头。
    """
    return ent_text(value, "mail username", 320, required=True,
                    no_space=True)


def ent_mail_password(value: Any) -> str:
    """邮箱密码形状：真文字非空有界，不 strip（空格可合法）。

    此前容器/空密码照进 login，TypeError 崩面不分档。
    """
    if not type(value) is str or not value or len(value) > 4096 \
            or any(unicodedata.category(ch) in CONTROL_SURROGATE_CATEGORIES
                   for ch in value):
        raise ValueError("invalid enterprise mail password")
    return value


def ent_mail_message_id(value: Any) -> str:
    """IMAP UID：ASCII 数字 1..10 位正整数，归一去前导零。

    此前带空格/阿拉伯数字/巨长串照拼进 UID 命令面。
    """
    if not type(value) is str or not value.isascii() \
            or not value.isdigit() or len(value) > 10 \
            or int(value) < 1:
        raise ValueError("invalid enterprise mail message id")
    return str(int(value))


def ent_mail_limit(value: Any, cap: int = 50) -> int:
    """邮件列表条数：真整数 >=1，上限钳 cap，负数/零拒绝。"""
    if type(value) is not int or type(cap) is not int \
            or value < 1:
        raise ValueError("invalid enterprise mail limit")
    return min(value, cap)


def ent_mail_flag(value: Any) -> bool:
    """use_ssl 只认真 bool：\"false\"/1 此前真值读开 SSL。"""
    if not type(value) is bool:
        raise ValueError("invalid enterprise mail flag")
    return value


_CREDENTIAL_KEYS = frozenset({
    "token", "access_token", "api_key", "apikey", "password",
    "secret", "authorization", "cookie", "credential",
    "credentials", "private_key", "refresh_token",
})


def ent_error_message(value: Any) -> str:
    """上游错误消息进网关前脱敏有界：token/userinfo 不原样回显。"""
    text = value if type(value) is str else ""
    from src.common.redaction import redact_text
    return redact_text(text)[:500] or "企业应用上游调用失败"


def ent_plain(value: Any, _depth: int = 0,
              _seen: Optional[set] = None) -> Any:
    """出参 JSON 安全化：dataclass/Enum/容器深转换，环读 None，
    set/bytes/非有限数/未知类型不骑行进网关 JSON。"""
    if _depth > _MAX_DEPTH:
        return None
    if value is None or type(value) is bool:
        return value
    if isinstance(value, Enum):
        return ent_plain(enum_raw_or_none(value), _depth + 1, _seen)
    if type(value) is int:
        # 巨 int 此前原样进网关 JSON，json.dumps 触 4300 位上限崩面。
        return value if abs(value) <= 10 ** 15 else None
    if type(value) is float:
        return value if math.isfinite(value) else None
    if type(value) is str:
        return value[:_MAX_TEXT]
    if type(value) in (bytes, bytearray):
        return bytes(value)[:_MAX_TEXT].decode("utf-8", "replace")
    if type(value) in (datetime.datetime, datetime.date,
                       datetime.time):
        try:
            return value.isoformat()
        except Exception:
            return None  # broken tzinfo hooks read garbage (a27)
    if type(value) is decimal.Decimal:
        return str(value) if value.is_finite() else None
    if type(value) is uuid.UUID:
        return str(value)
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        value = {f.name: getattr(value, f.name)
                 for f in dataclasses.fields(value)}
    if type(value) is dict:
        seen = _seen if _seen is not None else set()
        if id(value) in seen:
            return None
        seen = seen | {id(value)}
        out = {}
        for key, item in list(value.items())[:_MAX_ITEMS]:
            # 只认字符串键：nan/inf/巨 int 键此前 str() 化骑行。
            if type(key) is not str:
                continue
            name = key[:256]
            if name.strip().lower() in _CREDENTIAL_KEYS:
                out[name] = "[REDACTED]"
            elif name.strip().lower() in ("base_url", "url") \
                    and type(item) is str:
                out[name] = ent_error_message(item) \
                    if "@" in item else item[:_MAX_TEXT]
            else:
                out[name] = ent_plain(item, _depth + 1, seen)
        return out
    if type(value) in (list, tuple, set, frozenset):
        seen = _seen if _seen is not None else set()
        if id(value) in seen:
            return None
        seen = seen | {id(value)}
        items = list(value)[:_MAX_ITEMS]
        if type(value) in (set, frozenset):
            def _sort_key(item):
                try:
                    return (type(item).__name__, repr(item))
                except Exception:
                    return (type(item).__name__, "")
            items.sort(key=_sort_key)
        return [ent_plain(item, _depth + 1, seen) for item in items]
    return None
