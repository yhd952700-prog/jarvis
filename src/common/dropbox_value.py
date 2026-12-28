"""Dropbox 面判定唯一权威（dropbox-check 20261226）。

file/folder/shared-link/search/revision/user/team/paper 的
写面形状与读面解析同走本模块。通用布尔/计数/深拷贝判定
委托 crm_value 既有权威，不重判；配置形状归
integration_value。垃圾写形状抛 ValueError，零调用拒绝；
读面垃圾清洗读空/跳过坏行，绝不崩整表、绝不 repr 身份
骑行、假值字符串绝不读真、kwargs 绝不覆盖具名字段、
approval_id 绝不进载荷。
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
    crm_limit_or_raise,
)

__all__ = [
    "crm_bool_or_raise", "crm_deep_copy", "crm_int_value",
    "crm_limit_or_raise",
    "dbx_bool_value", "dbx_count_value", "dbx_cursor_value",
    "dbx_dict_value", "dbx_doc_ids_value", "dbx_entries",
    "dbx_enum_or_raise", "dbx_id_list_or_raise",
    "dbx_id_or_raise", "dbx_id_value", "dbx_kwargs_or_raise",
    "dbx_optional_path", "dbx_optional_text",
    "dbx_path_or_raise", "dbx_path_value",
    "dbx_settings_or_raise", "dbx_text_or_raise",
    "dbx_text_value", "dbx_url_or_raise", "dbx_url_value",
]

_VISIBILITY = {"public", "team_only", "password",
               "team_and_password", "shared_folder_only"}
_ACCESS = {"viewer", "editor", "owner", "viewer_no_comment"}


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


def dbx_text_or_raise(value: Any, what: str, limit: int = 255,
                      multiline: bool = False,
                      allow_secret: bool = False) -> str:
    text = _clean(value, limit, multiline, allow_secret)
    if text is None:
        raise ValueError(f"invalid dropbox {what}")
    return text


def dbx_optional_text(value: Any, what: str, limit: int = 255,
                      multiline: bool = False) -> str:
    if value is None or (type(value) is str and value == ""):
        return ""
    return dbx_text_or_raise(value, what, limit, multiline)


def dbx_text_value(value: Any, limit: int = 10000) -> str:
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


def dbx_path_or_raise(value: Any, what: str = "path",
                      allow_root: bool = False) -> str:
    """Dropbox 路径：根 ""（仅 allow_root）、/绝对路径或
    id:/rev: 引用（此前 list path 照发、相对路径照发）。"""
    if allow_root and type(value) is str and value == "":
        return ""
    text = _clean(value, 1024)
    if text is None:
        raise ValueError(f"invalid dropbox {what}")
    if text.startswith(("id:", "rev:")):
        if len(text) <= 4 or any(ch.isspace() for ch in text):
            raise ValueError(f"invalid dropbox {what}")
        return text
    if not text.startswith("/") or text == "/" \
            or "//" in text or text.endswith("/"):
        raise ValueError(f"invalid dropbox {what}")
    if any(seg in (".", "..") for seg in text.split("/")):
        raise ValueError(f"invalid dropbox {what}")
    return text


def dbx_optional_path(value: Any, what: str = "path") -> str:
    if value is None or (type(value) is str and value == ""):
        return ""
    return dbx_path_or_raise(value, what, allow_root=True)


def dbx_path_value(value: Any) -> str:
    if type(value) is str and value == "":
        return ""
    try:
        return dbx_path_or_raise(value, allow_root=True)
    except ValueError:
        return ""


def dbx_id_or_raise(value: Any, what: str = "id") -> str:
    """account/doc/rev/cursor 等不透明 id：单行无空白
    （此前 list id repr 骑行、cursor 123 照发）。"""
    text = _clean(value, 4096)
    if text is None or any(ch.isspace() for ch in text):
        raise ValueError(f"invalid dropbox {what}")
    return text


def dbx_id_value(value: Any) -> str:
    try:
        return dbx_id_or_raise(value)
    except ValueError:
        return ""


def dbx_id_list_or_raise(value: Any, what: str) -> list:
    """id 列表：裸字符串是一个条目（此前 account_ids
    裸串照发服务端），去重保序，空拒绝。"""
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple) \
            or not value or len(value) > 100:
        raise ValueError(f"invalid dropbox {what}")
    out = []
    for item in value:
        text = dbx_id_or_raise(item, what)
        if text not in out:
            out.append(text)
    return out


def dbx_enum_or_raise(value: Any, enum_cls, what: str):
    # 写面只认枚举本体（mode="add"/file_status="active"
    # 此前 AttributeError 崩或字符串冒充）。
    if type(value) is enum_cls:
        return value
    raise ValueError(f"invalid dropbox {what}")


def dbx_url_or_raise(value: Any, what: str = "url") -> str:
    text = _clean(value, 2048)
    if text is None or any(ch.isspace() for ch in text):
        raise ValueError(f"invalid dropbox {what}")
    parts = urlsplit(text)
    if parts.scheme not in ("http", "https") \
            or not parts.hostname or parts.username \
            or parts.password:
        raise ValueError(f"invalid dropbox {what}")
    return text


def dbx_url_value(value: Any) -> str:
    try:
        return dbx_url_or_raise(value)
    except ValueError:
        return ""


def dbx_settings_or_raise(value: Any) -> dict:
    """共享链接 settings 白名单（此前 list settings 照发、
    任意键/垃圾 visibility 照发）。"""
    if value is None:
        return {}
    if type(value) is not dict or len(value) > 100:
        raise ValueError("invalid dropbox settings")
    out = {}
    for key, item in dict.items(value):
        if key == "requested_visibility":
            text = _clean(item, 64)
            if text is None or text not in _VISIBILITY:
                raise ValueError(
                    "invalid dropbox requested_visibility")
            out[key] = text
        elif key == "access":
            text = _clean(item, 64)
            if text is None or text not in _ACCESS:
                raise ValueError("invalid dropbox access")
            out[key] = text
        elif key == "link_password":
            out[key] = dbx_text_or_raise(item, key, 255, allow_secret=True)
        elif key == "expires":
            text = _clean(item, 64)
            if text is None:
                raise ValueError("invalid dropbox expires")
            try:
                datetime.fromisoformat(
                    text.replace("Z", "+00:00"))
            except ValueError as exc:
                raise ValueError(
                    "invalid dropbox expires") from exc
            out[key] = text
        else:
            raise ValueError("unknown dropbox setting")
    return out


def _json_copy(value: Any, what: str) -> Any:
    # exact 容器/深度/secret 判定委托 clean_export_value：
    # evil dict/list 钩子、深嵌套、secret 键值不进载荷。
    cleaned = clean_export_value(value)
    if cleaned is None and value is not None:
        raise ValueError(f"dropbox {what} not JSON serializable")
    try:
        encoded = json.dumps(cleaned, allow_nan=False)
    except (TypeError, ValueError, RecursionError) as exc:
        raise ValueError(
            f"dropbox {what} not JSON serializable") from exc
    if len(encoded) > 1_000_000:
        raise ValueError(f"dropbox {what} exceeds size limit")
    if json.loads(encoded) != cleaned:
        raise ValueError(f"dropbox {what} not JSON serializable")
    # 清洗丢弃了 secret/深层内容即拒绝，不静默改载荷
    if cleaned != value:
        raise ValueError(f"dropbox {what} contains rejected content")
    return cleaned


def dbx_kwargs_or_raise(kwargs: dict, allowed: dict) -> dict:
    """kwargs 白名单：approval_id 是审批凭单不进载荷
    （此前经 **kwargs 原样进 list/search/paper/share
    载荷），未知键拒绝。allowed 值是判定种类：
    bool/id/text/path/json。"""
    if type(kwargs) is not dict or type(allowed) is not dict \
            or len(kwargs) > 100:
        raise ValueError("invalid dropbox kwargs")
    out = {}
    for key, value in dict.items(kwargs):
        if key == "approval_id":
            continue
        if type(key) is not str or key not in allowed:
            raise ValueError("unknown dropbox option")
        kind = allowed[key]
        if kind == "bool":
            out[key] = crm_bool_or_raise(value, key)
        elif kind == "id":
            out[key] = dbx_id_or_raise(value, key)
        elif kind == "path":
            out[key] = dbx_path_or_raise(
                value, key, allow_root=True)
        elif kind == "text":
            out[key] = dbx_text_or_raise(value, key)
        else:
            out[key] = _json_copy(value, key)
    return out


def dbx_bool_value(value: Any, default: bool = False) -> bool:
    """读面旗标：只有真 True 读真（is_downloadable/
    has_more/email_verified="false" 此前原样骑行读真）。"""
    if value is None:
        return default
    return value is True


def dbx_count_value(value: Any) -> int:
    return max(0, crm_int_value(value))


def dbx_dict_value(value: Any) -> dict:
    if type(value) is not dict:
        return {}
    copied = clean_export_value(value)
    return copied if type(copied) is dict else {}


def dbx_cursor_value(value: Any) -> Optional[str]:
    text = dbx_id_value(value)
    return text or None


def dbx_doc_ids_value(value: Any) -> list:
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple):
        return []
    out = []
    for item in value[:1000]:
        text = dbx_id_value(item)
        if text and text not in out:
            out.append(text)
    return out


def dbx_entries(result: Any, key: str = "entries") -> list:
    """应答行表：坏行跳过不崩整表；行须 dict 且带
    id 或 name 之一（此前 "bad" 行 AttributeError 崩
    整表、容器 id/name 原样骑行）。"""
    if type(result) is not dict or type(key) is not str:
        return []
    rows = result.get(key)
    if type(rows) is not list:
        return []
    out = []
    for row in rows[:1000]:
        if type(row) is not dict:
            continue
        if dbx_id_value(row.get("id")) \
                or dbx_text_value(row.get("name")):
            # 清洗副本：secret 键值不骑行、活别名不回源行
            cleaned = clean_export_value(row)
            if type(cleaned) is dict:
                out.append(cleaned)
    return out
