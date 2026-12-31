"""PagerDuty 面判定唯一权威（pagerduty-check 20261228）。

事件/服务/升级策略/排班/值班/用户/团队/备注/webhook 的写面
形状与读面解析同走本模块。通用布尔/日期/Retry-After 判定
委托 crm_value、secret 形委托 distill_value、影子折叠委托
principal_names、凭据形状委托 integration_value，不另立副本。
PagerDuty 是 SaaS，只认官方 https 主机，凭据绝不发任意主机。
垃圾写形状抛 ValueError 零调用拒绝；读面垃圾清洗读空/跳过
坏行，绝不崩整表、绝不 repr 身份骑行、假值字符串绝不读真、
裸字符串列表绝不逐字拆、空应答绝不假连接。
"""
from __future__ import annotations

import json
import re
import unicodedata
from enum import Enum
from typing import Any, Optional
from urllib.parse import parse_qsl, urlsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from src.common.catalog_value import squashed_key
from src.common.crm_value import (
    crm_bool_or_raise, crm_date_or_raise, crm_limit_or_raise,
    crm_offset_or_raise, crm_retry_after,
)
from src.common.distill_value import secret_shaped
from src.common.integration_value import credential_or_none
from src.common.principal_names import shadow_fold_text

__all__ = [
    "crm_bool_or_raise", "crm_date_or_raise", "crm_limit_or_raise",
    "crm_offset_or_raise", "crm_retry_after",
    "pagerduty_assignments_or_raise", "pagerduty_base_url_or_raise",
    "pagerduty_bool_value", "pagerduty_choice_or_raise",
    "pagerduty_choice_value", "pagerduty_count_value",
    "pagerduty_dict_or_raise", "pagerduty_dict_value",
    "pagerduty_email_or_raise", "pagerduty_events_or_raise",
    "pagerduty_extra_clean",
    "pagerduty_id_list_or_raise", "pagerduty_id_or_raise",
    "pagerduty_id_value", "pagerduty_kwargs_or_raise",
    "pagerduty_list_or_raise", "pagerduty_num_loops_or_raise",
    "pagerduty_optional_id_or_raise",
    "pagerduty_optional_text_or_raise", "pagerduty_page_value",
    "pagerduty_ref_list_or_raise", "pagerduty_rows",
    "pagerduty_strict_json", "pagerduty_string_list_or_raise",
    "pagerduty_text_or_raise", "pagerduty_text_value",
    "pagerduty_timezone_or_raise", "pagerduty_token_value",
    "pagerduty_url_or_raise", "pagerduty_url_value",
]

PAGERDUTY_BASE_URL = "https://api.pagerduty.com"
_HOSTS = frozenset({"api.pagerduty.com", "api.eu.pagerduty.com"})
_MAX_ROWS = 1000
_MAX_ITEMS = 200
_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")
_KWARG_KEY = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
_EMAIL = re.compile(
    r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@"
    r"[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?"
    r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)+$")
_EVENT = re.compile(r"^[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)+$")
_AUTH_SQUASHED = frozenset({
    "key", "token", "apikey", "accesstoken", "privatetoken",
    "secret", "password", "authorization", "webhooksecret",
    "clientsecret", "refreshtoken", "idtoken", "csrftoken",
    "cookie", "jwt", "xapikey", "auth", "credentials",
    "credential", "tokens", "authentication", "sessionid",
    "sessioncookie", "routingkey", "integrationkey",
})
_URL_SQUASHED = frozenset({
    "self", "htmlurl", "avatarurl", "url",
})
_CRED_QUERY = frozenset({
    "privatetoken", "accesstoken", "token", "apikey",
    "clientsecret", "password", "authorization", "routingkey",
})


def _clean(value: Any, limit: int,
           multiline: bool = False) -> Optional[str]:
    if type(value) is not str:
        return None
    text = value.strip()
    if not text or len(text) > limit:
        return None
    allowed = "\n\t\r" if multiline else ""
    if any(unicodedata.category(ch) in ("Cc", "Cs", "Cf", "Co", "Cn")
           and ch not in allowed for ch in text):
        return None
    if secret_shaped(text):
        return None
    return text


