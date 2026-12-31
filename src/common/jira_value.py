"""Jira 面判定唯一权威（jira-check 20261226）。

议题/项目/用户/冲刺/看板/评论/附件的写面形状与读面解析
同走本模块。通用文字/计数/深拷贝/Retry-After/超时判定委托
crm_value 既有权威，不重判；路径段转义归 path_quote。
垃圾写形状抛 ValueError（生产面映射 config_error），零调用
拒绝；读面垃圾清洗读空，绝不崩整表、绝不 repr 身份骑行。
"""
from __future__ import annotations

from src.common.policy_value import HTTP_SCHEMES

import json
import re
import unicodedata
from datetime import date
from typing import Any, Optional
from urllib.parse import urlsplit

from src.common.policy_value import finite_number_or_none as _finite_number_or_none
from src.common.policy_value import CONTROL_SURROGATE_CATEGORIES
from src.common.crm_value import (
    crm_bool_or_raise, crm_config_text, crm_config_timeout,
    crm_config_token, crm_deep_copy, crm_float_value, crm_int_value,
    crm_limit_or_raise, crm_offset_or_raise, crm_retry_after,
    crm_text_value, crm_total_value,
)
from src.common.crm_value import (
    cleaned_text_or_raise,
)

__all__ = [
    "crm_bool_or_raise", "crm_config_text", "crm_config_timeout",
    "crm_config_token", "crm_deep_copy", "crm_float_value",
    "crm_int_value", "crm_limit_or_raise", "crm_offset_or_raise",
    "crm_retry_after", "crm_text_value", "crm_total_value",
    "jira_account_id_or_raise", "jira_adf_text", "jira_base_url",
    "jira_board_type_or_none", "jira_custom_fields_or_raise",
    "jira_date_or_raise", "jira_fields_or_none",
    "jira_issue_key_or_raise", "jira_labels_or_none",
    "jira_name_list_or_none", "jira_optional_text_or_raise",
    "jira_positive_id_or_raise", "jira_project_key_or_raise",
    "jira_extra_value", "jira_identity_ok", "jira_rows",
    "jira_sprint_name", "jira_sprint_state_or_none", "jira_url_value",
    "jira_story_points_or_raise", "jira_text_or_raise",
    "jira_transition_fields_or_raise",
]

_PROJECT_KEY = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,63}$")
_ISSUE_KEY = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,63}-\d{1,18}$")
_ACCOUNT_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:@+\-]{0,254}$")
_FIELD_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_.]{0,127}$")
_CUSTOM_FIELD = re.compile(r"^customfield_\d{1,18}$")
_LABEL = re.compile(r"^[^\s]{1,255}$")
_MAX_ITEMS = 200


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
    if any(unicodedata.category(ch) in CONTROL_SURROGATE_CATEGORIES
           and ch not in allowed for ch in text):
        return None
    return text


def jira_text_or_raise(value: Any, what: str, limit: int = 255,
                       multiline: bool = False) -> str:
    return cleaned_text_or_raise(_clean(value, limit, multiline), "jira", what)


def jira_optional_text_or_raise(value: Any, what: str,
                                limit: int = 255,
                                multiline: bool = False) -> str:
    if value is None or (type(value) is str and value == ""):
        return ""
    return jira_text_or_raise(value, what, limit, multiline)


def jira_project_key_or_raise(value: Any) -> str:
    text = _clean(value, 64)
    if text is None or not _PROJECT_KEY.match(text):
        raise ValueError("invalid jira project_key")
    return text


def jira_issue_key_or_raise(value: Any) -> str:
    text = _clean(value, 96)
    if text is None or not _ISSUE_KEY.match(text):
        raise ValueError("invalid jira issue_key")
    return text


def jira_account_id_or_raise(value: Any,
                             what: str = "account_id") -> str:
    text = _clean(value, 255)
    if text is None or not _ACCOUNT_ID.match(text):
        raise ValueError(f"invalid jira {what}")
    return text


