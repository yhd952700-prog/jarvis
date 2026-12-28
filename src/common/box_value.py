"""Box 面判定唯一权威（box-check 20261226）。

file/folder/version/shared-link/collaboration/comment/task/
search/user/group 的写面形状与读面解析同走本模块。通用
布尔/计数/深拷贝判定委托 crm_value 既有权威，不重判；
路径段转义归 path_quote，配置形状归 integration_value。
垃圾写形状抛 ValueError，零调用拒绝；读面垃圾清洗读空/
跳过坏行，绝不崩整表、绝不 repr 身份骑行、假值字符串
绝不读真、kwargs 绝不覆盖具名字段、approval_id 绝不进
载荷/参数。
"""
from __future__ import annotations

import json
import unicodedata
from datetime import datetime
from typing import Any, Optional
from urllib.parse import urlsplit

from src.common.export_value import clean_export_value
from src.common.redaction import contains_secret
from src.common.crm_value import (
    crm_bool_or_raise, crm_deep_copy, crm_int_value,
    crm_limit_or_raise, crm_offset_or_raise,
)

__all__ = [
    "crm_bool_or_raise", "crm_deep_copy", "crm_int_value",
    "crm_limit_or_raise", "crm_offset_or_raise",
    "box_bool_value", "box_count_value", "box_datetime_or_raise",
    "box_dict_rows", "box_dict_value", "box_entries",
    "box_enum_or_raise", "box_enum_value",
    "box_fields_or_raise", "box_id_list_or_raise",
    "box_id_or_raise", "box_id_value", "box_item_type_or_raise",
    "box_kwargs_or_raise", "box_optional_id",
    "box_optional_text", "box_string_list_or_raise",
    "box_string_list_value", "box_text_or_raise",
    "box_text_value", "box_url_value",
]

_MAX_ITEMS = 100


def _clean(value: Any, limit: int,
           multiline: bool = False,
           allow_secret: bool = False) -> Optional[str]:
    # exact str：evil 子类 strip() 钩子造 secret 不跑
    # （drive-check-b）；secret 形名/id/路径不骑行，
    # 共享密码本体合法 secret 单独放行。
    if type(value) is not str:
        return None
    text = value.strip()
    if not text or len(text) > limit:
        return None
    allowed = "\n\t\r" if multiline else ""
    if any(unicodedata.category(ch) in ("Cc", "Cs", "Cf")
           and ch not in allowed for ch in text):
        return None
    if not allow_secret and contains_secret(text):
        return None
    return text


def box_text_or_raise(value: Any, what: str, limit: int = 255,
                      multiline: bool = False,
                      allow_secret: bool = False) -> str:
    text = _clean(value, limit, multiline, allow_secret)
    if text is None:
        raise ValueError(f"invalid box {what}")
    return text


def box_optional_text(value: Any, what: str, limit: int = 255,
                      multiline: bool = False) -> str:
    if value is None or (type(value) is str and value == ""):
        return ""
    return box_text_or_raise(value, what, limit, multiline)


def box_text_value(value: Any, limit: int = 10000) -> str:
    if type(value) is not str or type(limit) is not int:
        return ""
    text = value.strip()
    if len(text) > limit:
        text = text[:limit]
    if any(unicodedata.category(ch) in ("Cc", "Cs", "Cf")
           and ch not in "\n\t\r" for ch in text):
        return ""
    if contains_secret(text):
        return ""
    return text


def box_id_or_raise(value: Any, what: str = "id") -> str:
    """资源 id（根文件夹 "0" 亦可）：拒容器/空白/斜杠
    （此前 list id 缓存键 unhashable 崩、repr 路径照发）。"""
    if type(value) is int:
        if value < 0:
            raise ValueError(f"invalid box {what}")
        return str(value)
    text = _clean(value, 255)
    if text is None or any(ch.isspace() or ch in "/\\"
                           for ch in text):
        raise ValueError(f"invalid box {what}")
    return text


def box_optional_id(value: Any, what: str = "id") -> str:
    if value is None or (type(value) is str and value == ""):
        return ""
    return box_id_or_raise(value, what)


def box_id_value(value: Any) -> str:
    try:
        return box_id_or_raise(value)
    except ValueError:
        return ""


def box_item_type_or_raise(value: Any) -> str:
    """共享/协作/评论/任务只认 file/folder（此前任意串拼
    f"{item_type}s/..." 路径照发）。"""
    text = _clean(value, 32)
    if text is None or text.lower() not in ("file", "folder"):
        raise ValueError("invalid box item_type")
    return text.lower()


def box_enum_or_raise(value: Any, enum_cls, what: str):
    # 写面只认枚举本体（access="open" 此前 AttributeError 崩，
    # 字符串冒充枚举不照收）。
    if type(value) is enum_cls:
        return value
    raise ValueError(f"invalid box {what}")


def box_enum_value(value: Any, enum_cls, default):
    if type(value) is enum_cls:
        return value
    text = _clean(value, 64)
    if text is not None:
        try:
            return enum_cls(text.lower())
        except ValueError:
            pass
    return default


