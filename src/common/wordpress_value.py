"""WordPress 面判定唯一权威（wordpress-check 20261226）。

文章/页面/媒体/分类/标签/评论/用户的写面形状与读面解析
同走本模块。通用文字/计数/深拷贝/Retry-After 判定委托
crm_value，rendered/raw 与 extra 敏感键清洗委托
excerpt_value，不各写一份。垃圾写形状抛 ValueError
（生产面映射 config_error），零调用拒绝；读面垃圾清洗
读空，绝不崩整表、绝不 repr 身份骑行、假值字符串绝不
读真、javascript: 等非 http(s) URL 绝不骑行进记录。
存量坏行读面清洗不回写（删数据待 Hughes 批）。
"""
from __future__ import annotations

from src.common.policy_value import HTTP_SCHEMES, HTTP_SCHEME_PREFIXES
from src.common.policy_value import CONTROL_SURROGATE_SEPARATOR_CATEGORIES

import re
import unicodedata
from typing import Any, Optional
from urllib.parse import urlsplit

from src.common.crm_value import (
    crm_bool_or_raise, crm_email_or_raise, crm_int_value,
    crm_limit_or_raise, crm_retry_after,
)
from src.common.crm_value import (
    cleaned_text_or_raise, enum_word_or_raise, filename_or_raise, json_bounded_or_raise,
)
from src.common.excerpt_value import (
    clean_extra as _clean_extra, excerpt_text)

__all__ = [
    "clean_extra", "crm_bool_or_raise", "crm_email_or_raise",
    "crm_limit_or_raise", "crm_retry_after", "excerpt_text",
    "wp_avatar_urls_value", "wp_dict_value", "wp_enum_or_raise",
    "wp_filename_or_raise", "wp_file_content_or_raise",
    "wp_id_or_raise", "wp_id_value", "wp_int_list_or_none",
    "wp_kwargs_or_raise", "wp_optional_id_or_raise",
    "wp_optional_text_or_raise", "wp_optional_url_or_raise",
    "wp_page_or_raise", "wp_roles_or_none", "wp_rows",
    "wp_string_list_value", "wp_text_or_raise",
    "wp_total_value", "wp_url_value",
]

_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_SLUG = re.compile(r"^[A-Za-z0-9][A-Za-z0-9\-_]*$")
_MAX_ITEMS = 200
_SENSITIVE = {"token", "access_token", "api_key", "password",
              "secret", "authorization"}
_BIDI = frozenset(
    [0x061C, 0x200E, 0x200F, 0x202A, 0x202B, 0x202C, 0x202D,
     0x202E, 0x2066, 0x2067, 0x2068, 0x2069, 0xFEFF])


def _clean(value: Any, limit: int,
           multiline: bool = False) -> Optional[str]:
    if type(limit) is not int:
        return None
    if type(value) is not str:
        return None
    text = value.strip()
    if not text or len(text) > limit:
        return None
    allowed = "\n\t\r" if multiline is True else ""
    # caption-check: bidi overrides spoof displayed caption
    # order; Zl/Zp forge line breaks. ZWJ/ZWNJ stay (emoji /
    # Persian text are legitimate caption content).
    if any((unicodedata.category(ch) in CONTROL_SURROGATE_SEPARATOR_CATEGORIES
            or ord(ch) in _BIDI)
           and ch not in allowed for ch in text):
        return None
    return text


def wp_text_or_raise(value: Any, what: str, limit: int = 1000,
                     multiline: bool = False) -> str:
    return cleaned_text_or_raise(_clean(value, limit, multiline), "wordpress", what)


def wp_optional_text_or_raise(value: Any, what: str,
                              limit: int = 1000,
                              multiline: bool = False) -> str:
    if value is None or (type(value) is str and value == ""):
        return ""
    return wp_text_or_raise(value, what, limit, multiline)


def wp_enum_or_raise(value: Any, what: str, allowed: tuple,
                     default: Optional[str] = None) -> str:
    """枚举词表：Enum/文字归一小写，未知拒绝不照发
    （status 裸串此前 .value 崩、banana 此前照发）。"""
    return enum_word_or_raise(value, what, allowed, default,
                              "wordpress", _clean)


def wp_id_or_raise(value: Any, what: str = "id") -> int:
    """记录 id：真正整数或纯数字串，bool/容器/注入串拒绝
    （此前 list id 被 quote 成 repr 路径照发）。"""
    if isinstance(value, bool):
        raise ValueError(f"invalid wordpress {what}")
    if isinstance(value, int):
        number = value
    elif isinstance(value, str) and value.strip().isdecimal() and len(value.strip()) <= 18:
        number = int(value.strip())
    else:
        raise ValueError(f"invalid wordpress {what}")
    if not 1 <= number <= 10 ** 15:
        raise ValueError(f"invalid wordpress {what}")
    return number


def wp_optional_id_or_raise(value: Any,
                            what: str = "id") -> Optional[int]:
    if value is None or (type(value) is str and value == "") or (type(value) in (int, float) and value == 0):
        return None
    return wp_id_or_raise(value, what)


def wp_page_or_raise(value: Any, what: str, maximum: int) -> int:
    return crm_limit_or_raise(value, maximum)


def wp_int_list_or_none(value: Any, what: str) -> Optional[list]:
    """id 列表：裸整数是一个条目，裸字符串拒绝
    （此前 categories="12" 逐字拆成 1,2 照发）。"""
    if value is None:
        return None
    if isinstance(value, (int, str)) and not isinstance(value, bool):
        value = [value]
    if type(value) not in (list, tuple) \
            or len(value) > _MAX_ITEMS:
        raise ValueError(f"invalid wordpress {what}")
    out = []
    for item in value:
        number = wp_id_or_raise(item, what)
        if number not in out:
            out.append(number)
    return out