def pagerduty_base_url_or_raise(value: Any) -> str:
    """API base：只认 PagerDuty 官方 https，凭据不发任意主机。

    空串读官方默认。探针：evil/http/metadata 主机此前照收，
    Authorization 照发。
    """
    if value is None or (type(value) is str and not value.strip()):
        return PAGERDUTY_BASE_URL
    text = _clean(value, 2048)
    if text is None or any(ch.isspace() for ch in text):
        raise ValueError("invalid pagerduty base_url")
    try:
        parts = urlsplit(text)
        port = parts.port
    except ValueError:
        raise ValueError("invalid pagerduty base_url") from None
    if parts.scheme != "https" or parts.hostname not in _HOSTS \
            or parts.username or parts.password \
            or port not in (None, 443) \
            or parts.path not in ("", "/") \
            or parts.query or parts.fragment:
        raise ValueError("invalid pagerduty base_url")
    return f"https://{parts.hostname}"


def pagerduty_text_or_raise(value: Any, what: str, limit: int = 255,
                            multiline: bool = False) -> str:
    text = _clean(value, limit, multiline)
    if text is None:
        raise ValueError(f"invalid pagerduty {what}")
    return text


def pagerduty_optional_text_or_raise(value: Any, what: str,
                                     limit: int = 100000,
                                     multiline: bool = True) -> str:
    if value is None or (type(value) is str and not value.strip()):
        return ""
    return pagerduty_text_or_raise(value, what, limit, multiline)


def pagerduty_text_value(value: Any, limit: int = 100000) -> str:
    """读面文字：非文字/控制/secret 读空，绝不 repr 骑行。"""
    if type(value) is int:
        return str(value) if abs(value) <= 10 ** 15 else ""
    if type(value) is not str:
        return ""
    text = value.strip()
    if len(text) > limit:
        text = text[:limit]
    if any(unicodedata.category(ch) in ("Cc", "Cs", "Cf", "Co", "Cn")
           and ch not in "\n\t\r" for ch in text):
        return ""
    if secret_shaped(text):
        return ""
    return text


def pagerduty_choice_or_raise(value: Any, choices: Any,
                              what: str) -> str:
    """枚举/裸字符串同判，垃圾拒绝（此前裸字符串 .value 崩）。"""
    if isinstance(value, Enum):
        value = value.value
    if type(value) is not str or value not in choices:
        raise ValueError(f"invalid pagerduty {what}")
    return value


def pagerduty_choice_value(value: Any, choices: Any,
                           default: str) -> str:
    """读面枚举：影子拼写读真词，垃圾读默认，绝不崩整表。"""
    text = pagerduty_text_value(value, 64)
    if not text:
        return default
    folded = shadow_fold_text(text).strip()
    return folded if folded in choices else default


def pagerduty_id_or_raise(value: Any, what: str = "id") -> str:
    if type(value) is int:
        if not 1 <= value <= 10 ** 15:
            raise ValueError(f"invalid pagerduty {what}")
        return str(value)
    text = _clean(value, 64)
    if text is None or not _ID.match(text):
        raise ValueError(f"invalid pagerduty {what}")
    return text


def pagerduty_optional_id_or_raise(value: Any,
                                   what: str = "id") -> str:
    if value is None or (type(value) is str and not value.strip()):
        return ""
    return pagerduty_id_or_raise(value, what)


def pagerduty_id_value(value: Any) -> str:
    try:
        return pagerduty_id_or_raise(value)
    except ValueError:
        return ""


def pagerduty_count_value(value: Any) -> int:
    """读面计数：bool/负数/巨数/影子数字读 0。"""
    if type(value) is int:
        return value if 0 <= value <= 10 ** 15 else 0
    if type(value) is str and re.fullmatch(
            r"0|[1-9][0-9]{0,15}", value):
        parsed = int(value)
        return parsed if parsed <= 10 ** 15 else 0
    return 0


def pagerduty_bool_value(value: Any) -> bool:
    """读面布尔：只认真 True，\"false\" 绝不读真。"""
    return value is True


