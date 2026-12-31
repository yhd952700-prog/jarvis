"""邮件适配器形状判定唯一权威（mail-check-b 20261226）。

Brevo 事务邮件面入参/出参同走本模块；通用判定委托
crm_value，不重判。垃圾形状抛 ValueError（零调用），
读面清洗不崩、不 repr 骑行、旗标只认真 True。
"""
from __future__ import annotations

import binascii
import ipaddress
import json
import re
import unicodedata
from datetime import date, datetime
from typing import Any, Optional
from urllib.parse import urlsplit

from src.common.base64_codec import b64_decode
from src.common.crm_value import (
    crm_bool_or_raise, crm_email_or_raise, crm_int_value,
    crm_limit_or_raise, crm_offset_or_raise, crm_text_value,
)
from src.common.policy_value import true_bool, CONTROL_FORMAT_SURROGATE_CATEGORIES
from src.common.policy_value import true_bool as _true_bool
from src.common.policy_value import FORMAT_SURROGATE_CATEGORIES
mail_connected_value = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)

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
    if any(unicodedata.category(ch) in CONTROL_FORMAT_SURROGATE_CATEGORIES
           for ch in text):
        raise ValueError(f"invalid mail {what}")
    return text


def mail_email_or_raise(value: Any) -> str:
    return _no_format(crm_email_or_raise(value), "email")


def mail_name_or_raise(value: Any, what: str = "name") -> str:
    if value is None or (type(value) is str and value == ""):
        return ""
    if type(value) is not str:
        raise ValueError(f"invalid mail {what}")
    if len(value.strip()) > 255:
        raise ValueError(f"invalid mail {what}")
    return _no_format(value.strip(), what)


def mail_subject_or_raise(value: Any, required: bool = False) -> str:
    if value is None or (type(value) is str and value == ""):
        if required:
            raise ValueError("invalid mail subject")
        return ""
    if type(value) is not str or len(value) > _MAX_SUBJECT:
        raise ValueError("invalid mail subject")
    return _no_format(value, "subject")


def mail_body_or_raise(value: Any, what: str = "body") -> str:
    if value is None or (type(value) is str and value == ""):
        return ""
    if type(value) is not str or len(value) > _MAX_BODY:
        raise ValueError(f"invalid mail {what}")
    if any(unicodedata.category(ch) in ("Cs",)
           or (unicodedata.category(ch) == "Cc"
               and ch not in "\n\t\r") for ch in value):
        raise ValueError(f"invalid mail {what}")
    return value


def mail_recipient_or_raise(value: Any) -> dict:
    email = getattr(value, "email", None)
    name = getattr(value, "name", "")
    if type(value) is dict:
        email, name = value.get("email"), value.get("name", "")
    return {"email": mail_email_or_raise(email),
            "name": mail_name_or_raise(name)}


def mail_recipients_or_raise(value: Any, what: str,
                             required: bool = False) -> list:
    if value is None or (type(value) is list and not value):
        if required:
            raise ValueError(f"invalid mail {what}")
        return []
    if type(value) not in (list, tuple) \
            or len(value) > _MAX_RECIPIENTS:
        raise ValueError(f"invalid mail {what}")
    return [mail_recipient_or_raise(v) for v in value]


_SENSITIVE = {"approval_id", "api_key", "apikey", "access_token",
              "password", "secret", "token"}


def _reject_sensitive(value: Any, what: str,
                      _depth: int = 0) -> None:
    if _depth > 100:
        raise ValueError(f"invalid mail {what} too deep")
    if isinstance(value, (dict, list, str)) and type(value) not in (
            dict, list, tuple, str):
        raise ValueError(f"invalid mail {what} container subclass")
    if type(value) is dict:
        for k, v in value.items():
            if type(k) is str and k.lower() in _SENSITIVE:
                raise ValueError(f"invalid mail {what} sensitive key")
            _reject_sensitive(v, what, _depth + 1)
    elif type(value) in (list, tuple):
        for v in value:
            _reject_sensitive(v, what, _depth + 1)


