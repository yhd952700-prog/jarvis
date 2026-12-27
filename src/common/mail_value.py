"""邮件适配器形状判定唯一权威（mail-check-b 20261226）。

Brevo 事务邮件面入参/出参同走本模块；通用判定委托
crm_value，不重判。垃圾形状抛 ValueError（零调用），
读面清洗不崩、不 repr 骑行、旗标只认真 True。
"""
from __future__ import annotations

import json
import unicodedata
from typing import Any, Optional
from urllib.parse import urlsplit

from src.common.crm_value import (
    crm_bool_or_raise, crm_email_or_raise, crm_int_value,
    crm_limit_or_raise, crm_offset_or_raise, crm_text_value,
)

_MAX_RECIPIENTS = 100
_MAX_SUBJECT = 998
_MAX_BODY = 200_000
_RESERVED = {
    "approval_id", "to", "cc", "bcc", "sender", "subject",
    "htmlContent", "textContent", "replyTo", "attachment",
    "headers", "params", "templateId", "tags", "scheduledAt",
    "email", "attributes", "listIds", "unlinkListIds",
    "updateEnabled", "emailBlacklisted", "smsBlacklisted",
    "url", "events", "description", "type", "name",
    "recipients", "folderId", "fileBody", "fileUrl",
    "limit", "offset", "sort", "status", "startDate", "endDate",
    "tag", "email", "messageId", "event", "phoneNumber",
}


def _no_format(text: str, what: str) -> str:
    if any(unicodedata.category(ch) in ("Cc", "Cs", "Cf")
           for ch in text):
        raise ValueError(f"invalid mail {what}")
    return text


def mail_email_or_raise(value: Any) -> str:
    return _no_format(crm_email_or_raise(value), "email")


def mail_name_or_raise(value: Any, what: str = "name") -> str:
    if value is None or value == "":
        return ""
    if not isinstance(value, str):
        raise ValueError(f"invalid mail {what}")
    if len(value.strip()) > 255:
        raise ValueError(f"invalid mail {what}")
    return _no_format(value.strip(), what)


def mail_subject_or_raise(value: Any, required: bool = False) -> str:
    if value is None or value == "":
        if required:
            raise ValueError("invalid mail subject")
        return ""
    if not isinstance(value, str) or len(value) > _MAX_SUBJECT:
        raise ValueError("invalid mail subject")
    return _no_format(value, "subject")


def mail_body_or_raise(value: Any, what: str = "body") -> str:
    if value is None or value == "":
        return ""
    if not isinstance(value, str) or len(value) > _MAX_BODY:
        raise ValueError(f"invalid mail {what}")
    if any(unicodedata.category(ch) in ("Cs",)
           or (unicodedata.category(ch) == "Cc"
               and ch not in "\n\t\r") for ch in value):
        raise ValueError(f"invalid mail {what}")
    return value


def mail_recipient_or_raise(value: Any) -> dict:
    email = getattr(value, "email", None)
    name = getattr(value, "name", "")
    if isinstance(value, dict):
        email, name = value.get("email"), value.get("name", "")
    return {"email": mail_email_or_raise(email),
            "name": mail_name_or_raise(name)}


def mail_recipients_or_raise(value: Any, what: str,
                             required: bool = False) -> list:
    if value is None or value == []:
        if required:
            raise ValueError(f"invalid mail {what}")
        return []
    if not isinstance(value, (list, tuple)) \
            or len(value) > _MAX_RECIPIENTS:
        raise ValueError(f"invalid mail {what}")
    return [mail_recipient_or_raise(v) for v in value]