def jira_positive_id_or_raise(value: Any, what: str = "id") -> int:
    """看板/冲刺 id：真正整数或纯数字串，bool/垃圾拒绝。"""
    if type(value) is bool:
        raise ValueError(f"invalid jira {what}")
    if isinstance(value, int):
        number = value
    elif type(value) is str and value.strip().isdecimal() and len(value.strip()) <= 18:
        number = int(value.strip())
    else:
        raise ValueError(f"invalid jira {what}")
    if not 1 <= number <= 10 ** 15:
        raise ValueError(f"invalid jira {what}")
    return number


def jira_date_or_raise(value: Any, what: str = "date") -> str:
    text = _clean(value, 64)
    if text is None:
        raise ValueError(f"invalid jira {what}")
    # 日期字段只认 YYYY-MM-DD 真日期；冲刺时刻另认 ISO 日期段。
    head = text[:10]
    try:
        parsed = date.fromisoformat(head)
    except ValueError:
        raise ValueError(f"invalid jira {what}") from None
    if parsed.isoformat() != head:
        raise ValueError(f"invalid jira {what}")
    if len(text) > 10 and text[10] not in "T ":
        raise ValueError(f"invalid jira {what}")
    return text


def jira_story_points_or_raise(value: Any) -> float:
    number = _finite_number_or_none(value)
    if number is None or not 0 <= number <= 10 ** 6:
        raise ValueError("invalid jira story_points")
    return number


def _string_list(value: Any, what: str, pattern: re.Pattern,
                 limit: int = 255) -> Optional[list]:
    if value is None:
        return None
    if type(value) is str:
        value = [value]  # 裸字符串是一个条目，绝不逐字拆
    if type(value) not in (list, tuple) \
            or len(value) > _MAX_ITEMS:
        raise ValueError(f"invalid jira {what}")
    out = []
    for item in value:
        text = _clean(item, limit)
        if text is None or not pattern.match(text):
            raise ValueError(f"invalid jira {what}")
        if text not in out:
            out.append(text)
    return out


def jira_labels_or_none(value: Any) -> Optional[list]:
    return _string_list(value, "labels", _LABEL)


def jira_name_list_or_none(value: Any,
                           what: str = "components") -> Optional[list]:
    return _string_list(value, what, re.compile(r"^.{1,255}$"))


def jira_fields_or_none(value: Any) -> Optional[list]:
    return _string_list(value, "fields", _FIELD_NAME, 128)


def _json_bounded(value: Any, what: str) -> Any:
    try:
        encoded = json.dumps(value, allow_nan=False)
    except Exception:
        raise ValueError(f"invalid jira {what}") from None
    if len(encoded) > 100000:
        raise ValueError(f"invalid jira {what}")
    return json.loads(encoded)


def jira_custom_fields_or_raise(value: Any) -> dict:
    """custom_fields 只认 customfield_<数字>，绝不覆盖具名字段
    （summary/project 此前可被 custom_fields 静默改写）。"""
    if value is None:
        return {}
    if not isinstance(value, dict) or len(value) > _MAX_ITEMS:
        raise ValueError("invalid jira custom_fields")
    out = {}
    for key, item in value.items():
        if not type(key) is str or not _CUSTOM_FIELD.match(key):
            raise ValueError("invalid jira custom_fields")
        out[key] = _json_bounded(item, "custom_fields")
    return out


_TRANSITION_FORBIDDEN = {"project", "issuetype", "key", "id", "self"}


def jira_transition_fields_or_raise(value: Any) -> dict:
    """转场字段：项目/类型/身份不可经转场偷换（此前 project
    可静默改写议题归属）。"""
    if value is None:
        return {}
    if type(value) is not dict or len(value) > _MAX_ITEMS:
        raise ValueError("invalid jira transition fields")
    out = {}
    for key, item in value.items():
        if type(key) is not str or not _FIELD_NAME.match(key) \
                or key in _TRANSITION_FORBIDDEN:
            raise ValueError("invalid jira transition fields")
        out[key] = _json_bounded(item, "transition fields")
    return out