def mail_extra_or_raise(value: Any) -> dict:
    """extra/kwargs：保留键（覆盖/审批单漏入）一律拒绝。"""
    if value is None or (type(value) is dict and not value):
        return {}
    if type(value) is not dict:
        raise ValueError("invalid mail extra")
    if set(value) & _RESERVED:
        raise ValueError("invalid mail extra reserved key")
    _reject_sensitive(value, "extra")
    try:
        encoded = json.dumps(value, allow_nan=False)
    except Exception as exc:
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
    if type(value) is not int \
            or value <= 0:
        raise ValueError(f"invalid mail {what}")
    return value


def mail_id_list_or_raise(value: Any, what: str = "list_ids") -> list:
    if value is None or (type(value) is list and not value):
        return []
    if type(value) not in (list, tuple) or len(value) > 500:
        raise ValueError(f"invalid mail {what}")
    return [mail_id_or_raise(v, what) for v in value]


def mail_str_list_or_raise(value: Any, what: str,
                           allowed: Optional[set] = None) -> list:
    if value is None or (type(value) is list and not value):
        return []
    if type(value) not in (list, tuple) or len(value) > 100:
        raise ValueError(f"invalid mail {what}")
    out = []
    for v in value:
        if type(v) is not str or not v.strip() \
                or len(v) > 128:
            raise ValueError(f"invalid mail {what}")
        item = _no_format(v.strip(), what)
        if allowed is not None and item not in allowed:
            raise ValueError(f"invalid mail {what}")
        out.append(item)
    return out


def mail_headers_or_raise(value: Any) -> dict:
    if value is None or (type(value) is dict and not value):
        return {}
    if type(value) is not dict or len(value) > 50:
        raise ValueError("invalid mail headers")
    out = {}
    for k, v in value.items():
        if type(k) is not str or not k.strip() \
                or any(ch.isspace() or ch == ":" for ch in k):
            raise ValueError("invalid mail headers")
        if type(v) is not str or len(v) > 998:
            raise ValueError("invalid mail headers")
        out[_no_format(k.strip(), "headers")] = \
            _no_format(v, "headers")
    return out


def mail_url_or_raise(value: Any, what: str = "url") -> str:
    if type(value) is not str or len(value) > 2048 \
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
    if type(limit) is not int or type(value) is not str \
            or not value.strip() or len(value) > limit:
        raise ValueError(f"invalid mail {what}")
    return _no_format(value.strip(), what)


def mail_optional_text_or_raise(value: Any, what: str,
                                limit: int = 1000) -> str:
    if value is None or (type(value) is str and value == ""):
        return ""
    return mail_text_or_raise(value, what, limit)


# ---- 读面清洗（不崩、不骑行） ----


def mail_text_value(value: Any, limit: int = 10000) -> str:
    if type(limit) is not int:
        return ""
    return crm_text_value(value, limit)


def mail_int_value(value: Any) -> int:
    return crm_int_value(value)


mail_flag_value = true_bool  # sole authority (ci-other-cluster-a18)


def mail_id_list_value(value: Any) -> list:
    if type(value) not in (list, tuple):
        return []
    return [v for v in value
            if type(v) is int
            and v > 0][:500]


def mail_str_list_value(value: Any) -> list:
    if type(value) not in (list, tuple):
        return []
    return [v for v in value if type(v) is str][:100]


def mail_rows(data: Any, key: str) -> list:
    if type(data) is not dict or type(key) is not str:
        return []
    rows = data.get(key)
    if type(rows) not in (list, tuple):
        return []
    return [r for r in rows if type(r) is dict][:1000]


def mail_dict_value(value: Any) -> dict:
    if type(value) is not dict:
        return {}
    try:
        return json.loads(json.dumps(value, allow_nan=False))
    except Exception:
        return {}