def box_fields_or_raise(value: Any) -> str:
    text = _clean(value, 2048)
    if text is None or any(ch.isspace() for ch in text):
        raise ValueError("invalid box fields")
    parts = text.split(",")
    if any(not part or not all(
            ch.isalnum() or ch in "._-" for ch in part)
            for part in parts):
        raise ValueError("invalid box fields")
    return text


def box_datetime_or_raise(value: Any, what: str) -> str:
    text = _clean(value, 64)
    if text is None:
        raise ValueError(f"invalid box {what}")
    try:
        datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"invalid box {what}") from exc
    return text


def box_string_list_or_raise(value: Any, what: str,
                             id_items: bool = False) -> Optional[list]:
    """字符串列表：裸字符串是一个条目（此前 content_types
    裸串照发、ancestor_folder_ids 逐字拆风险），去重保序。"""
    if value is None:
        return None
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple) \
            or len(value) > _MAX_ITEMS:
        raise ValueError(f"invalid box {what}")
    out = []
    for item in value:
        text = box_id_or_raise(item, what) if id_items \
            else box_text_or_raise(item, what, 128)
        if text not in out:
            out.append(text)
    return out or None


def box_id_list_or_raise(value: Any, what: str) -> Optional[list]:
    return box_string_list_or_raise(value, what, id_items=True)


def _json_copy(value: Any, what: str) -> Any:
    cleaned = clean_export_value(value)
    if cleaned is None and value is not None:
        raise ValueError(f"box {what} not JSON serializable")
    try:
        encoded = json.dumps(cleaned, allow_nan=False)
    except (TypeError, ValueError, RecursionError) as exc:
        raise ValueError(
            f"box {what} not JSON serializable") from exc
    if len(encoded) > 1_000_000:
        raise ValueError(f"box {what} exceeds size limit")
    if cleaned != value:
        raise ValueError(f"box {what} contains rejected content")
    return cleaned


def box_kwargs_or_raise(kwargs: dict, allowed: dict) -> dict:
    """kwargs 白名单：approval_id 是审批凭单不进载荷/参数
    （此前经 **kwargs 原样进 folder/shared-link/search 等
    载荷并可覆盖具名字段），未知键拒绝。allowed 值是判定
    种类：bool/id/text/multiline/datetime/string_list/json。"""
    if type(kwargs) is not dict or type(allowed) is not dict \
            or len(kwargs) > 100:
        raise ValueError("invalid box kwargs")
    out = {}
    for key, value in dict.items(kwargs):
        if key == "approval_id":
            continue
        if type(key) is not str or key not in allowed:
            raise ValueError("unknown box option")
        kind = allowed[key]
        if kind == "bool":
            out[key] = crm_bool_or_raise(value, key)
        elif kind == "id":
            out[key] = box_id_or_raise(value, key)
        elif kind == "text":
            out[key] = box_text_or_raise(value, key)
        elif kind == "multiline":
            out[key] = box_text_or_raise(
                value, key, 100000, multiline=True)
        elif kind == "datetime":
            out[key] = box_datetime_or_raise(value, key)
        elif kind == "string_list":
            out[key] = box_string_list_or_raise(value, key) or []
        else:
            out[key] = _json_copy(value, key)
    return out


def box_bool_value(value: Any, default: bool = False) -> bool:
    """读面旗标：只有真 True 读真（is_externally_owned/
    has_collaborations/is_password_enabled="false" 此前
    原样骑行读真）。"""
    if value is None:
        return default
    return value is True


def box_count_value(value: Any) -> int:
    return max(0, crm_int_value(value))


def box_url_value(value: Any) -> str:
    """读面 URL：只认 http(s) 有 host 无 userinfo（此前
    javascript: url/avatar/shared-link 原样骑行）。"""
    text = _clean(value, 2048)
    if text is None or any(ch.isspace() for ch in text):
        return ""
    parts = urlsplit(text)
    if parts.scheme not in ("http", "https") \
            or not parts.hostname or parts.username \
            or parts.password:
        return ""
    return text


def box_dict_value(value: Any) -> dict:
    if type(value) is not dict:
        return {}
    copied = clean_export_value(value)
    return copied if type(copied) is dict else {}


def box_dict_rows(value: Any) -> list:
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple):
        return []
    out = []
    for row in value[:1000]:
        if type(row) is dict:
            cleaned = clean_export_value(row)
            if type(cleaned) is dict:
                out.append(cleaned)
    return out


def box_string_list_value(value: Any) -> list:
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple):
        return []
    out = []
    for item in value[:1000]:
        text = box_id_value(item)
        if text and text not in out:
            out.append(text)
    return out


def box_entries(result: Any) -> list:
    """应答 entries 行表：坏行/无 id 行跳过不崩整表。"""
    if type(result) is not dict:
        return []
    rows = result.get("entries")
    if type(rows) is not list:
        return []
    out = []
    for row in rows[:1000]:
        if type(row) is dict and box_id_value(row.get("id")):
            cleaned = clean_export_value(row)
            if type(cleaned) is dict:
                out.append(cleaned)
    return out
