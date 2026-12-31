"""Channel shape judgement sole authority (channel-check, 2026-12-26).

Chat-connect rules judgement stays in chat_connect_value,
callback fields in callback_value, sender identity in owner_value;
this module judges the residual channel surface: channel names,
store paths, enabled/whitelist saves, inbound direct construction,
fetch parameters, sender credentials/targets/text and approval
cards. Garbage is refused or read empty, never repr-ridden, never
truthy-string enabled.

channel-check-c (2026-12-28): the authority itself judged with
isinstance, so evil str/dict/list/int subclasses crashed every
face; fullwidth/homoglyph/bidi/namespace/reserved channel names
posed beside the bare name, shadow duplicate enabled/whitelist
spellings silently overwrote (deny lost), credential/text rode
bidi/private-use/unassigned glyphs, the local webhook copy was
weaker than callback_value (loopback/metadata/localhost rode),
embed images and interaction options rode inf/giant-int/-0.0 and
shadow duplicate names, and secret-shaped approval titles rode
the card. Exact types only; reserved identity delegates to
principal_names, Windows alias/homoglyph to path_value, secret
shape to session_value, webhook URL to callback_value -- no
second copies.
"""
from __future__ import annotations

import math
import re
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.common.callback_value import (
    approval_id_or_none,
    callback_id_or_empty,
    callback_label_or_empty,
    epoch_or_zero,
)
from src.common.callback_value import (
    webhook_url_or_none as _callback_webhook_url_or_none,
)
from src.common.owner_value import channel_sender_or_none
from src.common.path_value import component_or_none, mixed_homoglyph
from src.common.principal_names import (
    RESERVED_PRINCIPAL_NAMESPACES,
    identity_edge_refused,
    identity_shape_refused,
    reserved_principal_identity,
)

MAX_CHANNEL_TEXT = 10000
_KNOWN_UPDATES = frozenset({
    "message", "edited_message", "channel_post", "edited_channel_post",
    "inline_query", "chosen_inline_result", "callback_query",
    "shipping_query", "pre_checkout_query", "poll", "poll_answer",
    "my_chat_member", "chat_member", "chat_join_request",
})
_FILLERS = frozenset(
    "\u2800\u3164\uffa0\u115f\u1160\ufffc\u17b4\u17b5")
_EXACT_CONTAINERS = (list, tuple, set, frozenset)


def _unsafe(text: str, *, body: bool = False) -> bool:
    for char in text:
        if body and char in "\n\t\u200c\u200d":
            continue
        code = ord(char)
        if char in _FILLERS or code == 0x034F \
                or 0xFE00 <= code <= 0xFE0F \
                or 0xE0000 <= code <= 0xE01EF \
                or 0x20D0 <= code <= 0x20F0 \
                or 0xFDD0 <= code <= 0xFDEF \
                or (code & 0xFFFE) == 0xFFFE:
            return True
        if unicodedata.category(char) in (
                "Cc", "Cf", "Cs", "Co", "Cn", "Zl", "Zp", "Me"):
            return True
    return False


def _secret(text: str) -> bool:
    from src.common.distill_value import secret_shaped
    from src.common.session_value import secret_shaped_text

    return secret_shaped_text(text) or secret_shaped(text)


def _shadow_blank(text: str) -> bool:
    return any(
        (unicodedata.category(ch) == "Zs" and ch != " ")
        or ch in "\v\f\r\u0085" for ch in text)


def _identity_refused(text: str) -> bool:
    return identity_shape_refused(text) \
        or identity_edge_refused(text) \
        or any(ch in text for ch in ";|<>?#,")


def _second_identity(text: str) -> bool:
    """Spaced-token namespace/leet-reserved, wrapped and
    variant-separator second identity (channel-check-e):
    ``team nu11`` / ``lead human<CJK>alice`` / ``alice\u2022bob``
    rode channel names, sender labels and option names beside
    the bare identity while whole-token spellings already
    refused (member/space/agent parity); judgement delegates
    to the agent entry authority, no second copy."""
    from src.common.agent_value import _entry_refused

    return _entry_refused(text)


