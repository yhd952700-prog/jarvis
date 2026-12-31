"""Notion 面判定唯一权威（notion-check 20261226）。

database/page/block/search/user 的写面形状与读面解析
同走本模块。通用布尔/计数/深拷贝判定委托 crm_value
既有权威，不重判；配置形状归 integration_value。
垃圾写形状抛 ValueError，零调用拒绝；读面垃圾清洗
读空/跳过坏行，绝不崩整表、绝不 repr 身份骑行、
假值字符串绝不读真、javascript: 链接绝不骑行。
"""
from __future__ import annotations

from src.common.policy_value import HTTP_SCHEMES, CONTROL_FORMAT_SURROGATE_CATEGORIES

from src.common.crm_value import bool_or_default as _bool_or_default
from src.common.crm_value import dict_copy_value as _dict_copy_value

import json
import unicodedata
from typing import Any, Optional
from urllib.parse import urlsplit

from src.common.crm_value import (
    crm_bool_or_raise, crm_cursor_or_none, crm_deep_copy,
    crm_limit_or_raise, crm_retry_after,
)
from src.common.crm_value import (
    cleaned_text_or_raise,
)

__all__ = [
    "crm_bool_or_raise", "crm_cursor_or_none",
    "crm_deep_copy", "crm_limit_or_raise",
    "crm_retry_after",
    "ntn_bool_value", "ntn_children_or_raise",
    "ntn_color_or_raise", "ntn_dict_or_raise",
    "ntn_dict_value", "ntn_enum_or_raise",
    "ntn_id_or_raise", "ntn_id_value",
    "ntn_items_or_raise", "ntn_json_or_raise",
    "ntn_level_or_raise", "ntn_optional_dict",
    "ntn_page", "ntn_plain_text", "ntn_query_or_raise",
    "ntn_text_or_raise", "ntn_text_value",
    "ntn_token_or_raise", "ntn_url_or_raise",
    "ntn_url_value",
]

_COLORS = {
    "default", "gray", "brown", "orange", "yellow",
    "green", "blue", "purple", "pink", "red",
    "gray_background", "brown_background",
    "orange_background", "yellow_background",
    "green_background", "blue_background",
    "purple_background", "pink_background",
    "red_background",
}


def _clean(value: Any, limit: int,
           multiline: bool = False) -> Optional[str]:
    if type(limit) is not int:
        return None
    if not type(value) is str:
        return None
    text = value.strip() if multiline is not True else value
    if not text.strip() or len(text) > limit:
        return None
    allowed = "\n\t\r" if multiline is True else ""
    if any(unicodedata.category(ch) in CONTROL_FORMAT_SURROGATE_CATEGORIES
           and ch not in allowed for ch in text):
        return None
    return text


def ntn_text_or_raise(value: Any, what: str, limit: int = 2000,
                      multiline: bool = False) -> str:
    return cleaned_text_or_raise(_clean(value, limit, multiline), "notion", what)


def ntn_query_or_raise(value: Any) -> str:
    """搜索词可空（空词列全部已分享），容器/控制符拒绝
    （此前 list query 照发）。"""
    if (type(value) is str and value == ""):
        return ""
    return ntn_text_or_raise(value, "query", 500)


def ntn_text_value(value: Any, limit: int = 10000) -> str:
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


def ntn_id_or_raise(value: Any, what: str = "id") -> str:
    """page/database/block/user/cursor 不透明 id：单行
    无空白无斜杠（此前 list id repr 拼路径照发）。"""
    text = _clean(value, 512)
    if text is None or any(
            ch.isspace() or ch in "/\\" for ch in text):
        raise ValueError(f"invalid notion {what}")
    return text


def ntn_id_value(value: Any) -> str:
    try:
        return ntn_id_or_raise(value)
    except ValueError:
        return ""


def ntn_token_or_raise(value: Any, what: str,
                       allowed: Optional[set] = None) -> str:
    text = _clean(value, 128)
    if text is None or any(ch.isspace() for ch in text) \
            or (allowed is not None and text not in allowed):
        raise ValueError(f"invalid notion {what}")
    return text


def ntn_color_or_raise(value: Any) -> str:
    return ntn_token_or_raise(value, "color", _COLORS)