def mail_email_value(value: Any) -> str:
    try:
        return mail_email_or_raise(value)
    except ValueError:
        return ""


def mail_json_or_raise(value: Any, what: str) -> Any:
    _reject_sensitive(value, what)
    try:
        encoded = json.dumps(value, allow_nan=False)
    except Exception as exc:
        raise ValueError(
            f"mail {what} not JSON serializable") from exc
    if len(encoded) > 1_000_000:
        raise ValueError(f"mail {what} exceeds size limit")
    return json.loads(encoded)


def mail_date_or_raise(value: Any, what: str = "date") -> str:
    text = mail_text_or_raise(value, what, 64)
    try:
        parsed = date.fromisoformat(text)
    except ValueError as exc:
        raise ValueError(f"invalid mail {what}") from exc
    if parsed.isoformat() != text:
        raise ValueError(f"invalid mail {what}")
    return text


def mail_scheduled_or_raise(value: Any) -> str:
    if value is None or (type(value) is str and value == ""):
        return ""
    text = mail_text_or_raise(value, "scheduled_at", 64)
    try:
        datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("invalid mail scheduled_at") from exc
    return text


def mail_phone_or_raise(value: Any, what: str = "recipient") -> str:
    text = mail_text_or_raise(value, what, 32)
    if not re.fullmatch(r"\+?[0-9]{7,15}", text):
        raise ValueError(f"invalid mail {what}")
    return text


def mail_attachments_or_raise(value: Any) -> list:
    # attachment-check-b: exact containers only (evil list/dict
    # hooks crashed with secret echo or read fake-empty), name
    # judged by attachment_value, aggregate content capped, and
    # numeric-IP host spellings cannot bypass the private-host
    # refusal (the provider fetches the URL server-side).
    from src.common.attachment_value import attachment_name_or_none
    from src.common.redaction import contains_secret

    if value is None:
        return []
    if type(value) not in (list, tuple) or len(value) > 20:
        raise ValueError("invalid mail attachment")
    out = []
    total_content = 0
    for item in list(value):
        if type(item) is not dict \
                or not set(dict.keys(item)) <= {"content", "name", "url"}:
            raise ValueError("invalid mail attachment")
        _reject_sensitive(item, "attachment")
        name = attachment_name_or_none(dict.get(item, "name"))
        if name is None:
            raise ValueError("invalid mail attachment")
        has_content = "content" in item
        has_url = "url" in item
        if has_content == has_url:
            raise ValueError("invalid mail attachment")
        if has_content:
            content = dict.get(item, "content")
            if type(content) is not str or not content \
                    or len(content) > 20_000_000:
                raise ValueError("invalid mail attachment")
            total_content += len(content)
            if total_content > 20_000_000:
                raise ValueError("invalid mail attachment")
            try:
                b64_decode(content)
            except (binascii.Error, ValueError) as exc:
                raise ValueError("invalid mail attachment") from exc
            out.append({"content": content, "name": name})
        else:
            raw_url = dict.get(item, "url")
            if type(raw_url) is not str or contains_secret(raw_url):
                raise ValueError("invalid mail attachment")
            url = mail_url_or_raise(raw_url, "attachment")
            parts = urlsplit(url)
            host = (parts.hostname or "").lower().rstrip(".")
            if parts.fragment or not host \
                    or host == "localhost" or host.endswith(".local") \
                    or host.endswith(".localhost"):
                raise ValueError("invalid mail attachment")
            try:
                addr = ipaddress.ip_address(host)
            except ValueError:
                addr = None
            if addr is not None:
                if not addr.is_global:
                    raise ValueError("invalid mail attachment")
            elif all(ch.isdigit() or ch in ".xXaAbBcCdDeEfF"
                     for ch in host):
                # Decimal/octal/hex numeric host spellings
                # (2130706433, 0177.0.0.1, 0x7f000001) are not
                # canonical IPs ipaddress accepts, but resolvers
                # and fetchers still read them as loopback.
                raise ValueError("invalid mail attachment")
            out.append({"url": url, "name": name})
    return out


