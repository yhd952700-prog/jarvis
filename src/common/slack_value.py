"""Slack 面判定唯一权威（slack-check 20261226）。

message/user/channel/history/webhook/interactive 的写面
形状与读面解析同走本模块。通用布尔/计数/游标/邮箱/
深拷贝判定委托 crm_value 既有权威，不重判；配置形状
归 integration_value。垃圾写形状抛 ValueError，零调用
拒绝；读面垃圾清洗读空/跳过坏行，绝不崩整表、绝不
repr 身份骑行、假值字符串绝不读真、javascript: 链接
绝不骑行、extra 绝不覆盖具名字段或漏入审批单。
"""
from __future__ import annotations

import json
import unicodedata
from typing import Any, Optional
from urllib.parse import urlsplit

from src.common.crm_value import (
    crm_cursor_or_none, crm_deep_copy, crm_email_or_raise,
    crm_limit_or_raise, crm_retry_after,
)

__all__ = [
    "crm_cursor_or_none", "crm_deep_copy",
    "crm_email_or_raise", "crm_limit_or_raise",
    "crm_retry_after",
    "slk_bool_value", "slk_channel_or_raise",
    "slk_dict_value", "slk_enum_or_raise",
    "slk_extra_or_raise", "slk_id_or_raise",
    "slk_id_value", "slk_items_or_raise",
    "slk_json_or_raise", "slk_list_or_raise",
    "slk_page", "slk_text_or_raise", "slk_text_value",
    "slk_ts_or_raise", "slk_ts_value",
    "slk_url_or_raise", "slk_url_value",
    "slk_user_row",
]

_RESERVED = {
    "channel", "text", "blocks", "attachments",
    "thread_ts", "user", "approval_id", "ts",
}


def _clean(value: Any, limit: int,
           multiline: bool = False) -> Optional[str]:
    if not isinstance(value, str):
        return None
    text = value if multiline else value.strip()
    if not text.strip() or len(text) > limit:
        return None
    allowed = "\n\t\r" if multiline else ""
    if any(unicodedata.category(ch) in ("Cc", "Cs", "Cf")
           and ch not in allowed for ch in text):
        return None
    return text


def slk_text_or_raise(value: Any, what: str,
                      limit: int = 40000,
                      multiline: bool = True,
                      allow_empty: bool = False) -> str:
    if allow_empty and value == "":
        return ""
    text = _clean(value, limit, multiline)
    if text is None:
        raise ValueError(f"invalid slack {what}")
    return text


def slk_text_value(value: Any, limit: int = 40000) -> str:
    if not isinstance(value, str):
        return ""
    text = value[:limit]
    if any(unicodedata.category(ch) in ("Cc", "Cs", "Cf")
           and ch not in "\n\t\r" for ch in text):
        return ""
    return text


def slk_id_or_raise(value: Any, what: str = "id") -> str:
    """user/team/file id 与 webhook 名：单行无空白无斜杠
    （此前 list id repr 照发、list webhook 名 unhashable
    崩）。"""
    text = _clean(value, 256)
    if text is None or any(
            ch.isspace() or ch in "/\\" for ch in text):
        raise ValueError(f"invalid slack {what}")
    return text


def slk_id_value(value: Any) -> str:
    try:
        return slk_id_or_raise(value)
    except ValueError:
        return ""


def slk_channel_or_raise(value: Any) -> str:
    """channel id 或 #频道名：单行无空白（此前 list
    channel 照发）。"""
    text = _clean(value, 256)
    if text is None or any(ch.isspace() for ch in text):
        raise ValueError("invalid slack channel")
    return text


def slk_ts_or_raise(value: Any, what: str = "ts") -> str:
    """消息 ts/thread_ts/oldest/latest：数字点分形
    （此前 dict ts 照发）。"""
    text = _clean(value, 64)
    if text is None:
        raise ValueError(f"invalid slack {what}")
    parts = text.split(".")
    if len(parts) > 2 or not all(
            p.isdigit() for p in parts):
        raise ValueError(f"invalid slack {what}")
    return text


def slk_ts_value(value: Any) -> str:
    try:
        return slk_ts_or_raise(value)
    except ValueError:
        return ""


def slk_enum_or_raise(value: Any, enum_cls, what: str):
    # 写面只认枚举本体（channel_type="public_channel"
    # 此前 AttributeError 崩）。
    if isinstance(value, enum_cls):
        return value
    raise ValueError(f"invalid slack {what}")