def pagerduty_email_or_raise(value: Any, what: str = "from_email",
                             required: bool = True) -> str:
    """From 头邮箱：CRLF 注入此前照进请求头。"""
    if value is None or (type(value) is str and not value.strip()):
        if required:
            raise ValueError(f"invalid pagerduty {what}")
        return ""
    text = _clean(value, 254)
    if text is None or not _EMAIL.match(text) \
            or secret_shaped(text):
        raise ValueError(f"invalid pagerduty {what}")
    return text


def pagerduty_timezone_or_raise(value: Any) -> str:
    text = _clean(value, 64)
    if text is None:
        raise ValueError("invalid pagerduty time_zone")
    try:
        ZoneInfo(text)
    except (ZoneInfoNotFoundError, ValueError, KeyError):
        raise ValueError("invalid pagerduty time_zone") from None
    return text


def pagerduty_num_loops_or_raise(value: Any) -> int:
    if type(value) is not int or not 0 <= value <= 100:
        raise ValueError("invalid pagerduty num_loops")
    return value


def pagerduty_string_list_or_raise(value: Any, what: str,
                                   choices: Any = None,
                                   pattern: Any = None) -> list:
    """字符串列表：裸字符串是一个值，绝不逐字拆。"""
    if value is None:
        return []
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple) \
            or not 1 <= len(value) <= _MAX_ITEMS:
        raise ValueError(f"invalid pagerduty {what}")
    out, seen = [], set()
    for item in value:
        if choices is not None:
            text = pagerduty_choice_or_raise(item, choices, what)
        else:
            text = pagerduty_text_or_raise(item, what, 255)
            if pattern is not None and not pattern.match(text):
                raise ValueError(f"invalid pagerduty {what}")
        folded = shadow_fold_text(text)
        if folded not in seen:
            seen.add(folded)
            out.append(text)
    return out


def pagerduty_id_list_or_raise(value: Any, what: str) -> list:
    if value is None:
        return []
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple) \
            or not 1 <= len(value) <= _MAX_ITEMS:
        raise ValueError(f"invalid pagerduty {what}")
    out = []
    for item in value:
        ident = pagerduty_id_or_raise(item, what)
        if ident not in out:
            out.append(ident)
    return out


def _judged_json(value: Any, what: str, depth: int = 0) -> Any:
    """有界有限 JSON 副本：secret 键/值、影子重复键拒绝。"""
    if depth > 16:
        raise ValueError(f"invalid pagerduty {what}")
    if type(value) is dict:
        if len(value) > _MAX_ROWS:
            raise ValueError(f"invalid pagerduty {what}")
        out, seen = {}, set()
        for key, item in value.items():
            if type(key) is not str or not key \
                    or len(key) > 255 \
                    or squashed_key(key) in _AUTH_SQUASHED \
                    or squashed_key(key).endswith(
                        ("token", "secret")):
                raise ValueError(f"invalid pagerduty {what}")
            folded = unicodedata.normalize("NFKC", key)
            if folded in seen:
                raise ValueError(f"invalid pagerduty {what}")
            seen.add(folded)
            out[key] = _judged_json(item, what, depth + 1)
        return out
    if type(value) in (list, tuple):
        if len(value) > _MAX_ROWS:
            raise ValueError(f"invalid pagerduty {what}")
        return [_judged_json(item, what, depth + 1)
                for item in value]
    if type(value) is str:
        if len(value) > 100000 or secret_shaped(value) or any(
                unicodedata.category(ch)
                in ("Cc", "Cs", "Cf", "Co", "Cn")
                and ch not in "\n\t\r" for ch in value):
            raise ValueError(f"invalid pagerduty {what}")
        return value
    if type(value) is bool or value is None:
        return value
    if type(value) is int:
        if abs(value) > 10 ** 15:
            raise ValueError(f"invalid pagerduty {what}")
        return value
    if type(value) is float:
        if value != value or abs(value) > 10 ** 15:
            raise ValueError(f"invalid pagerduty {what}")
        return value + 0.0
    raise ValueError(f"invalid pagerduty {what}")