# ---- email-check 20261227: gmail sync / policy verdict / typo ----


def _exact_text(value: Any, cap: int, *, multiline: bool = False) -> str:
    """Exact str only (subclass hooks never run), bounded, no
    control/format chars; garbage reads empty, never repr."""
    if type(cap) is not int or type(value) is not str:
        return ""
    text = value[:cap]
    bad = FORMAT_SURROGATE_CATEGORIES if multiline is True else CONTROL_FORMAT_SURROGATE_CATEGORIES
    if any(unicodedata.category(ch) in bad
           or (multiline is True and unicodedata.category(ch) == "Cc"
               and ch not in "\n\t\r") for ch in text):
        return ""
    return text


def mail_address_or_empty(value: Any) -> str:
    """Bounded single-line address text or empty (exact str)."""
    if type(value) is not str or len(value) > 320:
        return ""
    text = _exact_text(value, 320).strip()
    if not text or any(ch.isspace() for ch in text):
        return ""
    return text


def mail_suggestion_or_none(value: Any) -> Optional[str]:
    text = mail_address_or_empty(value)
    if not text or "@" not in text:
        return None
    return text


def mail_domain_entries(value: Any) -> list:
    """Domain input entries: bare string is one, exact strs only,
    each bounded, list capped; garbage entries dropped."""
    if type(value) is str:
        items = [value]
    elif type(value) in (list, tuple):
        items = list(value[:200])
    else:
        return []
    out = []
    for item in items:
        text = _exact_text(item, 512)
        if text:
            out.append(text)
    return out


def _domain_list_value(value: Any) -> Optional[list]:
    if type(value) not in (list, tuple) or len(value) > 200:
        return None
    out = []
    for item in value:
        text = _exact_text(item, 512)
        if not text:
            return None
        out.append(text)
    return out


def judged_validate_domains_verdict(
        result: Any, max_allowed: int) -> Optional[dict]:
    """TS validate verdict backfill: exact shape or None
    (caller reads honest unchecked). Extra/secret keys, false
    strings, bare-string lists and invented caps all refuse."""
    if type(result) is not dict or set(result) != {
            "checked", "allowed_domains", "invalid_domains",
            "max_allowed_domains", "exceeds_max", "valid"}:
        return None
    allowed = _domain_list_value(result["allowed_domains"])
    invalid = _domain_list_value(result["invalid_domains"])
    if allowed is None or invalid is None:
        return None
    if result["checked"] is not True \
            or result["max_allowed_domains"] != max_allowed \
            or type(result["exceeds_max"]) is not bool \
            or type(result["valid"]) is not bool:
        return None
    if result["exceeds_max"] is not (len(allowed) > max_allowed):
        return None
    if result["valid"] is not (
            not invalid and len(allowed) <= max_allowed):
        return None
    return {"checked": True, "allowed_domains": allowed,
            "invalid_domains": invalid,
            "max_allowed_domains": max_allowed,
            "exceeds_max": result["exceeds_max"],
            "valid": result["valid"]}


def judged_check_member_verdict(
        result: Any, address: str) -> Optional[dict]:
    """TS check-member verdict backfill: exact shape or None."""
    if type(result) is not dict or set(result) != {
            "email", "suggestion", "email_typo_checked",
            "allowed_domains", "invalid_domains",
            "organization_domains_checked",
            "matches_allowed_domains"}:
        return None
    allowed = _domain_list_value(result["allowed_domains"])
    invalid = _domain_list_value(result["invalid_domains"])
    if allowed is None or invalid is None:
        return None
    if _exact_text(result["email"], 320) != address:
        return None
    suggestion = result["suggestion"]
    if suggestion is not None:
        suggestion = mail_suggestion_or_none(suggestion)
        if suggestion is None:
            return None
    if type(result["email_typo_checked"]) is not bool \
            or type(result["organization_domains_checked"]) is not bool:
        return None
    matches = result["matches_allowed_domains"]
    if matches is not None and type(matches) is not bool:
        return None
    if not result["organization_domains_checked"] \
            and matches is not None:
        return None
    return {"email": address, "suggestion": suggestion,
            "email_typo_checked": result["email_typo_checked"],
            "allowed_domains": allowed,
            "invalid_domains": invalid,
            "organization_domains_checked":
                result["organization_domains_checked"],
            "matches_allowed_domains": matches}


