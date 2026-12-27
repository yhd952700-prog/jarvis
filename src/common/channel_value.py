"""Channel shape judgement sole authority (channel-check, 2026-12-26).

Chat-connect rules/enabled-map judgement stays in chat_connect_value,
callback fields in callback_value, sender identity in owner_value;
this module judges the residual channel surface: channel names,
store paths, enabled/whitelist saves, inbound direct construction,
fetch parameters, sender credentials/targets/text and approval
cards. Garbage is refused or read empty, never repr-ridden, never
truthy-string enabled.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.common.callback_value import (
    approval_id_or_none,
    callback_id_or_empty,
    callback_label_or_empty,
    epoch_or_zero,
)
from src.common.chat_connect_value import clean_enabled_map
from src.common.owner_value import channel_sender_or_none

MAX_CHANNEL_TEXT = 10000
_KNOWN_UPDATES = frozenset({
    "message", "edited_message", "channel_post", "edited_channel_post",
    "inline_query", "chosen_inline_result", "callback_query",
    "shipping_query", "pre_checkout_query", "poll", "poll_answer",
    "my_chat_member", "chat_member", "chat_join_request",
})


def channel_key(value: Any) -> str:
    """Channel/platform name: string only, stripped lower, else empty."""
    return value.strip().lower() if isinstance(value, str) else ""


def store_path_or_none(value: Any) -> Optional[Path]:
    if value is None:
        return None
    if isinstance(value, (str, os.PathLike)):
        try:
            text = os.fspath(value)
        except Exception:  # noqa: BLE001 - exploding pathlike
            return None
        if isinstance(text, str) and text.strip() and "\x00" not in text:
            return Path(text)
    return None


def clean_enabled_save(value: Any, known: Any) -> Dict[str, bool]:
    cleaned = clean_enabled_map(value)
    names = {channel_key(k) for k in known} if isinstance(
        known, (list, tuple, set, frozenset)) else set()
    return {k: v for k, v in cleaned.items() if k in names}


def _members(channel: str, value: Any) -> List[str]:
    if isinstance(value, str):
        items = [value]
    elif isinstance(value, (list, tuple, set, frozenset)):
        items = list(value)
    else:
        return []
    return sorted({s for m in items
                   if (s := channel_sender_or_none(channel, m))})


def clean_whitelist_map(value: Any, wired: Any) -> Dict[str, List[str]]:
    if not isinstance(value, dict):
        return {}
    names = {channel_key(k) for k in wired} if isinstance(
        wired, (list, tuple, set, frozenset)) else set()
    out: Dict[str, List[str]] = {}
    for channel, members in value.items():
        key = channel_key(channel)
        if key in names:
            out[key] = _members(key, members)
    return out


def credential_or_none(value: Any) -> Optional[str]:
    """Token/sid/secret shape: single token, bounded, no surrogates."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > 512:
        return None
    if any(ch.isspace() or ord(ch) < 0x20 or ord(ch) == 0x7F
           or 0xD800 <= ord(ch) <= 0xDFFF for ch in text):
        return None
    return text