def channel_key(value: Any) -> str:
    """Channel name: exact str, NFKC one identity, shadow refused."""
    if type(value) is not str or len(value) > 256 \
            or _shadow_blank(value):
        return ""
    key = unicodedata.normalize(
        "NFKC", value.strip(" \t")).strip(" \t").lower()
    if not key or len(key) > 64 or _unsafe(key) \
            or mixed_homoglyph(key) \
            or reserved_principal_identity(key) \
            or _identity_refused(key) or _second_identity(key) \
            or component_or_none(key) is None:
        return ""
    return key


def store_path_or_none(value: Any) -> Optional[Path]:
    if value is None:
        return None
    if type(value) is str:
        text = value
    elif type(value) is type(Path()):
        text = str(value)
    else:
        return None
    if not text.strip() or len(text) > 4096 or "\x00" in text \
            or _unsafe(text):
        return None
    # Wrapped / fullwidth-separator / spaced-namespace segment
    # (docs/[alice].txt, alice<fullwidth colon>bob, team nu11)
    # rode the store path beside the bare segment while the
    # backup/archive path faces already refused them
    # (channel-check-e); segment judgement delegates there.
    from src.common.archive_value import (
        _namespace_leet_labelled, _variant_wrapped_overlay)
    for part in text.replace("\\", "/").split("/"):
        if not part or part in (".", ".."):
            continue
        stem = part.rsplit(".", 1)[0] if "." in part else part
        if _namespace_leet_labelled(part) \
                or _variant_wrapped_overlay(part) \
                or (stem.lower() != "null"
                    and _second_identity(stem)):
            return None
    return Path(text)


def _known_names(known: Any) -> set:
    if type(known) not in _EXACT_CONTAINERS:
        return set()
    out = set()
    for item in list(known)[:100000]:
        if (k := channel_key(item)):
            out.add(k)
            if len(out) >= 1000:
                break
    return out


def clean_enabled_save(value: Any, known: Any) -> Dict[str, bool]:
    """Enabled map save: shadow duplicate spelling, deny covers."""
    if type(value) is not dict:
        return {}
    names = _known_names(known)
    out: Dict[str, bool] = {}
    for channel, enabled in list(value.items())[:100000]:
        key = channel_key(channel)
        if key in names:
            judged = enabled is True
            out[key] = out[key] and judged if key in out else judged
    return out


def _members(channel: str, value: Any) -> List[str]:
    if type(value) is str:
        items = [value]
    elif type(value) in _EXACT_CONTAINERS:
        items = list(value)[:100000]
    else:
        return []
    found = set()
    for m in items:
        if (s := channel_sender_or_none(channel, m)):
            found.add(s)
            if len(found) >= 1000:
                break
    return sorted(found)[:1000]


def clean_whitelist_map(value: Any, wired: Any) -> Dict[str, List[str]]:
    """Whitelist map: shadow duplicate channel drops the channel."""
    if type(value) is not dict:
        return {}
    names = _known_names(wired)
    out: Dict[str, List[str]] = {}
    seen = set()
    for channel, members in list(value.items())[:100000]:
        key = channel_key(channel)
        if key not in names:
            continue
        if key in seen:
            out.pop(key, None)
            continue
        seen.add(key)
        out[key] = _members(key, members)
    return out


def credential_or_none(value: Any) -> Optional[str]:
    """Token/sid/secret shape: exact single token, no shadow glyphs."""
    if type(value) is not str or len(value) > 1024 \
            or _shadow_blank(value):
        return None
    text = value.strip(" \t")
    from src.common.catalog_value import _leet_reserved_refused
    if not text or len(text) > 512 or _unsafe(text) \
            or reserved_principal_identity(text) \
            or _leet_reserved_refused(text):
        return None
    if any(ch.isspace() or ord(ch) < 0x20 or ord(ch) == 0x7F
           for ch in text):
        return None
    return text