def ntn_enum_or_raise(value: Any, enum_cls, what: str):
    # 写面只认枚举本体（object_type="page" 此前
    # AttributeError 崩或字符串冒充）。
    if isinstance(value, enum_cls):
        return value
    raise ValueError(f"invalid notion {what}")


def ntn_url_or_raise(value: Any, what: str = "url") -> str:
    text = _clean(value, 2048)
    if text is None or any(ch.isspace() for ch in text):
        raise ValueError(f"invalid notion {what}")
    parts = urlsplit(text)
    if parts.scheme not in HTTP_SCHEMES \
            or not parts.hostname or parts.username \
            or parts.password:
        raise ValueError(f"invalid notion {what}")
    return text


def ntn_url_value(value: Any) -> str:
    try:
        return ntn_url_or_raise(value)
    except ValueError:
        return ""


def ntn_json_or_raise(value: Any, what: str) -> Any:
    if isinstance(value, (dict, list, str)) and type(value) not in (
            dict, list, tuple, str):
        raise ValueError(f"notion {what} container subclass")
    try:
        encoded = json.dumps(value, allow_nan=False)
    except (TypeError, ValueError, RuntimeError) as exc:
        raise ValueError(
            f"notion {what} not JSON serializable") from exc
    if len(encoded) > 1_000_000:
        raise ValueError(f"notion {what} exceeds size limit")
    return json.loads(encoded)


def ntn_dict_or_raise(value: Any, what: str,
                      allow_empty: bool = True) -> dict:
    """properties/filter/icon/cover 等 dict 载荷：list/
    字符串照发与不可序列化值此前直达服务端。"""
    if not isinstance(value, dict) \
            or (allow_empty is not True and not value):
        raise ValueError(f"invalid notion {what}")
    return ntn_json_or_raise(value, what)


def ntn_optional_dict(value: Any, what: str) -> Optional[dict]:
    if value is None:
        return None
    return ntn_dict_or_raise(value, what)


def ntn_children_or_raise(value: Any,
                          what: str = "children") -> list:
    """children/sorts 列表：裸 dict/字符串此前照发或
    逐字拆，条目须 dict。"""
    if type(value) not in (list, tuple) \
            or not value or len(value) > 100:
        raise ValueError(f"invalid notion {what}")
    out = []
    for item in value:
        out.append(ntn_dict_or_raise(item, what))
    return out


def ntn_items_or_raise(value: Any, what: str = "items") -> list:
    """文字条目列表：裸字符串是一个条目（此前
    append_bulleted_list("abc") 逐字拆成三条）。"""
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple) \
            or not value or len(value) > 100:
        raise ValueError(f"invalid notion {what}")
    return [ntn_text_or_raise(item, what) for item in value]


def ntn_level_or_raise(value: Any) -> int:
    """heading level：真 int 才 clamp 1..3（此前
    level="x" TypeError 崩、True 读 1）。"""
    if type(value) is not int:
        raise ValueError("invalid notion heading level")
    return min(max(value, 1), 3)


ntn_bool_value = _bool_or_default


ntn_dict_value = _dict_copy_value


def ntn_plain_text(value: Any) -> str:
    """rich_text/title 数组读面：坏行跳过、plain_text
    容器不 repr（此前 123/容器 join 崩整表）。"""
    if type(value) is not list:
        return ""
    parts = []
    for item in value[:1000]:
        if type(item) is dict:
            text = item.get("plain_text")
            if type(text) is str:
                parts.append(text)
    return ntn_text_value("".join(parts))


def ntn_page(data: Any) -> tuple:
    """列表页读面：坏行/无 id 行跳过不崩整表，cursor
    容器读 None，has_more 只有真 True。"""
    if not type(data) is dict:
        return [], None, False
    rows = data.get("results")
    out = []
    if type(rows) is list:
        for row in rows[:1000]:
            if type(row) is dict \
                    and ntn_id_value(row.get("id")):
                out.append(row)
    from src.common.cursor_value import cursor_or_none
    cursor = cursor_or_none(data.get("next_cursor"), 512)
    return out, cursor, data.get("has_more") is True
