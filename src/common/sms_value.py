"""短信形状判定唯一权威（sms-check 20261226）。

Brevo SMS 面入参/出参同走本模块；通用判定委托 mail_value，
不重判。垃圾形状抛 ValueError（零调用），读面清洗不崩、
不 repr 骑行、敏感键不骑行。
"""
from __future__ import annotations

import json
import math
import re
import unicodedata
from datetime import datetime, timezone
from typing import Any

from src.common.policy_value import finite_number_or_none as _finite_number_or_none
from src.common.policy_value import FORMAT_SURROGATE_CATEGORIES
from src.common.mail_value import (
    mail_int_value, mail_optional_text_or_raise, mail_text_or_raise,
    mail_text_value, mail_url_or_raise,
)

_SENSITIVE = {"approval_id", "api_key", "apikey", "access_token",
              "password", "secret", "token"}
_EVENTS = {"sent", "delivered", "answered", "soft_bounce",
           "hard_bounce", "unsubscribed", "rejected", "not_delivered"}


def sms_sender_or_raise(value: Any) -> str:
    return mail_text_or_raise(value, "sender", 64)


def sms_recipient_or_raise(value: Any) -> str:
    """SMS 收件人须严格 E.164：+ 开头、国码首位非 0。"""
    text = mail_text_or_raise(value, "recipient", 32)
    if not re.fullmatch(r"\+[1-9][0-9]{6,14}", text):
        raise ValueError("invalid sms recipient")
    return text


def sms_content_or_raise(value: Any) -> str:
    if type(value) is not str or len(value) > 1600:
        raise ValueError("invalid sms content")
    if any(unicodedata.category(ch) in FORMAT_SURROGATE_CATEGORIES
           or (unicodedata.category(ch) == "Cc"
               and ch not in "\n\t\r") for ch in value):
        raise ValueError("invalid sms content")
    if not value.strip():
        raise ValueError("invalid sms content")
    return value


def sms_type_or_raise(value: Any) -> str:
    if type(value) is not str or value not in ("transactional", "marketing"):
        raise ValueError("invalid sms type")
    return value


def sms_tag_or_raise(value: Any) -> str:
    return mail_optional_text_or_raise(value, "tag", 128)


def sms_web_url_or_raise(value: Any) -> str:
    if value is None or (type(value) is str and value == ""):
        return ""
    return mail_url_or_raise(value, "web_url")


def sms_scheduled_or_raise(value: Any) -> str:
    if value is None or (type(value) is str and value == ""):
        return ""
    text = mail_text_or_raise(value, "scheduled_at", 64)
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("invalid sms scheduled_at") from exc
    if parsed.tzinfo is None or parsed <= datetime.now(timezone.utc):
        raise ValueError("invalid sms scheduled_at")
    return text


def _strip_sensitive(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: _strip_sensitive(v) for k, v in value.items()
                if not (isinstance(k, str)
                        and k.lower() in _SENSITIVE)}
    if type(value) is list:
        return [_strip_sensitive(v) for v in value]
    return value


def sms_extra_value(value: Any) -> dict:
    if not isinstance(value, dict):
        return {}
    try:
        clean = json.loads(json.dumps(value, allow_nan=False))
        return _strip_sensitive(clean)
    except Exception:
        return {}


def sms_count_or_raise(value: Any, what: str) -> int:
    if type(value) is not int \
            or value < 0:
        raise ValueError(f"invalid sms {what}")
    return value


def sms_credits_or_raise(value: Any) -> float:
    number = _finite_number_or_none(value)
    if number is None or number < 0:
        raise ValueError("invalid sms remaining_credits")
    return number


def sms_response_fields(result: Any) -> dict:
    """发送回执读面清洗：负数/垃圾读 0，敏感键不骑行。"""
    if type(result) is not dict:
        raise ValueError("invalid sms response")
    credits = result.get("remainingCredits")
    return {
        "reference": mail_text_value(result.get("reference"), 512),
        "message_id": max(0, mail_int_value(result.get("messageId"))),
        "sms_count": max(0, mail_int_value(result.get("smsCount"))),
        "used_credits": max(0, mail_int_value(result.get("usedCredits"))),
        "remaining_credits": float(credits)
        if isinstance(credits, (int, float))
        and not isinstance(credits, bool)
        and math.isfinite(credits)
        and credits >= 0
        else 0.0,
        "extra": sms_extra_value(result),
    }


def sms_events_value(result: Any) -> dict:
    """事件历史读面清洗：坏行丢弃，字段白名单标量。"""
    if type(result) is not dict:
        return {"events": [], "count": 0}
    rows = result.get("events")
    events = []
    if type(rows) in (list, tuple):
        for row in rows[:1000]:
            if type(row) is not dict:
                continue
            event = row.get("event")
            phone = row.get("phoneNumber")
            if event not in _EVENTS:
                continue
            try:
                phone = sms_recipient_or_raise(phone)
            except ValueError:
                continue
            events.append({
                "phoneNumber": phone,
                "event": event,
                "messageId": max(
                    0, mail_int_value(row.get("messageId"))),
                "reference": mail_text_value(
                    row.get("reference"), 512),
                "date": mail_text_value(row.get("date"), 128),
                "tag": mail_text_value(row.get("tag"), 128),
            })
    return {"events": events,
            "count": max(0, mail_int_value(result.get("count")))}
