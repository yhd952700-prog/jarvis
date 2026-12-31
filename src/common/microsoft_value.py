"""Microsoft 面判定唯一权威（microsoft-check 20261226）。

Teams 会议链接提取的文本形状与会后整理（wrapup）存储形状同走
本模块；备注判定仍委托 note_value。垃圾写形状抛 ValueError
拒绝；读面垃圾清洗/跳过坏行，绝不崩、绝不 repr 身份骑行、
裸串绝不逐字拆、额外字段不骑行出库。
"""
from __future__ import annotations
from src.common.policy_value import CONCRETE_PATH_TYPE_NAMES
from src.common.policy_value import CONTROL_SURROGATE_CATEGORIES

import os
import unicodedata
from typing import Any, Dict, List, Optional

__all__ = [
    "ms_clean_url", "ms_followups_or_raise", "ms_id_or_raise",
    "ms_id_or_none", "ms_link_text", "ms_path_or_raise",
    "ms_str_list_or_raise", "ms_text_or_raise", "ms_wrapup_row_clean",
]

_MAX_TEXT = 20000
_MAX_ITEM = 2000
_MAX_LIST = 200
_TRAILING = ").,;:!?'\"}>"


def _bad_chars(text: str) -> bool:
    return any(unicodedata.category(ch) in CONTROL_SURROGATE_CATEGORIES
               and ch not in "\n\r\t" for ch in text)


def ms_link_text(location: Any, description: Any) -> str:
    """链接提取文本：只认真字符串，容器/数字/字节读空不 repr。"""
    parts = []
    for value in (location, description):
        if type(value) is str and not _bad_chars(value):
            parts.append(value[:_MAX_TEXT])
    return "\n".join(parts)


def ms_clean_url(url: Any) -> str:
    if type(url) is not str:
        return ""
    return url.rstrip(_TRAILING)


def ms_id_or_none(value: Any) -> Optional[str]:
    if type(value) is not str:
        return None
    text = value.strip()
    if not text or len(text) > 500 or _bad_chars(text):
        return None
    return text


def ms_id_or_raise(value: Any, what: str = "event_id") -> str:
    text = ms_id_or_none(value)
    if text is None:
        raise ValueError(f"invalid microsoft {what}")
    return text


def ms_text_or_raise(value: Any, what: str, limit: int = _MAX_ITEM,
                     allow_empty: bool = False) -> str:
    if allow_empty is True and (value is None or (type(value) is str and value == "")):
        return ""
    if type(value) is not str or _bad_chars(value):
        raise ValueError(f"invalid microsoft {what}")
    text = value.strip()
    if (not text and allow_empty is not True) or type(limit) is not int \
            or len(text) > limit:
        raise ValueError(f"invalid microsoft {what}")
    return text


def ms_str_list_or_raise(value: Any, what: str) -> List[str]:
    if isinstance(value, (str, bytes)) or type(value) not in (list, tuple):
        raise ValueError(f"invalid microsoft {what}")
    if len(value) > _MAX_LIST:
        raise ValueError(f"invalid microsoft {what}")
    return [ms_text_or_raise(item, what) for item in value]


def _followup_clean(item: Any) -> Optional[Dict[str, str]]:
    if type(item) is not dict:
        return None
    title = item.get("title")
    if type(title) is not str or not title.strip() or _bad_chars(title):
        return None
    out = {"title": title.strip()[:_MAX_ITEM]}
    for key in ("assignee", "task_id"):
        val = item.get(key)
        if type(val) is str and val.strip() and not _bad_chars(val):
            out[key] = val.strip()[:500]
    return out


def ms_followups_or_raise(value: Any) -> List[Dict[str, str]]:
    if isinstance(value, (str, bytes, dict)) or type(value) not in (list, tuple) or len(value) > _MAX_LIST:
        raise ValueError("invalid microsoft follow_ups")
    out = []
    for item in value:
        clean = _followup_clean(item)
        if clean is None:
            raise ValueError("invalid microsoft follow_ups")
        out.append(clean)
    return out


def ms_path_or_raise(value: Any) -> str:
    if (type(value).__module__ == "pathlib" and type(value).__name__ in CONCRETE_PATH_TYPE_NAMES):
        value = os.fspath(value)
    if type(value) is not str or not value.strip() or _bad_chars(value):
        raise ValueError("invalid microsoft store path")
    return value


def _str_list_clean(value: Any) -> List[str]:
    if type(value) is not list:
        return []
    return [item.strip()[:_MAX_ITEM] for item in value
            if type(item) is str and item.strip()
            and not _bad_chars(item)][:_MAX_LIST]


def ms_wrapup_row_clean(data: Dict[str, Any]) -> Dict[str, Any]:
    """读面清洗：存量坏行白名单出库，bot_attended 恒 False。"""
    if type(data) is not dict:
        data = {}
    out = dict(data)
    out["decisions"] = _str_list_clean(data.get("decisions"))
    follow = data.get("follow_ups")
    out["follow_ups"] = [
        clean for clean in (_followup_clean(item) for item in follow)
        if clean is not None][:_MAX_LIST] if type(follow) is list else []
    out["task_ids"] = _str_list_clean(data.get("task_ids"))
    for key in ("title", "notes", "account_id"):
        val = data.get(key)
        out[key] = val if type(val) is str and not _bad_chars(val) else ""
    out["bot_attended"] = False
    return out
