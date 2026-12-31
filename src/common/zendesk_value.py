"""Zendesk 面判定唯一权威（zendesk-check 20261226）。

工单/评论/附件/用户/组织/搜索/字段/表单/满意度的写面形状
与读面解析同走本模块。通用文字/计数/深拷贝/Retry-After/
超时判定委托 crm_value 既有权威，不重判；路径段转义归
path_quote。垃圾写形状抛 ValueError（生产面映射
config_error），零调用拒绝；读面垃圾清洗读空，绝不崩
整表、绝不 repr 身份骑行、假值字符串绝不读真。
"""
from __future__ import annotations
from .enum_value import enum_raw_or_none

import json
import re
import unicodedata
from datetime import date, datetime
from typing import Any, Optional
from urllib.parse import urlsplit

from src.common.crm_value import (
    crm_bool_or_raise, crm_config_text, crm_config_timeout,
    crm_config_token, crm_deep_copy, crm_email_or_raise,
    crm_int_value, crm_limit_or_raise, crm_retry_after,
    crm_text_value, crm_total_value,
)

__all__ = [
    "crm_bool_or_raise", "crm_config_text", "crm_config_timeout",
    "crm_config_token", "crm_deep_copy", "crm_email_or_raise",
    "crm_int_value", "crm_limit_or_raise", "crm_retry_after",
    "crm_text_value", "crm_total_value",
    "zendesk_base_url", "zendesk_bool_value",
    "zendesk_content_type_or_raise", "zendesk_custom_fields_or_none",
    "zendesk_dict_value", "zendesk_enum_or_raise",
    "zendesk_filename_or_raise", "zendesk_id_or_raise",
    "zendesk_id_value", "zendesk_int_list_value",
    "zendesk_kwargs_or_raise", "zendesk_optional_id_or_raise",
    "zendesk_optional_text_or_raise", "zendesk_rows",
    "zendesk_string_list_or_none", "zendesk_string_list_value",
    "zendesk_tags_or_none", "zendesk_text_or_raise",
    "zendesk_time_or_raise", "zendesk_uploads_or_none",
    "zendesk_url_value",
]

_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_TAG = re.compile(r"^[^\s]{1,255}$")
_TOKEN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.\-]{0,254}$")
_CONTENT_TYPE = re.compile(
    r"^[A-Za-z0-9][A-Za-z0-9!#$&^_.+\-]*/"
    r"[A-Za-z0-9][A-Za-z0-9!#$&^_.+\-]*$")
_MAX_ITEMS = 200


def _clean(value: Any, limit: int,
           multiline: bool = False) -> Optional[str]:
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > limit:
        return None
    allowed = "\n\t\r" if multiline else ""
    if any(unicodedata.category(ch) in ("Cc", "Cs")
           and ch not in allowed for ch in text):
        return None
    return text


def zendesk_text_or_raise(value: Any, what: str, limit: int = 255,
                          multiline: bool = False) -> str:
    text = _clean(value, limit, multiline)
    if text is None:
        raise ValueError(f"invalid zendesk {what}")
    return text


def zendesk_optional_text_or_raise(value: Any, what: str,
                                   limit: int = 255,
                                   multiline: bool = False) -> str:
    if value is None or (type(value) is str and value == ""):
        return ""
    return zendesk_text_or_raise(value, what, limit, multiline)


def zendesk_enum_or_raise(value: Any, what: str, allowed: tuple,
                          default: Optional[str] = None) -> str:
    """枚举词表：Enum/文字归一小写，未知拒绝不照发。"""
    raw = enum_raw_or_none(value)
    if (raw is None or raw == "") and default is not None:
        return default
    text = _clean(raw, 64)
    if text is None or text.lower() not in allowed:
        raise ValueError(f"invalid zendesk {what}")
    return text.lower()


def zendesk_id_or_raise(value: Any, what: str = "id") -> int:
    """记录 id：真正整数或纯数字串，bool/容器/垃圾拒绝
    （此前 list id 被 quote 成 repr 路径照发）。"""
    if isinstance(value, bool):
        raise ValueError(f"invalid zendesk {what}")
    if isinstance(value, int):
        number = value
    elif isinstance(value, str) and value.strip().isdigit():
        number = int(value.strip())
    else:
        raise ValueError(f"invalid zendesk {what}")
    if not 1 <= number <= 10 ** 15:
        raise ValueError(f"invalid zendesk {what}")
    return number


def zendesk_optional_id_or_raise(value: Any,
                                 what: str = "id") -> Optional[int]:
    if value is None or (type(value) is str and value == "") or (type(value) in (int, float) and value == 0):
        return None
    return zendesk_id_or_raise(value, what)


def _string_list(value: Any, what: str,
                 pattern: re.Pattern) -> Optional[list]:
    if value is None:
        return None
    if isinstance(value, str):
        value = [value]  # 裸字符串是一个条目，绝不逐字拆
    if not isinstance(value, (list, tuple)) \
            or len(value) > _MAX_ITEMS:
        raise ValueError(f"invalid zendesk {what}")
    out = []
    for item in value:
        text = _clean(item, 255)
        if text is None or not pattern.match(text):
            raise ValueError(f"invalid zendesk {what}")
        if text not in out:
            out.append(text)
    return out


def zendesk_tags_or_none(value: Any) -> Optional[list]:
    if value is None:
        return None
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple) or len(value) > _MAX_ITEMS:
        raise ValueError("invalid zendesk tags")
    from src.common.tag_value import tag_or_none
    out = []
    for item in value:
        text = tag_or_none(item, 255)
        if text is None or not _TAG.match(text):
            raise ValueError("invalid zendesk tags")
        if text not in out:
            out.append(text)
    return out


def zendesk_uploads_or_none(value: Any) -> Optional[list]:
    return _string_list(value, "uploads", _TOKEN)