def mail_extra_or_raise(value: Any) -> dict:
    """extra/kwargs：保留键（覆盖/审批单漏入）一律拒绝。"""
    if value is None or value == {}:
        return {}
    if not isinstance(value, dict):
        raise ValueError("invalid mail extra")
    if set(value) & _RESERVED:
        raise ValueError("invalid mail extra reserved key")
    try:
        encoded = json.dumps(value, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise ValueError("mail extra not JSON serializable") from exc
    if len(encoded) > 100_000:
        raise ValueError("mail extra exceeds size limit")
    return json.loads(encoded)


def mail_flag_or_raise(value: Any, what: str) -> bool:
    return crm_bool_or_raise(value, what)


def mail_limit_or_raise(value: Any, maximum: int = 500) -> int:
    return crm_limit_or_raise(value, maximum)


def mail_offset_or_raise(value: Any) -> int:
    return crm_offset_or_raise(value)


def mail_id_or_raise(value: Any, what: str = "id") -> int:
    if isinstance(value, bool) or not isinstance(value, int) \
            or value <= 0:
        raise ValueError(f"invalid mail {what}")
    return value


def mail_id_list_or_raise(value: Any, what: str = "list_ids") -> list:
    if value is None or value == []:
        return []
    if not isinstance(value, (list, tuple)) or len(value) > 500:
        raise ValueError(f"invalid mail {what}")
    return [mail_id_or_raise(v, what) for v in value]


def mail_str_list_or_raise(value: Any, what: str,
                           allowed: Optional[set] = None) -> list:
    if value is None or value == []:
        return []
    if not isinstance(value, (list, tuple)) or len(value) > 100:
        raise ValueError(f"invalid mail {what}")
    out = []
    for v in value:
        if not isinstance(v, str) or not v.strip() \
                or len(v) > 128:
            raise ValueError(f"invalid mail {what}")
        item = _no_format(v.strip(), what)
        if allowed is not None and item not in allowed:
            raise ValueError(f"invalid mail {what}")
        out.append(item)
    return out


def mail_headers_or_raise(value: Any) -> dict:
    if value is None or value == {}:
        return {}
    if not isinstance(value, dict) or len(value) > 50:
        raise ValueError("invalid mail headers")
    out = {}
    for k, v in value.items():
        if not isinstance(k, str) or not k.strip() \
                or any(ch.isspace() or ch == ":" for ch in k):
            raise ValueError("invalid mail headers")
        if not isinstance(v, str) or len(v) > 998:
            raise ValueError("invalid mail headers")
        out[_no_format(k.strip(), "headers")] = \
            _no_format(v, "headers")
    return out


def mail_url_or_raise(value: Any, what: str = "url") -> str:
    if not isinstance(value, str) or len(value) > 2048 \
            or any(ch.isspace() for ch in value):
        raise ValueError(f"invalid mail {what}")
    text = _no_format(value.strip(), what)
    parts = urlsplit(text)
    if parts.scheme != "https" or not parts.hostname \
            or parts.username or parts.password:
        raise ValueError(f"invalid mail {what}")
    return text


def mail_text_or_raise(value: Any, what: str,
                       limit: int = 1000) -> str:
    if not isinstance(value, str) or not value.strip() \
            or len(value) > limit:
        raise ValueError(f"invalid mail {what}")
    return _no_format(value.strip(), what)


def mail_optional_text_or_raise(value: Any, what: str,
                                limit: int = 1000) -> str:
    if value is None or value == "":
        return ""
    return mail_text_or_raise(value, what, limit)


# ---- 读面清洗（不崩、不骑行） ----

def mail_text_value(value: Any, limit: int = 10000) -> str:
    return crm_text_value(value, limit)


def mail_int_value(value: Any) -> int:
    return crm_int_value(value)


def mail_flag_value(value: Any) -> bool:
    return value is True


def mail_id_list_value(value: Any) -> list:
    if not isinstance(value, (list, tuple)):
        return []
    return [v for v in value
            if isinstance(v, int) and not isinstance(v, bool)
            and v > 0][:500]


def mail_str_list_value(value: Any) -> list:
    if not isinstance(value, (list, tuple)):
        return []
    return [v for v in value if isinstance(v, str)][:100]


def mail_rows(data: Any, key: str) -> list:
    if not isinstance(data, dict):
        return []
    rows = data.get(key)
    if not isinstance(rows, (list, tuple)):
        return []
    return [r for r in rows if isinstance(r, dict)][:1000]


def mail_dict_value(value: Any) -> dict:
    if not isinstance(value, dict):
        return {}
    try:
        return json.loads(json.dumps(value, allow_nan=False))
    except (TypeError, ValueError):
        return {}


def mail_email_value(value: Any) -> str:
    try:
        return mail_email_or_raise(value)
    except ValueError:
        return ""


def mail_json_or_raise(value: Any, what: str) -> Any:
    try:
        encoded = json.dumps(value, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            f"mail {what} not JSON serializable") from exc
    if len(encoded) > 1_000_000:
        raise ValueError(f"mail {what} exceeds size limit")
    return json.loads(encoded)


def mail_date_or_raise(value: Any, what: str = "date") -> str:
    text = mail_text_or_raise(value, what, 64)
    if any(ch.isspace() for ch in text):
        raise ValueError(f"invalid mail {what}")
    return text