def pagerduty_dict_or_raise(value: Any, what: str) -> dict:
    if value is None:
        return {}
    if type(value) is not dict or not value:
        raise ValueError(f"invalid pagerduty {what}")
    return _judged_json(value, what)


def pagerduty_list_or_raise(value: Any, what: str) -> list:
    """dict 行列表（规则/层/团队引用）：裸 dict/字符串拒绝。"""
    if value is None:
        return []
    if type(value) not in (list, tuple) \
            or not 1 <= len(value) <= _MAX_ITEMS:
        raise ValueError(f"invalid pagerduty {what}")
    out = []
    for item in value:
        if type(item) is not dict or not item:
            raise ValueError(f"invalid pagerduty {what}")
        out.append(_judged_json(item, what))
    return out


def pagerduty_assignments_or_raise(value: Any) -> list:
    """assignments：[{assignee:{id,type}}] 形状，垃圾零发送。"""
    rows = pagerduty_list_or_raise(value, "assignments")
    for row in rows:
        assignee = row.get("assignee")
        if type(assignee) is not dict:
            raise ValueError("invalid pagerduty assignments")
        pagerduty_id_or_raise(assignee.get("id"), "assignments")
    return rows


def pagerduty_ref_list_or_raise(value: Any, what: str) -> list:
    """[{id,type}] 引用列表（teams 等）。"""
    rows = pagerduty_list_or_raise(value, what)
    for row in rows:
        pagerduty_id_or_raise(row.get("id"), what)
    return rows


def pagerduty_kwargs_or_raise(named: Any, kwargs: Any) -> dict:
    """额外载荷：不得覆盖具名字段（影子拼写同判），
    approval_id 不进载荷，值须有界有限 JSON。"""
    if type(kwargs) is not dict:
        raise ValueError("invalid pagerduty kwargs")
    extra = {k: v for k, v in kwargs.items() if k != "approval_id"}
    named_squashed = {squashed_key(k) for k in named
                      if type(k) is str}
    if len(extra) > _MAX_ITEMS:
        raise ValueError("invalid pagerduty kwargs")
    for key in extra:
        if type(key) is not str or not _KWARG_KEY.match(key) \
                or secret_shaped(key) \
                or squashed_key(key) in named_squashed \
                or squashed_key(key) in ("approvalid", "id", "type"):
            raise ValueError("invalid pagerduty kwargs")
    return _judged_json(extra, "kwargs") if extra else {}


def pagerduty_url_or_raise(value: Any, what: str) -> str:
    """webhook endpoint：只认 https 公网形，无凭据/secret。"""
    text = _clean(value, 2048)
    if text is None or any(ch.isspace() for ch in text):
        raise ValueError(f"invalid pagerduty {what}")
    try:
        parts = urlsplit(text)
        port = parts.port
    except ValueError:
        raise ValueError(f"invalid pagerduty {what}") from None
    host = parts.hostname or ""
    if parts.scheme != "https" or not host \
            or parts.username or parts.password \
            or port not in (None, 443) or parts.fragment \
            or "%" in host or "_" in host \
            or host in ("localhost",) \
            or host.endswith((".local", ".internal", ".lan")) \
            or re.fullmatch(r"[0-9.]+", host) \
            or ":" in host \
            or any(not label or label.startswith("-")
                   or label.endswith("-")
                   for label in host.split(".")) \
            or any(squashed_key(key) in _CRED_QUERY
                   for key, _ in parse_qsl(
                       parts.query, keep_blank_values=True)):
        raise ValueError(f"invalid pagerduty {what}")
    return text


def pagerduty_url_value(value: Any) -> str:
    """读面 URL：https 无 userinfo/凭据查询，javascript: 读空。"""
    text = pagerduty_text_value(value, 2048)
    if not text or " " in text:
        return ""
    try:
        parts = urlsplit(text)
    except ValueError:
        return ""
    if parts.scheme != "https" or not parts.hostname \
            or parts.username or parts.password \
            or "%" in parts.hostname:
        return ""
    if any(squashed_key(key) in _CRED_QUERY
           for key, _ in parse_qsl(parts.query,
                                   keep_blank_values=True)):
        return ""
    return text


