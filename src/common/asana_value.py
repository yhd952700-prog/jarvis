"""Asana 面判定唯一权威（asana-check 20261226）。

task/project/section/workspace/team/user/attachment/story/tag
的写面形状与读面解析同走本模块。通用布尔/计数/日期/深拷贝
判定委托 crm_value 既有权威，不重判；路径段转义归
path_quote，配置形状归 integration_value。垃圾写形状抛
ValueError，零调用拒绝；读面垃圾清洗读空/跳过坏行，绝不
崩整表、绝不 repr 身份骑行、假值字符串绝不读真、kwargs
绝不覆盖具名字段、approval_id 绝不进载荷。
"""
from __future__ import annotations

from src.common.policy_value import HTTP_SCHEMES, CONTROL_FORMAT_SURROGATE_CATEGORIES

from src.common.crm_value import bool_or_default as _bool_or_default
from src.common.crm_value import dict_copy_value as _dict_copy_value

import json
import unicodedata
from datetime import date, datetime
from typing import Any, Optional
from urllib.parse import urlsplit

from src.common.crm_value import (
    crm_bool_or_raise, crm_deep_copy, crm_int_value,
    crm_limit_or_raise, crm_text_value,
)
from src.common.crm_value import (
    cleaned_text_or_raise,
)

__all__ = [
    "crm_bool_or_raise", "crm_deep_copy", "crm_int_value",
    "crm_limit_or_raise", "crm_text_value",
    "asana_bool_value", "asana_data_dict", "asana_data_rows",
    "asana_date_or_raise", "asana_date_value",
    "asana_datetime_or_raise", "asana_dict_rows",
    "asana_dict_value", "asana_gid_list_or_raise",
    "asana_gid_or_raise", "asana_gid_value",
    "asana_kwargs_or_raise", "asana_opt_fields_or_raise",
    "asana_optional_gid", "asana_optional_text",
    "asana_string_list_value", "asana_text_or_raise",
    "asana_text_value", "asana_url_value",
]

_MAX_ITEMS = 100


def _clean(value: Any, limit: int,
           multiline: bool = False) -> Optional[str]:
    if type(limit) is not int:
        return None
    if not type(value) is str:
        return None
    text = value.strip()
    if not text or len(text) > limit:
        return None
    allowed = "\n\t\r" if multiline is True else ""
    if any(unicodedata.category(ch) in CONTROL_FORMAT_SURROGATE_CATEGORIES
           and ch not in allowed for ch in text):
        return None
    return text


def asana_text_or_raise(value: Any, what: str, limit: int = 255,
                        multiline: bool = False) -> str:
    return cleaned_text_or_raise(_clean(value, limit, multiline), "asana", what)


def asana_optional_text(value: Any, what: str, limit: int = 255,
                        multiline: bool = False) -> str:
    if value is None or (type(value) is str and value == ""):
        return ""
    return asana_text_or_raise(value, what, limit, multiline)


def asana_text_value(value: Any, limit: int = 10000) -> str:
    """读面文字：非文字/控制字符读空，绝不 repr 骑行。"""
    if type(limit) is not int:
        return ""
    if not type(value) is str:
        return ""
    text = value.strip()
    if len(text) > limit:
        text = text[:limit]
    if any(unicodedata.category(ch) in CONTROL_FORMAT_SURROGATE_CATEGORIES
           and ch not in "\n\t\r" for ch in text):
        return ""
    return text


def asana_gid_or_raise(value: Any, what: str = "gid") -> str:
    """资源 gid（"me" 形亦可）：拒容器/空白/斜杠（此前 list
    gid 被 quote 成 repr 路径照发、缓存键 unhashable 崩）。"""
    text = _clean(value, 255)
    if text is None or any(ch.isspace() or ch in "/\\"
                           for ch in text):
        raise ValueError(f"invalid asana {what}")
    return text


def asana_optional_gid(value: Any, what: str = "gid") -> str:
    if value is None or (type(value) is str and value == ""):
        return ""
    return asana_gid_or_raise(value, what)


def asana_gid_value(value: Any) -> str:
    try:
        return asana_gid_or_raise(value)
    except ValueError:
        return ""


def asana_gid_list_or_raise(value: Any, what: str) -> Optional[list]:
    """gid 列表：裸字符串是一个条目（此前 tags 裸串照发、
    逐字拆风险），去重保序。"""
    if value is None:
        return None
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple) \
            or len(value) > _MAX_ITEMS:
        raise ValueError(f"invalid asana {what}")
    out = []
    for item in value:
        gid = asana_gid_or_raise(item, what)
        if gid not in out:
            out.append(gid)
    return out or None