def channel_text_or_none(value: Any) -> Optional[str]:
    if type(value) is not str or len(value) > MAX_CHANNEL_TEXT + 1024:
        return None
    text = value.strip()
    if not text or len(text) > MAX_CHANNEL_TEXT or _unsafe(text, body=True):
        return None
    return text


def _ascii_digits(text: str) -> bool:
    return bool(text) and all("0" <= ch <= "9" for ch in text)


def telegram_target_or_none(value: Any) -> Optional[str]:
    if type(value) is str and _shadow_blank(value):
        return None
    text = callback_id_or_empty(value)
    if not text or len(text) > 32:
        return None
    digits = text[1:] if text.startswith("-") else text
    if not _ascii_digits(digits) or digits == "0" \
            or (len(digits) > 1 and digits.startswith("0")):
        return None
    return text


def _labelled(text: str) -> bool:
    # telegram-check-b: labelled bank/pin/magic/credit text
    # rode Telegram outbound messages and API error
    # descriptions while slack/discord already refused it;
    # judgement delegates to the mascot labelled authority.
    # Prose (token count 5 / bank account explained) and a
    # bare email keep.
    from src.common.mascot_value import _labelled_bad_text
    return _labelled_bad_text(text)


def telegram_id_or_empty(value: Any, *,
                         allow_negative: bool = False) -> str:
    """Inbound Telegram id: one numeric identity or empty.

    telegram-check-b: leading-zero (``0123``), decimal
    (``123.0``), variant-separator (``alice\u2022bob``) and
    zero ids rode sender/conversation beside the bare
    numeric id while the outbound target authority already
    refused them.  Sender/message ids are positive; a chat
    id may be a negative group id.
    """
    text = telegram_target_or_none(value)
    if text is None or (text.startswith("-") and not allow_negative):
        return ""
    return text


def telegram_outbound_text_or_none(value: Any) -> Optional[str]:
    """Outbound Telegram text: channel text, never labelled."""
    text = channel_text_or_none(value)
    if text is None or _secret(text) or _labelled(text):
        return None
    return text


def telegram_error_description_or_none(value: Any) -> Optional[str]:
    """API error description: same judgement, caller falls back."""
    return telegram_outbound_text_or_none(value)


_APPROVAL_VERBS = {
    "approve": "approve", "allow": "approve",
    "reject": "reject", "deny": "reject",
    "\u5141\u8bb8": "approve", "\u540c\u610f": "approve",
    "\u62d2\u7edd": "reject", "\u4e0d\u540c\u610f": "reject",
}
_VERB_EDGE = "[]()\u3010\u3011\u300a\u300b\u300c\u300d\u300e\u300f\u00ab\u00bb\u2022\u00b7\u3002.,;:"


def _approval_verb(token: str) -> Optional[str]:
    # telegram-check-b: wrapped/leet/dot spellings of the
    # approval verb (``\u3010approve\u3011`` / ``appr0ve`` /
    # ``a.pprove`` / ``\u3010\u5141\u8bb8\u3011``) read
    # unknown, so a real approval click/keyword silently
    # did nothing; fold delegates to the retention shadow
    # authority, garbage stays garbage.
    bare = token.strip(_VERB_EDGE)
    if bare in _APPROVAL_VERBS:
        return _APPROVAL_VERBS[bare]
    from src.common.retention_value import shadow_word
    for folded in (shadow_word(bare),
                   shadow_word(bare.replace("1", "i"))):
        if folded in _APPROVAL_VERBS:
            return _APPROVAL_VERBS[folded]
    return None


def _approval_action(verb_token: str,
                     id_token: str) -> Optional[tuple]:
    verb = _approval_verb(verb_token)
    if verb is None:
        return None
    # A wrapped/variant approval id is a second identity
    # beside the issued id and never matches it.
    if not id_token or not id_token[0].isalnum() \
            or not id_token[-1].isalnum() \
            or _second_identity(id_token) or _secret(id_token):
        return None
    approval_id = approval_id_or_none(id_token)
    return (verb, approval_id) if approval_id else None