def pagerduty_rows(result: Any, key: str) -> list:
    """应答行表：坏行跳过不崩整表，有界收集。"""
    if type(result) is not dict:
        return []
    rows = result.get(key)
    if type(rows) is not list:
        return []
    out = []
    for row in rows[:100_000]:
        if type(row) is dict:
            out.append(row)
            if len(out) >= _MAX_ROWS:
                break
    return out


def pagerduty_dict_value(result: Any, key: str) -> dict:
    if type(result) is not dict:
        return {}
    data = result.get(key)
    return data if type(data) is dict else {}


def pagerduty_page_value(result: Any) -> dict:
    """分页读面：limit/offset/total 垃圾读 0，more 只认真 True。"""
    if type(result) is not dict:
        result = {}
    return {
        "limit": pagerduty_count_value(result.get("limit")),
        "offset": pagerduty_count_value(result.get("offset")),
        "total": pagerduty_count_value(result.get("total")),
        "more": result.get("more") is True,
    }


def _extra_walk(value: Any, depth: int = 0) -> Any:
    if depth > 16:
        return None
    if type(value) is dict:
        out, seen = {}, set()
        for key, item in list(value.items())[:_MAX_ROWS]:
            if type(key) is not str:
                continue
            squashed = squashed_key(key)
            if squashed in _AUTH_SQUASHED or squashed.endswith(
                    ("token", "secret")):
                continue
            folded = unicodedata.normalize("NFKC", key)
            if folded in seen:
                continue
            seen.add(folded)
            if squashed in _URL_SQUASHED:
                out[key] = pagerduty_url_value(item)
            else:
                out[key] = _extra_walk(item, depth + 1)
        return out
    if type(value) is list:
        return [_extra_walk(item, depth + 1)
                for item in value[:_MAX_ROWS]]
    if type(value) is str:
        text = pagerduty_text_value(value, 100000)
        if re.match(r"(?i)(javascript|data|file|vbscript):", text):
            return ""
        return text
    if type(value) is bool or value is None:
        return value
    if type(value) is int:
        return value if abs(value) <= 10 ** 15 else 0
    if type(value) is float:
        return value + 0.0 if value == value \
            and abs(value) <= 10 ** 15 else 0.0
    return None


def pagerduty_extra_clean(data: Any) -> dict:
    """extra 读面：有界副本，secret/凭据键丢弃，嵌套 URL 清洗。

    此前 extra=data 原对象别名，api_key 照骑且改判定即改原行。
    """
    if type(data) is not dict:
        return {}
    cleaned = _extra_walk(data)
    return cleaned if type(cleaned) is dict else {}


def pagerduty_strict_json(body: bytes) -> Any:
    """应答 JSON：重复键/影子重复键/NaN/Infinity 拒绝。"""
    def _no_dupes(pairs: list) -> dict:
        out, seen = {}, set()
        for key, item in pairs:
            folded = unicodedata.normalize("NFKC", key)
            if key in out or folded in seen:
                raise ValueError("duplicate json key")
            seen.add(folded)
            out[key] = item
        return out

    def _no_const(name: str) -> Any:
        raise ValueError(f"invalid json constant {name}")

    if type(body) is not bytes:
        raise ValueError("json body must be bytes")
    try:
        return json.loads(body.decode("utf-8"),
                          object_pairs_hook=_no_dupes,
                          parse_constant=_no_const)
    except RecursionError:
        raise ValueError("json nesting too deep") from None


def pagerduty_token_value(token: Any) -> str:
    """凭据发送前复判：篡改/不可见读空，调用方零发送。"""
    judged = credential_or_none(token)
    return judged or ""


def pagerduty_events_or_raise(value: Any) -> list:
    """webhook 事件名：incident.triggered 形，裸字符串一个值。"""
    return pagerduty_string_list_or_raise(
        value, "events", pattern=_EVENT)
