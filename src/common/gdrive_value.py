"""Google Drive 面判定唯一权威（gdrive-check 20261226）。

只读客户端的写面形状（token/file id/query/page_size/
max_chars）与读面解析（files 行、文件元数据、连接状态）
同走本模块。通用 id 判定委托 crm_value 既有权威，不
重判。垃圾写形状抛 ValueError 零调用拒绝；读面垃圾
清洗/跳过坏行，绝不崩整表、绝不 repr 身份骑行、裸串
 scopes 绝不子串命中只读。
"""
from __future__ import annotations

import unicodedata
from typing import Any, Dict, List, Optional

from src.common.crm_value import crm_id_or_raise
from src.common.redaction import contains_secret
from src.common.policy_value import CONTROL_FORMAT_SURROGATE_CATEGORIES

__all__ = [
    "gd_file_row", "gd_files", "gd_id_or_raise",
    "gd_max_chars_or_raise", "gd_page_size_or_raise",
    "gd_query_or_raise", "gd_status_entry", "gd_token_value",
]

_MAX_SIZE = 10 ** 15


def _clean(value: Any, limit: int,
           allow_secret: bool = False) -> Optional[str]:
    # exact str：evil 子类 strip() 钩子造 secret 身份不跑
    # （drive-check-b）；secret 形名/id/query 不骑行，
    # token 本体是合法 secret 单独放行。
    if type(limit) is not int:
        return None
    if type(value) is not str:
        return None
    text = value.strip()
    if not text or len(text) > limit:
        return None
    if any(unicodedata.category(ch) in CONTROL_FORMAT_SURROGATE_CATEGORIES
           for ch in text):
        return None
    if allow_secret is not True and contains_secret(text):
        return None
    return text


def gd_token_value(value: Any) -> Optional[str]:
    """OAuth token：单行无空白文字，否则 None（未接通）。"""
    text = _clean(value, 8192, allow_secret=True)
    if text is None or any(ch.isspace() for ch in text):
        return None
    return text


def gd_id_or_raise(value: Any) -> str:
    if type(value) not in (str, int) or isinstance(value, bool):
        raise ValueError("invalid drive file_id")
    if type(value) is str and contains_secret(value.strip()):
        raise ValueError("invalid drive file_id")
    return crm_id_or_raise(value, "file_id")


def gd_query_or_raise(value: Any) -> str:
    if value is None or (type(value) is str and value == ""):
        return ""
    text = _clean(value, 2000)
    if text is None:
        raise ValueError("invalid drive query")
    return text


def gd_page_size_or_raise(value: Any) -> int:
    if type(value) is not int:
        raise ValueError("invalid drive page_size")
    return max(1, min(value, 100))


def gd_max_chars_or_raise(value: Any) -> int:
    if type(value) is not int or value < 0:
        raise ValueError("invalid drive max_chars")
    return min(value, 2_000_000)


def _size_value(value: Any) -> Optional[int]:
    if type(value) is int:
        return value if 0 <= value <= _MAX_SIZE else None
    if type(value) is str and value.strip().isdecimal() \
            and len(value.strip()) <= 16:
        parsed = int(value.strip())
        return parsed if parsed <= _MAX_SIZE else None
    return None


def gd_file_row(data: Any,
                fallback_id: str = "") -> Optional[Dict[str, Any]]:
    if type(data) is not dict:
        return None
    if type(fallback_id) is not str or contains_secret(fallback_id):
        fallback_id = ""
    file_id = _clean(data.get("id"), 320) or fallback_id
    if not file_id or any(ch.isspace() or ch in "/\\"
                          for ch in file_id):
        return None
    return {
        "id": file_id,
        "name": _clean(data.get("name"), 1024) or "",
        "mime_type": _clean(data.get("mimeType"), 255) or "",
        "size": _size_value(data.get("size")),
        "modified_time": _clean(data.get("modifiedTime"), 64) or "",
    }


def gd_files(payload: Any) -> List[Dict[str, Any]]:
    if type(payload) is not dict:
        return []
    rows = payload.get("files")
    if type(rows) is not list:
        return []
    out = []
    for row in rows[:1000]:
        cleaned = gd_file_row(row)
        if cleaned is not None:
            out.append(cleaned)
    return out


def _str_list(value: Any, limit: int) -> List[str]:
    if type(value) is not list:
        return []
    out: List[str] = []
    seen = set()
    for item in value[:1000]:
        text = _clean(item, limit)
        if text is not None and text not in seen:
            seen.add(text)
            out.append(text)
            if len(out) >= 100:
                break
    return out


def gd_status_entry(entry: Any,
                    readonly_scope: str) -> Dict[str, Any]:
    data = entry if type(entry) is dict else {}
    if type(readonly_scope) is not str:
        readonly_scope = ""
    status = _clean(data.get("status"), 64) or "not_connected"
    scopes = _str_list(data.get("scopes"), 512)
    return {
        "connected": status == "connected",
        "status": status,
        "scopes": scopes,
        "readonly": readonly_scope in scopes,
        "visible_bots": _str_list(data.get("visible_bots"), 320),
    }