def telegram_callback_action_or_none(value: Any) -> Optional[tuple]:
    """Callback data ``verb:id`` (shadow separator spellings)."""
    if type(value) is not str or len(value) > 256:
        return None
    match = re.fullmatch(r"\s*(\S+?)\s*[:\uff1a/]\s*(\S+)\s*",
                         value)
    if match is None:
        return None
    return _approval_action(match.group(1), match.group(2))


def telegram_keyword_action_or_none(value: Any) -> Optional[tuple]:
    """Text keyword ``verb id`` (shadow verb spellings)."""
    if type(value) is not str or len(value) > 256:
        return None
    match = re.fullmatch(
        r"\s*(\S+?)(?:\s+|\s*[:\uff1a/]\s*)(\S+)\s*", value)
    if match is None:
        return None
    return _approval_action(match.group(1), match.group(2))


def whatsapp_target_or_none(value: Any) -> Optional[str]:
    return channel_sender_or_none("whatsapp", value)


def whatsapp_id_or_empty(value: Any) -> str:
    """Inbound WhatsApp sender: one canonical phone identity.

    whatsapp-check: the generic callback id judgement refuses
    phone shapes, so every real Twilio ``whatsapp:+...`` From
    read no sender (inbound dead) while group JIDs and variant
    spellings rode as sender beside the canonical identity.
    Sender judgement delegates to the owner sender authority.
    """
    return whatsapp_target_or_none(value) or ""


def whatsapp_conversation_or_empty(value: Any) -> str:
    """WhatsApp conversation: canonical phone or group JID."""
    target = whatsapp_target_or_none(value)
    if target:
        return target
    if type(value) is str:
        text = value.strip(" \t").lower()
        if re.fullmatch(r"[1-9][0-9]{4,24}@g\.us", text):
            return text
    return ""


def whatsapp_message_id_or_empty(value: Any) -> str:
    text = callback_id_or_empty(value)
    return text if text and not _second_identity(text) \
        and not _secret(text) else ""


def whatsapp_outbound_text_or_none(value: Any) -> Optional[str]:
    """Outbound WhatsApp text: channel text, never labelled.

    whatsapp-check: labelled bank/pin text rode WhatsApp
    messages and template variables while Telegram already
    refused it; judgement delegates to the mascot labelled
    authority.  Prose and a bare email keep.
    """
    text = channel_text_or_none(value)
    if text is None or _secret(text) or _labelled(text):
        return None
    return text


def whatsapp_error_description_or_none(value: Any) -> Optional[str]:
    """Twilio error description: same judgement, caller falls back."""
    return whatsapp_outbound_text_or_none(value)


def approval_action_or_none(value: Any) -> Optional[tuple]:
    if type(value) not in (tuple, list) or len(value) != 2:
        return None
    decision, approval_id = value
    if type(decision) is not str or decision not in ("approve", "reject"):
        return None
    judged = approval_id_or_none(approval_id)
    return (decision, judged) if judged else None


def _card_text(value: Any) -> Optional[str]:
    text = channel_text_or_none(value)
    return text if text and not _secret(text) else None


def approval_card_fields(value: Any) -> Optional[Dict[str, str]]:
    """Approval card dict -> judged fields; non-dict reads None."""
    if type(value) is not dict:
        return None
    approval_id = approval_id_or_none(value.get("approval_id")) or ""
    title = _card_text(value.get("title")) or approval_id
    return {
        "approval_id": approval_id,
        "title": title,
        "action_text": _card_text(value.get("action_text")) or "",
        "risk_note": _card_text(value.get("risk_note")) or "见审批中心",
    }


def fetch_params_or_none(timeout: Any, limit: Any, offset: Any,
                         allowed_updates: Any) -> Optional[Dict[str, Any]]:
    def _int(v: Any, lo: int, hi: int) -> Optional[int]:
        if type(v) is not int:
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
        if type(allowed_updates) not in (list, tuple):
            return None
        updates = []
        for item in list(allowed_updates)[:10000]:
            key = channel_key(item)
            if key not in _KNOWN_UPDATES:
                return None
            if key not in updates:
                updates.append(key)
        payload["allowed_updates"] = updates
    return payload