def jira_url_value(value: Any) -> str:
    """读面 URL 只认 http(s) 有 host 无 userinfo；javascript:/data:
    此前原样骑行进看板/附件/头像链接。"""
    text = _clean(value, 2048)
    if text is None or any(ch.isspace() for ch in text):
        return ""
    try:
        parts = urlsplit(text)
    except ValueError:
        return ""
    if parts.scheme not in HTTP_SCHEMES or not parts.hostname \
            or parts.username or parts.password:
        return ""
    return text


def jira_extra_value(value: Any) -> dict:
    """extra 深拷贝并剔敏感键（approval_id/token 此前原样落记录）。"""
    from src.common.excerpt_value import clean_extra
    copied = crm_deep_copy(value)
    return clean_extra(copied) if isinstance(copied, dict) else {}


def jira_identity_ok(value: Any) -> bool:
    """connect 身份：myself 须带合法 accountId，空 dict 此前
    读成 CONNECTED 假身份。"""
    if not type(value) is dict:
        return False
    try:
        jira_account_id_or_raise(value.get("accountId"))
    except ValueError:
        return False
    return True


def jira_sprint_name(fields: Any) -> str:
    """议题冲刺名：customfield_10020 列表/ dict /裸串形状清洗，
    此前 sprint 恒空。"""
    if not type(fields) is dict:
        return ""
    raw = fields.get("customfield_10020")
    if type(raw) is list:
        for row in raw[:50]:
            if type(row) is dict:
                name = crm_text_value(row.get("name"), 255)
                if name:
                    return name
        return ""
    if type(raw) is dict:
        return crm_text_value(raw.get("name"), 255)
    return crm_text_value(raw, 255)


def jira_board_type_or_none(value: Any) -> Optional[str]:
    if value is None or (type(value) is str and value == ""):
        return None
    text = _clean(value, 32)
    if text is None or text.lower() not in ("scrum", "kanban"):
        raise ValueError("invalid jira board_type")
    return text.lower()


def jira_sprint_state_or_none(value: Any) -> Optional[str]:
    if value is None or (type(value) is str and value == ""):
        return None
    text = _clean(value, 32)
    if text is None or text.lower() not in ("active", "closed",
                                            "future"):
        raise ValueError("invalid jira sprint state")
    return text.lower()


def jira_base_url(value: Any) -> str:
    """配置 base_url：只认 http(s) 有 host 无 userinfo；Jira 无
    官方默认实例，垃圾拒绝（list 此前 AttributeError 崩、
    javascript: 此前原样骑行）。"""
    text = _clean(value, 2048)
    if text is None or any(ch.isspace() for ch in text):
        raise ValueError("Jira adapter requires base_url configuration")
    try:
        parts = urlsplit(text)
    except ValueError:
        raise ValueError(
            "Jira adapter requires base_url configuration") from None
    if parts.scheme not in HTTP_SCHEMES or not parts.hostname \
            or parts.username or parts.password:
        raise ValueError("Jira adapter requires base_url configuration")
    return text if text.endswith("/") else text + "/"


def jira_rows(data: Any, key: Optional[str] = None) -> list:
    """列表读面：坏行跳过，容器垃圾读空表不崩整表。"""
    if key is not None and type(key) is not str:
        return []
    rows = data.get(key) if key is not None and isinstance(data, dict) \
        else data
    if type(rows) is not list:
        return []
    return [r for r in rows if isinstance(r, dict)]


def jira_adf_text(value: Any) -> str:
    """ADF 正文提取：嵌套垃圾跳过，只收真文字段。"""
    if type(value) is str:
        return value[:100000]
    if not type(value) is dict:
        return ""
    parts = []

    def walk(node: Any, depth: int) -> None:
        if depth > 20 or len(parts) > 1000:
            return
        if type(node) is dict:
            text = node.get("text")
            if type(text) is str and text:
                parts.append(text[:10000])
            content = node.get("content")
            if type(content) is list:
                for child in content[:1000]:
                    walk(child, depth + 1)
        elif type(node) is list:
            for child in node[:1000]:
                walk(child, depth + 1)

    walk(value, 0)
    return " ".join(parts)[:100000]