def slk_url_or_raise(value: Any, what: str = "url") -> str:
    text = _clean(value, 2048)
    if text is None or any(ch.isspace() for ch in text):
        raise ValueError(f"invalid slack {what}")
    parts = urlsplit(text)
    if parts.scheme not in ("http", "https") \
            or not parts.hostname or parts.username \
            or parts.password:
        raise ValueError(f"invalid slack {what}")
    return text


def slk_url_value(value: Any) -> str:
    try:
        return slk_url_or_raise(value)
    except ValueError:
        return ""


def slk_json_or_raise(value: Any, what: str) -> Any:
    try:
        encoded = json.dumps(value, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            f"slack {what} not JSON serializable") from exc
    if len(encoded) > 1_000_000:
        raise ValueError(f"slack {what} exceeds size limit")
    return json.loads(encoded)


def slk_list_or_raise(value: Any, what: str) -> list:
    """blocks/attachments：list of dict 有界 JSON（此前
    任意形状照发）。"""
    if not isinstance(value, (list, tuple)) \
            or not value or len(value) > 100 \
            or not all(isinstance(v, dict) for v in value):
        raise ValueError(f"invalid slack {what}")
    return slk_json_or_raise(list(value), what)


def slk_extra_or_raise(value: Any) -> dict:
    """message extra：不得覆盖具名字段、approval_id
    不进载荷、未知键须标识形（此前 extra 覆盖 channel/
    text 且 approval_id 漏入载荷）。"""
    if value is None or value == {}:
        return {}
    if not isinstance(value, dict):
        raise ValueError("invalid slack extra")
    for key in value:
        if not isinstance(key, str) or key in _RESERVED \
                or not key.replace("_", "").isalnum():
            raise ValueError("invalid slack extra")
    return slk_json_or_raise(value, "extra")


def slk_items_or_raise(value: Any, what: str) -> list:
    """channels 列表：裸字符串是一个条目（此前字符串
    join 逐字拆成单字符频道）。"""
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, (list, tuple)) \
            or not value or len(value) > 100:
        raise ValueError(f"invalid slack {what}")
    return [slk_channel_or_raise(v) for v in value]


def slk_bool_value(value: Any, default: bool = False) -> bool:
    """读面旗标：只有真 True 读真（is_bot/is_admin/ok=
    "false" 此前原样骑行读真）。"""
    if value is None:
        return default
    return value is True


def slk_dict_value(value: Any) -> dict:
    if not isinstance(value, dict):
        return {}
    copied = crm_deep_copy(value)
    return copied if isinstance(copied, dict) else {}


def slk_page(data: Any, key: str) -> tuple:
    """列表页读面：坏行跳过不崩整表，cursor 容器读
    None（此前 members 坏行崩、cursor 123 骑行）。"""
    if not isinstance(data, dict):
        return [], None
    rows = data.get(key)
    out = []
    if isinstance(rows, list):
        out = [r for r in rows[:1000]
               if isinstance(r, dict)]
    meta = data.get("response_metadata")
    cursor = None
    if isinstance(meta, dict):
        raw = meta.get("next_cursor")
        if isinstance(raw, str) and raw.strip():
            cursor = crm_cursor_or_none(raw)
    return out, cursor


def slk_user_row(member: Any) -> Optional[dict]:
    """users 行清洗：无合法 id 行跳过，profile 垃圾读
    空，旗标只有真 True，avatar javascript: 不骑行，
    extra 深拷贝。"""
    if not isinstance(member, dict):
        return None
    uid = slk_id_value(member.get("id"))
    if not uid:
        return None
    profile = member.get("profile")
    if not isinstance(profile, dict):
        profile = {}
    email = profile.get("email")
    return {
        "id": uid,
        "name": slk_text_value(member.get("name"), 256),
        "real_name": slk_text_value(
            profile.get("real_name"), 256),
        "email": email if isinstance(email, str)
        and "@" in email else "",
        "is_bot": member.get("is_bot") is True,
        "is_admin": member.get("is_admin") is True,
        "avatar_url": slk_url_value(
            profile.get("image_512")),
        "team_id": slk_id_value(member.get("team_id")),
        "extra": slk_dict_value(member),
    }