def _id_or_empty(value: Any) -> str:
    # E.164 phone sender id before generic callback judgement
    # strips it as PII (ci45 whatsapp inbox).
    if type(value) is str and re.fullmatch(r"\+[0-9]{5,15}", value):
        return value
    if type(value) is str and _shadow_blank(value):
        return ""
    text = callback_id_or_empty(value)
    if not text or reserved_principal_identity(text):
        return ""
    # Negative numeric chat ids keep their sign; every other
    # edge/entity/injection spelling is a second identity.
    if re.fullmatch(r"-?[0-9]+", text):
        return text
    # WhatsApp sender is an E.164 phone id (v10 inbox): the
    # leading + is the identity, not edge punctuation.
    if re.fullmatch(r"\+[0-9]{5,15}", text):
        return text
    if _identity_refused(text):
        return ""
    return text


def _identity_or_empty(value: Any, *, employee: bool = False) -> str:
    text = _id_or_empty(value)
    if not text or ":" in text or "/" in text or "\\" in text:
        return ""
    # Bare namespace word as employee claims the system actor
    # (``system``/``root``/``admin``); jarvis is the legit default.
    if employee and text.lower() in {
            ns[:-1] for ns in RESERVED_PRINCIPAL_NAMESPACES} - {"jarvis"}:
        return ""
    return text


def _label_or_empty(value: Any) -> str:
    # Phone sender label / channel composite persisted id are
    # identities, not PII rides (ci45 inbox).
    if type(value) is str and (
            re.fullmatch(r"\+[0-9]{5,15}", value)
            or re.fullmatch(
                r"(?:telegram|whatsapp|gmail|email):"
                r"(?:\+[0-9]{5,15}|[A-Za-z0-9._%+@-]{1,128})"
                r"(?::[A-Za-z0-9._-]{1,128})?", value)):
        return value
    text = callback_label_or_empty(value)
    return text if text and not _secret(text) \
        and not _second_identity(text) else ""


def channel_label_or_empty(value: Any) -> str:
    """Sender label judgement (secret/second identity empty)."""
    return _label_or_empty(value)


def judge_inbound_fields(fields: Dict[str, Any]) -> Dict[str, Any]:
    """Judge InboundMessage fields (direct construction + mutation)."""
    if type(fields) is not dict:
        fields = {}
    text = channel_text_or_none(fields.get("text")) or ""
    channel = channel_key(fields.get("channel"))
    if channel == "whatsapp":
        sender = whatsapp_id_or_empty(fields.get("external_sender_id"))
        return {
            "channel": channel,
            "external_sender_id": sender,
            "sender_label": _label_or_empty(fields.get("sender_label")),
            "text": text,
            "message_id": whatsapp_message_id_or_empty(
                fields.get("message_id")),
            "is_owner": fields.get("is_owner") is True,
            "approval_action": approval_action_or_none(
                fields.get("approval_action")),
            "session_id": _id_or_empty(fields.get("session_id")),
            "conversation_id": whatsapp_conversation_or_empty(
                fields.get("conversation_id")) or sender,
            "space_id": _identity_or_empty(fields.get("space_id")),
            "employee_id": _identity_or_empty(
                fields.get("employee_id"), employee=True) or "jarvis",
            "received_at": epoch_or_zero(fields.get("received_at")),
            "persisted_id": _label_or_empty(fields.get("persisted_id")),
        }
    return {
        "channel": channel,
        "external_sender_id": _id_or_empty(
            fields.get("external_sender_id")),
        "sender_label": _label_or_empty(fields.get("sender_label")),
        "text": text,
        "message_id": _id_or_empty(fields.get("message_id")),
        "is_owner": fields.get("is_owner") is True,
        "approval_action": approval_action_or_none(
            fields.get("approval_action")),
        "session_id": _id_or_empty(fields.get("session_id")),
        "conversation_id": _id_or_empty(fields.get("conversation_id")),
        "space_id": _identity_or_empty(fields.get("space_id")),
        "employee_id": _identity_or_empty(fields.get("employee_id"), employee=True)
        or "jarvis",
        "received_at": epoch_or_zero(fields.get("received_at")),
        "persisted_id": _label_or_empty(fields.get("persisted_id")),
    }


