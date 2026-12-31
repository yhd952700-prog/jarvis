"""Confluence 面判定唯一权威（confluence-check 20261226）。

页面/空间/附件/评论/标签/模板/用户/组/搜索的写面形状与
读面解析同走本模块。通用文字/计数/深拷贝/Retry-After
判定委托 crm_value 既有权威，不重判；路径段转义归
path_quote。垃圾写形状抛 ValueError，零调用拒绝；读面
垃圾清洗读空，绝不崩整表、绝不 repr 身份骑行、假值
字符串绝不读真。
"""
from __future__ import annotations
from .enum_value import canonical_enum_folded_or_none, enum_raw_or_none

import json
import re
import unicodedata
from typing import Any, Optional

from src.common.crm_value import (
    crm_deep_copy, crm_int_value, crm_limit_or_raise,
    crm_offset_or_raise, crm_retry_after, crm_text_value,
    crm_total_value,
)

__all__ = [
    "crm_deep_copy", "crm_int_value", "crm_limit_or_raise",
    "crm_offset_or_raise", "crm_retry_after", "crm_text_value",
    "crm_total_value",
    "confluence_bool_value", "confluence_content_type_header_or_raise",
    "confluence_content_type_or_raise",
    "confluence_cql_escape", "confluence_dict_value",
    "confluence_enum_or_raise", "confluence_enum_value",
    "confluence_expand_or_raise", "confluence_filename_or_raise",
    "confluence_id_or_raise", "confluence_id_value",
    "confluence_kwargs_or_raise", "confluence_labels_or_raise",
    "confluence_optional_id_or_raise",
    "confluence_optional_text_or_raise", "confluence_rows",
    "confluence_space_key_or_raise",
    "confluence_space_status_or_raise",
    "confluence_space_type_or_raise",
    "confluence_status_or_raise",
    "confluence_string_list_value", "confluence_text_or_raise",
    "confluence_url_value", "confluence_version_or_raise",
]

_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_SPACE_KEY = re.compile(r"^~?[A-Za-z0-9][A-Za-z0-9_.\-]{0,254}$")
_LABEL = re.compile(r"^[^\s]{1,255}$")
_EXPAND = re.compile(r"^[A-Za-z][A-Za-z0-9_.]*(,[A-Za-z][A-Za-z0-9_.]*)*$")
_CONTENT_TYPE = re.compile(
    r"^[A-Za-z0-9][A-Za-z0-9!#$&^_.+\-]*/"
    r"[A-Za-z0-9][A-Za-z0-9!#$&^_.+\-]*$")
_MAX_ITEMS = 200
_BODY_LIMIT = 1_000_000


def _clean(value: Any, limit: int,
           multiline: bool = False) -> Optional[str]:
    if not isinstance(value, str):
        return None
    text = value.strip() if not multiline else value
    if not text.strip() or len(text) > limit:
        return None
    allowed = "\n\t\r" if multiline else ""
    if any(unicodedata.category(ch) in ("Cc", "Cs")
           and ch not in allowed for ch in text):
        return None
    return text


def confluence_text_or_raise(value: Any, what: str, limit: int = 255,
                             multiline: bool = False) -> str:
    text = _clean(value, limit, multiline)
    if text is None:
        raise ValueError(f"invalid confluence {what}")
    return text


def confluence_optional_text_or_raise(value: Any, what: str,
                                      limit: int = 255,
                                      multiline: bool = False) -> str:
    if value is None or (type(value) is str and value == ""):
        return ""
    return confluence_text_or_raise(value, what, limit, multiline)


def confluence_enum_or_raise(value: Any, what: str, allowed: tuple,
                             default: Optional[str] = None) -> str:
    """枚举词表：Enum/文字归一小写，未知拒绝不照发
    （status 字符串此前 AttributeError 崩）。"""
    raw = enum_raw_or_none(value)
    if (raw is None or raw == "") and default is not None:
        return default
    text = _clean(raw, 64)
    if text is None or text.lower() not in allowed:
        raise ValueError(f"invalid confluence {what}")
    return text.lower()


def confluence_status_or_raise(value: Any,
                               default: Optional[str] = None) -> str:
    return confluence_enum_or_raise(
        value, "status",
        ("current", "draft", "historical", "trashed"), default)


def confluence_content_type_or_raise(
        value: Any, default: Optional[str] = None) -> str:
    return confluence_enum_or_raise(
        value, "type",
        ("page", "blogpost", "comment", "attachment"), default)


def confluence_space_type_or_raise(
        value: Any, default: Optional[str] = None) -> str:
    return confluence_enum_or_raise(
        value, "space type", ("global", "personal"), default)


def confluence_space_status_or_raise(
        value: Any, default: Optional[str] = None) -> str:
    return confluence_enum_or_raise(
        value, "space status", ("current", "archived"), default)