def wp_roles_or_none(value: Any) -> Optional[list]:
    """roles：裸字符串是一个角色，绝不逐字拆/照发原形。"""
    if value is None:
        return None
    if isinstance(value, str):
        value = [value]
    if type(value) not in (list, tuple) \
            or len(value) > _MAX_ITEMS:
        raise ValueError("invalid wordpress roles")
    out = []
    for item in value:
        text = _clean(item, 64)
        if text is None or not _SLUG.match(text):
            raise ValueError("invalid wordpress roles")
        if text not in out:
            out.append(text)
    return out


def _json_bounded(value: Any, what: str) -> Any:
    return json_bounded_or_raise(value, "wordpress", what)


def wp_kwargs_or_raise(kwargs: Any, reserved: set,
                       what: str = "fields") -> dict:
    """kwargs 扩展字段：不得覆盖具名/内部字段，键标识、
    值有限 JSON；approval_id 由中央审批门消费，绝不进
    WordPress 载荷（此前 update_* 原样漏入）；敏感键拒绝。"""
    if not isinstance(kwargs, dict) or len(kwargs) > _MAX_ITEMS:
        raise ValueError(f"invalid wordpress {what}")
    out = {}
    for key, item in kwargs.items():
        if key == "approval_id":
            continue
        if not isinstance(key, str) or not _IDENT.match(key) \
                or key in reserved or key.lower() in _SENSITIVE:
            raise ValueError(f"invalid wordpress {what}")
        out[key] = _json_bounded(item, what)
    return out


def wp_optional_url_or_raise(value: Any, what: str) -> str:
    if value is None or (type(value) is str and value == ""):
        return ""
    text = _clean(value, 2048)
    if text is None or any(ch.isspace() for ch in text):
        raise ValueError(f"invalid wordpress {what}")
    try:
        parts = urlsplit(text)
    except ValueError:
        raise ValueError(f"invalid wordpress {what}") from None
    if parts.scheme not in HTTP_SCHEMES or not parts.hostname \
            or parts.username or parts.password:
        raise ValueError(f"invalid wordpress {what}")
    return text


def wp_filename_or_raise(value: Any) -> str:
    """媒体文件名：单名无路径/控制字符。"""
    return filename_or_raise(_clean(value, 255), "wordpress")


def wp_file_content_or_raise(value: Any) -> bytes:
    if type(value) not in (bytes, bytearray) \
            or not value or len(value) > 64 * 1024 * 1024:
        raise ValueError("invalid wordpress file_content")
    return bytes(value)


# ----------------------------------------------------------------------
# 读面清洗
# ----------------------------------------------------------------------

def wp_rows(data: Any) -> list:
    """列表读面：坏行跳过，容器垃圾读空表不崩整表。"""
    if type(data) is not list:
        return []
    return [r for r in data if isinstance(r, dict)]


def wp_total_value(headers: Any, key: str) -> int:
    """分页头：垃圾读 0（此前 int("x") 崩整表）。"""
    if type(headers) is not dict or type(key) is not str:
        return 0
    total = crm_int_value(headers.get(key))
    return total if total >= 0 else 0


def wp_id_value(value: Any) -> int:
    number = crm_int_value(value)
    return number if number > 0 else 0


def wp_url_value(value: Any) -> str:
    text = excerpt_text(value, 2048).strip()
    if not text.startswith(HTTP_SCHEME_PREFIXES) \
            or any(ch.isspace() for ch in text):
        return ""
    return text


def wp_string_list_value(value: Any) -> list:
    if isinstance(value, str):
        text = value.strip()
        return [text[:255]] if text else []
    if type(value) is not list:
        return []
    out = []
    for item in value[:_MAX_ITEMS]:
        if isinstance(item, str) and item.strip():
            out.append(item.strip()[:255])
    return out


def wp_avatar_urls_value(value: Any) -> dict:
    if not isinstance(value, dict):
        return {}
    out = {}
    for key, item in list(dict.items(value))[:_MAX_ITEMS]:
        url = wp_url_value(item)
        if isinstance(key, str) and url:
            out[key[:64]] = url
    return out


def clean_extra(value: Any) -> dict:
    """extra 深拷贝剔敏感键，并清 javascript:/data: 等
    非 http(s) URL 串，防骑行进记录再被前端当链接。"""
    out = _clean_extra(value)
    # Blanking is idempotent and deepcopy preserves sharing,
    # so each container is walked once -- a shared/cyclic
    # shape must not re-walk forever (ci-check-cluster-a25).
    stack = [out]
    seen: set[int] = set()
    while stack:
        cur = stack.pop()
        if type(cur) in (dict, list):
            if id(cur) in seen:
                continue
            seen.add(id(cur))
        if isinstance(cur, dict):
            for key in list(cur):
                item = cur[key]
                if isinstance(item, str) and item.strip().lower(
                ).startswith(("javascript:", "data:", "vbscript:")):
                    cur[key] = ""
                else:
                    stack.append(item)
        elif type(cur) is list:
            for i, item in enumerate(cur):
                if isinstance(item, str) and item.strip().lower(
                ).startswith(("javascript:", "data:", "vbscript:")):
                    cur[i] = ""
                else:
                    stack.append(item)
    return out


def wp_dict_value(value: Any) -> dict:
    """media_details 等 dict 面：深拷贝剔敏感键，不别名。"""
    return clean_extra(value)