def judged_flag(value: Any) -> bool:
    """Only true True counts (false-string never enables)."""
    return value is True


def channel_id_or_none(value: Any) -> Optional[str]:
    """Snowflake/channel id: bounded ASCII digit text or true int."""
    if type(value) is int:
        return str(value) if 0 < value < 2 ** 63 else None
    if type(value) is str and _shadow_blank(value):
        return None
    text = callback_id_or_empty(value)
    if not _ascii_digits(text) or len(text) > 32 or text == "0" \
            or (len(text) > 1 and text.startswith("0")):
        return None
    return text


def channel_limit(value: Any, default: int, hi: int) -> int:
    if type(value) is not int or type(default) is not int \
            or type(hi) is not int:
        return default if type(default) is int else 1
    return max(1, min(value, hi))


def webhook_url_or_none(value: Any) -> Optional[str]:
    """Registered webhook: https only, callback_value judgement."""
    judged = _callback_webhook_url_or_none(value)
    if judged is None or not judged.startswith("https://"):
        return None
    # callback_value judges literal IPs; a registered Discord
    # webhook/avatar host is never localhost or a private suffix.
    host = judged[8:].split("/", 1)[0].split("?", 1)[0] \
        .rsplit(":", 1)[0].strip("[]").lower()
    if "." not in host or host == "localhost" or host.endswith(
            (".localhost", ".local", ".internal", ".home", ".lan")):
        return None
    return judged


def clean_embed_dict(embed: Any) -> Dict[str, Any]:
    """Discord embed object/dict -> judged API dict, garbage dropped."""
    def _get(obj: Any, key: str) -> Any:
        if type(obj) is dict:
            return obj.get(key)
        if obj is None or type(obj) in (str, int, float, bool,
                                        list, tuple, set):
            return None
        try:
            return getattr(obj, key, None)
        except Exception:  # noqa: BLE001 - evil attribute hook
            return None

    data: Dict[str, Any] = {"type": "rich"}
    for key, cap in (("title", 256), ("description", 4096)):
        text = _card_text(_get(embed, key))
        if text and len(text) <= cap:
            data[key] = text
    stamp = _get(embed, "timestamp")
    if type(stamp) is str and re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
            r"(\.[0-9]{1,6})?(Z|[+-][0-9]{2}:?[0-9]{2})?", stamp):
        data["timestamp"] = stamp
    url = webhook_url_or_none(_get(embed, "url"))
    if url:
        data["url"] = url
    color = _get(embed, "color")
    if type(color) is int and 0 <= color <= 0xFFFFFF:
        data["color"] = color
    footer = _get(embed, "footer")
    ftext = _card_text(_get(footer, "text")) if footer else None
    if ftext:
        data["footer"] = {"text": ftext[:2048]}
    for key in ("image", "thumbnail"):
        img = _get(embed, key)
        img_url = webhook_url_or_none(_get(img, "url")) if img else None
        if img_url:
            data[key] = {"url": img_url}
    fields = _get(embed, "fields")
    if type(fields) in (list, tuple):
        cleaned = []
        for f in list(fields)[:10000]:
            name = _card_text(_get(f, "name"))
            val = _card_text(_get(f, "value"))
            if name and val:
                cleaned.append({"name": name[:256], "value": val[:1024],
                                "inline": judged_flag(_get(f, "inline"))})
                if len(cleaned) >= 25:
                    break
        if cleaned:
            data["fields"] = cleaned
    # A lone default color 0 is an empty embed, not content:
    # it must not occupy a judged embed slot (discord-check).
    if data.get("color") == 0 and len(data) == 2:
        del data["color"]
    return data