def confluence_id_or_raise(value: Any, what: str = "id") -> str:
    """内容 id：真正整数或纯数字串归一文字，bool/容器拒绝
    （list id 此前 unhashable 崩缓存面）。"""
    if isinstance(value, bool):
        raise ValueError(f"invalid confluence {what}")
    if isinstance(value, int):
        number = value
    elif isinstance(value, str) and value.strip().isdigit():
        number = int(value.strip())
    else:
        raise ValueError(f"invalid confluence {what}")
    if not 1 <= number <= 10 ** 15:
        raise ValueError(f"invalid confluence {what}")
    return str(number)


def confluence_optional_id_or_raise(value: Any,
                                    what: str = "id") -> str:
    if value is None or (type(value) is str and value == "") or (type(value) in (int, float) and value == 0):
        return ""
    return confluence_id_or_raise(value, what)


def confluence_version_or_raise(value: Any) -> int:
    return int(confluence_id_or_raise(value, "version_number"))


def confluence_space_key_or_raise(value: Any) -> str:
    text = _clean(value, 255)
    if text is None or not _SPACE_KEY.match(text):
        raise ValueError("invalid confluence space_key")
    return text


def confluence_expand_or_raise(value: Any) -> str:
    if value is None or (type(value) is str and value == ""):
        return ""
    text = _clean(value, 512)
    if text is None or not _EXPAND.match(text):
        raise ValueError("invalid confluence expand")
    return text


def confluence_cql_escape(value: Any, what: str) -> str:
    """CQL 字面量转义：引号/反斜杠不再逃逸出 title="..."
    （此前可注入 or 条件改写搜索范围）。"""
    text = confluence_text_or_raise(value, what, 1000)
    return text.replace("\\", "\\\\").replace('"', '\\"')


def confluence_labels_or_raise(value: Any) -> list:
    """标签列表：裸字符串是一个标签，绝不逐字拆。"""
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, (list, tuple)) or not value \
            or len(value) > _MAX_ITEMS:
        raise ValueError("invalid confluence labels")
    out = []
    for item in value:
        text = _clean(item, 255)
        if text is None or not _LABEL.match(text):
            raise ValueError("invalid confluence labels")
        if text not in out:
            out.append(text)
    return out


def _json_bounded(value: Any, what: str) -> Any:
    try:
        encoded = json.dumps(value, allow_nan=False)
    except (TypeError, ValueError):
        raise ValueError(f"invalid confluence {what}") from None
    if len(encoded) > 100000:
        raise ValueError(f"invalid confluence {what}")
    return json.loads(encoded)


def confluence_kwargs_or_raise(kwargs: Any, reserved: set,
                               what: str = "fields") -> dict:
    """kwargs 扩展字段：不得覆盖具名/内部字段（space/type/
    version 此前可被 kwargs 静默改写），键标识、值有限
    JSON；approval_id 由中央审批门消费，绝不进载荷。"""
    if not isinstance(kwargs, dict) or len(kwargs) > _MAX_ITEMS:
        raise ValueError(f"invalid confluence {what}")
    out = {}
    for key, item in kwargs.items():
        if key == "approval_id":
            continue
        if not isinstance(key, str) or not _IDENT.match(key) \
                or key in reserved:
            raise ValueError(f"invalid confluence {what}")
        out[key] = _json_bounded(item, what)
    return out


def confluence_filename_or_raise(value: Any) -> str:
    text = _clean(value, 255)
    if text is None or any(ch in text for ch in "/\\") \
            or text in (".", ".."):
        raise ValueError("invalid confluence filename")
    return text


def confluence_content_type_header_or_raise(value: Any) -> str:
    text = _clean(value, 128)
    if text is None or not _CONTENT_TYPE.match(text):
        raise ValueError("invalid confluence content_type")
    return text


# ----------------------------------------------------------------------
# 读面清洗
# ----------------------------------------------------------------------

def confluence_rows(data: Any, key: str = "results") -> list:
    """列表读面：坏行跳过，容器垃圾读空表不崩整表。"""
    rows = data.get(key) if isinstance(data, dict) else None
    if not isinstance(rows, list):
        return []
    return [r for r in rows if isinstance(r, dict)]


def confluence_dict_value(value: Any) -> dict:
    return crm_deep_copy(value) if isinstance(value, dict) else {}


def confluence_id_value(value: Any) -> str:
    number = crm_int_value(value)
    return str(number) if number > 0 else ""


def confluence_bool_value(data: dict, key: str,
                          default: bool = False) -> bool:
    """存量旗标：在场只认真 True（latest="false" 此前读真）。"""
    if not isinstance(data, dict) or key not in data:
        return default
    return data.get(key) is True


def confluence_enum_value(value: Any, allowed: tuple,
                          default: str) -> str:
    raw = canonical_enum_folded_or_none(value, allowed)
    return raw if raw is not None else default


def confluence_string_list_value(value: Any) -> list:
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


def confluence_url_value(value: Any) -> str:
    """链接读面：只认 http(s) 或站内相对路径，
    javascript: 此前原样骑行。"""
    text = crm_text_value(value, 2048).strip()
    if any(ch.isspace() for ch in text):
        return ""
    if text.startswith(("https://", "http://")):
        return text
    if text.startswith("/") and not text.startswith("//"):
        return text
    return ""