def mail_max_results(value: Any) -> int:
    from src.common.policy_value import clamped_int
    return clamped_int(value, 10, 1, 50)


def mail_gmail_fields(message: Any, space_id: Any = None,
                      owner_account_id: Any = "") -> Optional[dict]:
    """Gmail message -> judged inbox fields, or None.

    Container/evil/huge/control shapes never stringify into the
    stored record; a present-but-garbage space/owner stamp
    refuses the record instead of dropping the stamp (which
    would read as global). Unparseable dates read None, never
    the raw header."""
    if not isinstance(message, dict):
        return None
    gmail_id = _exact_text(message.get("id"), 200).strip()
    if not gmail_id or any(ch.isspace() for ch in gmail_id):
        return None
    stamp: dict = {}
    for key, raw in (("space_id", space_id),
                     ("owner_account_id", owner_account_id)):
        if raw is None or raw == "":
            continue
        text = _exact_text(raw, 200).strip()
        if not text or any(ch.isspace() for ch in text):
            return None
        stamp[key] = text
    sender = _exact_text(message.get("from"), 500)
    created = None
    raw_date = _exact_text(message.get("date"), 200).strip()
    if raw_date:
        from email.utils import parsedate_to_datetime
        try:
            parsed = parsedate_to_datetime(raw_date)
        except (TypeError, ValueError):
            parsed = None
        if parsed is not None:
            if parsed.tzinfo is None:
                from datetime import timezone
                parsed = parsed.replace(tzinfo=timezone.utc)
            created = parsed.isoformat()
    return {
        "id": f"gmail:{gmail_id}",
        "title": _exact_text(message.get("subject"), 998),
        "sender": sender,
        "text": _exact_text(message.get("snippet"), 5000,
                            multiline=True),
        "created_at": created,
        "source_account": sender,
        **stamp,
    }


# ---- mail-check-c 20261227: rules process/store + gmail send/apply ----


def mail_exact_text(value: Any, cap: int, *, multiline: bool = False) -> str:
    """Exact str only, bounded; garbage/subclass hooks read empty."""
    return _exact_text(value, cap, multiline=multiline)


def mail_id_text(value: Any, cap: int = 200) -> str:
    """Exact bounded single-token id or empty."""
    text = _exact_text(value, cap).strip()
    if not text or any(ch.isspace() for ch in text):
        return ""
    return text


def mail_strict_json(text: Any, max_chars: int = 1_000_000):
    """(ok, value): bounded strict JSON (duplicate keys/NaN refuse),
    delegating to atomic_value, the strict-JSON authority."""
    if type(text) is not str or type(max_chars) is not int \
            or len(text) > max_chars:
        return (False, None)
    from src.common.atomic_value import strict_json_loads
    return strict_json_loads(text)


def mail_send_out(data: Any) -> dict:
    """Gmail send response: exact id or empty, sent stays honest."""
    raw = dict.get(data, "id") if type(data) is dict else None
    return {"id": mail_id_text(raw, 320), "sent": True}


def mail_plan_id(value: Any) -> Optional[str]:
    """Plan-store result id: exact dict + exact id, else None."""
    if type(value) is not dict:
        return None
    return mail_id_text(dict.get(value, "plan_id")) or None