def clean_interaction_fields(payload: Any) -> Dict[str, Any]:
    """Discord interaction payload -> judged fields, garbage empty."""
    if type(payload) is not dict:
        payload = {}
    data = payload.get("data") if type(payload.get("data")) is dict else {}
    member = payload.get("member") \
        if type(payload.get("member")) is dict else {}
    user = member.get("user") if type(member.get("user")) is dict else {}
    if not user and type(payload.get("user")) is dict:
        user = payload["user"]
    options: Dict[str, Any] = {}
    raw_opts = data.get("options")
    if type(raw_opts) in (list, tuple):
        for opt in list(raw_opts)[:10000]:
            if type(opt) is not dict:
                continue
            name = channel_text_or_none(opt.get("name"))
            if not name or len(name) > 64 or _unsafe(name):
                continue
            name = unicodedata.normalize(
                "NFKC", name.strip(" \t")).strip(" \t")
            # Shadow duplicate option name (4uthor beside
            # author) rode as a second option while params
            # faces already fold shadow keys first-spelling-
            # wins (channel-check-e); fold delegates to the
            # retention shadow authority.
            from src.common.retention_value import shadow_word
            if not name or name in options \
                    or shadow_word(name) in {
                        shadow_word(k) for k in options} \
                    or mixed_homoglyph(name) \
                    or _identity_refused(name) or _secret(name) \
                    or _second_identity(name):
                continue
            val = opt.get("value")
            if type(val) is bool:
                options[name] = val
            elif type(val) is int and abs(val) <= 2 ** 53:
                options[name] = val
            elif type(val) is float and math.isfinite(val):
                options[name] = val + 0.0
            elif type(val) is str:
                text = channel_text_or_none(val)
                if text and not _secret(text):
                    options[name] = text[:1000]
            if len(options) >= 25:
                break
    itype = payload.get("type")
    command = channel_text_or_none(data.get("name")) or ""
    if _secret(command) or _identity_refused(command):
        command = ""
    return {
        "id": _id_or_empty(payload.get("id")),
        "type": itype if type(itype) is int and 0 <= itype <= 100 else 0,
        "token": credential_or_none(payload.get("token")) or "",
        "guild_id": channel_id_or_none(payload.get("guild_id")) or "",
        "channel_id": channel_id_or_none(payload.get("channel_id")) or "",
        "user_id": channel_id_or_none(user.get("id")) or "",
        "command_name": command[:64],
        "options": options,
    }


def judged_bot_message_policy(policy: Any) -> Optional[str]:
    """Per-bot inbound message policy (LangBot audit, queue 87).

    LangBot wires each bot to a processor with its own message
    policy: who may talk, group @-mention only, rate limits,
    sensitive-word filter. Jarvis had no sole authority naming
    when a bot may answer an inbound chat message. Judgement:
    group without exact-True mention is ignored (never a false
    string), sender must be on the explicit allowlist, rate
    budget must remain, sensitive hit refuses by name. Garbage
    reads None and never answers. Answering is not approval:
    outbound actions still pass the approval gate.
    """
    if type(policy) is not dict:
        return None
    scope = policy.get("scope")
    sender = policy.get("sender")
    allowlist = policy.get("allowlist")
    rate = policy.get("rate_remaining")
    if scope not in ("dm", "group"):
        return None
    if type(sender) is not str or not sender.strip():
        return None
    if type(allowlist) not in (list, tuple) or not allowlist \
            or any(type(x) is not str or not x.strip()
                   for x in allowlist):
        return None
    if type(rate) is not int or rate < 0:
        return None
    if scope == "group" and policy.get("mentioned") is not True:
        return "ignore_not_mentioned"
    if sender not in allowlist:
        return "refuse_not_allowlisted"
    if rate == 0:
        return "refuse_rate_limited"
    if policy.get("sensitive_hit") is True:
        return "refuse_sensitive"
    return "answer"


def bot_message_may_answer(policy: Any) -> bool:
    """True only on the named answer judgement."""
    return judged_bot_message_policy(policy) == "answer"