def zendesk_string_list_or_none(value: Any,
                                what: str) -> Optional[list]:
    return _string_list(value, what, _TAG)


def _json_bounded(value: Any, what: str) -> Any:
    try:
        encoded = json.dumps(value, allow_nan=False)
    except (TypeError, ValueError):
        raise ValueError(f"invalid zendesk {what}") from None
    if len(encoded) > 100000:
        raise ValueError(f"invalid zendesk {what}")
    return json.loads(encoded)


def zendesk_custom_fields_or_none(value: Any) -> Optional[list]:
    """custom_fields 只认 [{id, value}] 有界列表，垃圾不照发。"""
    if value is None:
        return None
    if not isinstance(value, (list, tuple)) \
            or len(value) > _MAX_ITEMS:
        raise ValueError("invalid zendesk custom_fields")
    out = []
    for item in value:
        if not isinstance(item, dict) or set(item) - {"id", "value"}:
            raise ValueError("invalid zendesk custom_fields")
        out.append({
            "id": zendesk_id_or_raise(item.get("id"), "custom_field id"),
            "value": _json_bounded(item.get("value"), "custom_fields"),
        })
    return out


def zendesk_kwargs_or_raise(kwargs: Any, reserved: set,
                            what: str = "fields") -> dict:
    """kwargs 扩展字段：不得覆盖具名/内部字段（comment/
    requester 此前可被 kwargs 静默改写），键标识、值有限
    JSON；approval_id 由中央审批门消费，绝不进工单载荷。"""
    if not isinstance(kwargs, dict) or len(kwargs) > _MAX_ITEMS:
        raise ValueError(f"invalid zendesk {what}")
    out = {}
    for key, item in kwargs.items():
        if key == "approval_id":
            continue
        if not isinstance(key, str) or not _IDENT.match(key) \
                or key in reserved:
            raise ValueError(f"invalid zendesk {what}")
        out[key] = _json_bounded(item, what)
    return out


def zendesk_time_or_raise(value: Any, what: str) -> str:
    """满意度时间窗：真日期/日期时间或 epoch 整数。"""
    if isinstance(value, bool):
        raise ValueError(f"invalid zendesk {what}")
    if isinstance(value, int):
        if not 0 <= value <= 4102444800:
            raise ValueError(f"invalid zendesk {what}")
        return str(value)
    text = _clean(value, 64)
    if text is None:
        raise ValueError(f"invalid zendesk {what}")
    if text.isdigit():
        return zendesk_time_or_raise(int(text), what)
    try:
        date.fromisoformat(text)
        return text
    except ValueError:
        pass
    try:
        datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError(f"invalid zendesk {what}") from None
    return text


def zendesk_filename_or_raise(value: Any) -> str:
    """附件文件名：单名无路径/控制字符（此前未转义拼 URL，
    a&token= 可注入查询参数）。"""
    text = _clean(value, 255)
    if text is None or any(ch in text for ch in "/\\&=?#%") \
            or text in (".", ".."):
        raise ValueError("invalid zendesk filename")
    return text


def zendesk_content_type_or_raise(value: Any) -> str:
    text = _clean(value, 128)
    if text is None or not _CONTENT_TYPE.match(text):
        raise ValueError("invalid zendesk content_type")
    return text


def zendesk_base_url(value: Any) -> str:
    """配置 base_url：只认 http(s) 有 host 无 userinfo；
    Zendesk 无官方默认实例，垃圾拒绝（list 此前
    AttributeError 崩、javascript: 此前原样骑行）。"""
    text = _clean(value, 2048)
    if text is None or any(ch.isspace() for ch in text):
        raise ValueError("Zendesk adapter requires base_url configuration")
    try:
        parts = urlsplit(text)
    except ValueError:
        raise ValueError(
            "Zendesk adapter requires base_url configuration") from None
    if parts.scheme not in ("http", "https") or not parts.hostname \
            or parts.username or parts.password:
        raise ValueError("Zendesk adapter requires base_url configuration")
    return text if text.endswith("/") else text + "/"


# ----------------------------------------------------------------------
# 读面清洗
# ----------------------------------------------------------------------

def zendesk_rows(data: Any, key: str) -> list:
    """列表读面：坏行跳过，容器垃圾读空表不崩整表。"""
    rows = data.get(key) if isinstance(data, dict) else None
    if not isinstance(rows, list):
        return []
    return [r for r in rows if isinstance(r, dict)]


def zendesk_id_value(value: Any) -> int:
    number = crm_int_value(value)
    return number if number > 0 else 0


def zendesk_bool_value(data: dict, key: str,
                       default: bool = False) -> bool:
    """存量旗标：在场只认真 True（"false" 此前读真，
    评论私密/用户活跃/组织共享全同病）。"""
    if key not in data:
        return default
    return data.get(key) is True


def zendesk_string_list_value(value: Any) -> list:
    if isinstance(value, str):
        text = value.strip()
        return [text[:255]] if text else []
    if not isinstance(value, list):
        return []
    out = []
    for item in value[:_MAX_ITEMS]:
        if isinstance(item, str) and item.strip():
            out.append(item.strip()[:255])
    return out


def zendesk_int_list_value(value: Any) -> list:
    if not isinstance(value, list):
        return []
    out = []
    for item in value[:_MAX_ITEMS]:
        number = zendesk_id_value(item)
        if number:
            out.append(number)
    return out


def zendesk_dict_value(value: Any) -> dict:
    return crm_deep_copy(value) if isinstance(value, dict) else {}


def zendesk_url_value(value: Any) -> str:
    text = crm_text_value(value, 2048).strip()
    if not text.startswith(("https://", "http://")) \
            or any(ch.isspace() for ch in text):
        return ""
    return text