def asana_date_or_raise(value: Any, what: str) -> str:
    text = _clean(value, 64)
    if text is None:
        raise ValueError(f"invalid asana {what}")
    try:
        date.fromisoformat(text)
    except ValueError as exc:
        raise ValueError(f"invalid asana {what}") from exc
    return text


def asana_datetime_or_raise(value: Any, what: str) -> str:
    text = _clean(value, 64)
    if text is None:
        raise ValueError(f"invalid asana {what}")
    try:
        datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"invalid asana {what}") from exc
    return text


def asana_date_value(value: Any) -> Optional[str]:
    """读面日期/时刻：合法 ISO 原样，垃圾读 None。"""
    text = _clean(value, 64)
    if text is None:
        return None
    try:
        date.fromisoformat(text)
        return text
    except ValueError:
        pass
    try:
        datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    return text


def asana_opt_fields_or_raise(value: Any) -> str:
    text = _clean(value, 2048)
    if text is None or any(ch.isspace() for ch in text):
        raise ValueError("invalid asana opt_fields")
    parts = text.split(",")
    if any(not part or not all(
            ch.isalnum() or ch in "._-" for ch in part)
            for part in parts):
        raise ValueError("invalid asana opt_fields")
    return text


def _json_copy(value: Any, what: str) -> Any:
    try:
        encoded = json.dumps(value, allow_nan=False)
    except (TypeError, ValueError, RecursionError) as exc:
        raise ValueError(
            f"asana {what} not JSON serializable") from exc
    if len(encoded) > 1_000_000:
        raise ValueError(f"asana {what} exceeds size limit")
    return json.loads(encoded)


def asana_kwargs_or_raise(kwargs: dict, allowed: dict) -> dict:
    """kwargs 白名单：approval_id 是审批凭单不进载荷（此前经
    **kwargs 原样进 task/project/comment 载荷并可覆盖具名
    workspace/name/text），未知键拒绝。allowed 值是判定种类：
    bool/gid/text/multiline/date/datetime/gid_list/json。"""
    if not isinstance(kwargs, dict) \
            or not isinstance(allowed, dict):
        raise ValueError("invalid asana kwargs")
    allowed = {k: v for k, v in dict.items(allowed)
               if type(k) is str}
    out = {}
    for key, value in dict.items(kwargs):
        if type(key) is not str:
            raise ValueError("invalid asana kwargs")
        if key == "approval_id":
            continue
        if key not in allowed:
            raise ValueError(f"unknown asana option {key}")
        kind = allowed[key]
        if kind == "bool":
            out[key] = crm_bool_or_raise(value, key)
        elif kind == "gid":
            out[key] = asana_gid_or_raise(value, key)
        elif kind == "text":
            out[key] = asana_text_or_raise(value, key)
        elif kind == "multiline":
            out[key] = asana_text_or_raise(
                value, key, 100000, multiline=True)
        elif kind == "date":
            out[key] = asana_date_or_raise(value, key)
        elif kind == "datetime":
            out[key] = asana_datetime_or_raise(value, key)
        elif kind == "gid_list":
            out[key] = asana_gid_list_or_raise(value, key) or []
        else:
            out[key] = _json_copy(value, key)
    return out


asana_bool_value = _bool_or_default


def asana_url_value(value: Any) -> str:
    """读面 URL：只认 http(s) 有 host 无 userinfo（此前
    javascript: permalink/download 原样骑行）。"""
    text = _clean(value, 2048)
    if text is None or any(ch.isspace() for ch in text):
        return ""
    parts = urlsplit(text)
    if parts.scheme not in HTTP_SCHEMES \
            or not parts.hostname or parts.username \
            or parts.password:
        return ""
    return text


asana_dict_value = _dict_copy_value


def asana_dict_rows(value: Any) -> list:
    """读面行表：坏行跳过不崩整表，行深拷贝防别名毒化。"""
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple):
        return []
    return [crm_deep_copy(row) for row in value[:1000]
            if isinstance(row, dict)]


def asana_string_list_value(value: Any) -> list:
    """读面字符串列表：裸串是一个条目，垃圾项跳过去重。"""
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple):
        return []
    out = []
    for item in value[:1000]:
        text = asana_gid_value(item)
        if text and text not in out:
            out.append(text)
    return out


def asana_data_dict(result: Any) -> dict:
    """应答 data 对象：非 dict 读空，不崩 .get。"""
    if not type(result) is dict:
        return {}
    data = result.get("data")
    return data if type(data) is dict else {}


def asana_data_rows(result: Any) -> list:
    """应答 data 行表：坏行/无 gid 行跳过不崩整表。"""
    if not type(result) is dict:
        return []
    rows = result.get("data")
    if type(rows) is not list:
        return []
    return [row for row in rows[:1000]
            if type(row) is dict and asana_gid_value(row.get("gid"))]