def channel_text_or_none(value: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > MAX_CHANNEL_TEXT:
        return None
    if any(0xD800 <= ord(ch) <= 0xDFFF for ch in text):
        return None
    return text


def telegram_target_or_none(value: Any) -> Optional[str]:
    text = callback_id_or_empty(value)
    if not text:
        return None
    digits = text[1:] if text.startswith("-") else text
    return text if digits.isdigit() else None


def whatsapp_target_or_none(value: Any) -> Optional[str]:
    return channel_sender_or_none("whatsapp", value)


def approval_action_or_none(value: Any) -> Optional[tuple]:
    if not isinstance(value, (tuple, list)) or len(value) != 2:
        return None
    decision, approval_id = value
    if decision not in ("approve", "reject"):
        return None
    judged = approval_id_or_none(approval_id)
    return (decision, judged) if judged else None


def approval_card_fields(value: Any) -> Optional[Dict[str, str]]:
    """Approval card dict -> judged fields; non-dict reads None.

    A garbage approval_id reads empty (card still sends without a
    usable callback id rather than repr-riding a token container).
    """
    if not isinstance(value, dict):
        return None
    approval_id = approval_id_or_none(value.get("approval_id")) or ""
    title = channel_text_or_none(value.get("title")) or approval_id
    return {
        "approval_id": approval_id,
        "title": title,
        "action_text": channel_text_or_none(value.get("action_text")) or "",
        "risk_note": channel_text_or_none(value.get("risk_note"))
        or "见审批中心",
    }


def fetch_params_or_none(timeout: Any, limit: Any, offset: Any,
                         allowed_updates: Any) -> Optional[Dict[str, Any]]:
    def _int(v: Any, lo: int, hi: int) -> Optional[int]:
        if isinstance(v, bool) or not isinstance(v, int):
            return None
        return v if lo <= v <= hi else None

    judged_timeout = _int(timeout, 0, 120)
    judged_limit = _int(limit, 1, 100)
    if judged_timeout is None or judged_limit is None:
        return None
    payload: Dict[str, Any] = {"timeout": judged_timeout,
                               "limit": judged_limit}
    if offset is not None:
        judged_offset = _int(offset, 0, 2 ** 53)
        if judged_offset is None:
            return None
        payload["offset"] = judged_offset
    if allowed_updates is not None:
        if not isinstance(allowed_updates, (list, tuple)):
            return None
        updates = []
        for item in allowed_updates:
            key = channel_key(item)
            if key not in _KNOWN_UPDATES:
                return None
            if key not in updates:
                updates.append(key)
        payload["allowed_updates"] = updates
    return payload


def judge_inbound_fields(fields: Dict[str, Any]) -> Dict[str, Any]:
    """Judge InboundMessage fields (direct construction + mutation)."""
    text = channel_text_or_none(fields.get("text")) or ""
    return {
        "channel": channel_key(fields.get("channel")),
        "external_sender_id": callback_id_or_empty(
            fields.get("external_sender_id")),
        "sender_label": callback_label_or_empty(fields.get("sender_label")),
        "text": text,
        "message_id": callback_id_or_empty(fields.get("message_id")),
        "is_owner": fields.get("is_owner") is True,
        "approval_action": approval_action_or_none(
            fields.get("approval_action")),
        "session_id": callback_id_or_empty(fields.get("session_id")),
        "conversation_id": callback_id_or_empty(
            fields.get("conversation_id")),
        "space_id": callback_id_or_empty(fields.get("space_id")),
        "employee_id": callback_id_or_empty(fields.get("employee_id"))
        or "jarvis",
        "received_at": epoch_or_zero(fields.get("received_at")),
        "persisted_id": callback_label_or_empty(fields.get("persisted_id")),
    }


def judged_flag(value: Any) -> bool:
    """Only true True counts (false-string never enables)."""
    return value is True


def channel_id_or_none(value: Any) -> Optional[str]:
    """Snowflake/channel id: bounded digit text or true int."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return str(value) if 0 < value < 2 ** 63 else None
    text = callback_id_or_empty(value)
    return text if text.isdigit() and len(text) <= 32 else None


def channel_limit(value: Any, default: int, hi: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return default
    return max(1, min(value, hi))


def clean_embed_dict(embed: Any) -> Dict[str, Any]:
    """Discord embed object/dict -> judged API dict, garbage dropped."""
    def _get(obj: Any, key: str) -> Any:
        return obj.get(key) if isinstance(obj, dict) else getattr(obj, key, None)
    data: Dict[str, Any] = {"type": "rich"}
    for key, cap in (("title", 256), ("description", 4096), ("url", 2048),
                     ("timestamp", 64)):
        text = channel_text_or_none(_get(embed, key))
        if text and len(text) <= cap:
            data[key] = text
    color = _get(embed, "color")
    if isinstance(color, int) and not isinstance(color, bool) and 0 < color <= 0xFFFFFF:
        data["color"] = color
    footer = _get(embed, "footer")
    ftext = channel_text_or_none(_get(footer, "text")) if footer else None
    if ftext:
        data["footer"] = {"text": ftext[:2048]}
    for key in ("image", "thumbnail"):
        img = _get(embed, key)
        url = channel_text_or_none(_get(img, "url")) if img else None
        if url and url.startswith(("https://", "http://")):
            data[key] = {"url": url}
    fields = _get(embed, "fields")
    if isinstance(fields, (list, tuple)):
        cleaned = []
        for f in fields[:25]:
            name = channel_text_or_none(_get(f, "name"))
            val = channel_text_or_none(_get(f, "value"))
            if name and val:
                cleaned.append({"name": name[:256], "value": val[:1024],
                                "inline": judged_flag(_get(f, "inline"))})
        if cleaned:
            data["fields"] = cleaned
    return data


def clean_interaction_fields(payload: Any) -> Dict[str, Any]:
    """Discord interaction payload -> judged fields, garbage empty."""
    if not isinstance(payload, dict):
        payload = {}
    data = payload.get("data") if isinstance(payload.get("data"), dict) else {}
    member = payload.get("member") if isinstance(payload.get("member"), dict) else {}
    user = member.get("user") if isinstance(member.get("user"), dict) else {}
    if not user and isinstance(payload.get("user"), dict):
        user = payload["user"]
    options: Dict[str, Any] = {}
    raw_opts = data.get("options")
    if isinstance(raw_opts, (list, tuple)):
        for opt in raw_opts[:25]:
            if not isinstance(opt, dict):
                continue
            name = channel_text_or_none(opt.get("name"))
            if not name or len(name) > 64:
                continue
            val = opt.get("value")
            if isinstance(val, (str, int, float, bool)) and not (
                    isinstance(val, float) and val != val):
                options[name] = val[:1000] if isinstance(val, str) else val
    itype = payload.get("type")
    return {
        "id": callback_id_or_empty(payload.get("id")),
        "type": itype if isinstance(itype, int) and not isinstance(itype, bool) else 0,
        "token": credential_or_none(payload.get("token")) or "",
        "guild_id": channel_id_or_none(payload.get("guild_id")) or "",
        "channel_id": channel_id_or_none(payload.get("channel_id")) or "",
        "user_id": channel_id_or_none(user.get("id")) or "",
        "command_name": (channel_text_or_none(data.get("name")) or "")[:64],
        "options": options,
    }


def webhook_url_or_none(value: Any) -> Optional[str]:
    """Registered webhook: https only, bounded, no credentials/fragment."""
    text = channel_text_or_none(value)
    if not text or len(text) > 2048 or not text.startswith("https://"):
        return None
    rest = text[8:]
    if not rest or "@" in rest.split("/")[0] or "#" in text:
        return None
    if any(ch.isspace() for ch in text):
        return None
    return text
