"""收件箱形状判定唯一权威（inbox-check 20261227）。

外部入站行/待确认行/分诊子记录的写面判定与读面清洗同走本模块：
exact 类型（子类钩子不跑）、有界、旗标只认真 True、channel/source
词表、secret 键不骑行。存量坏行读面清洗/跳过，不回写不删。
"""
from __future__ import annotations
from src.common.policy_value import finite_number_or_none
from src.common.policy_value import WINDOWS_ADS_SUFFIXES

import json
import math
import re
import time
import unicodedata
from typing import Any, Optional
from src.common.policy_value import true_bool
from src.common.policy_value import exact_str_or_none
from src.common.policy_value import FORMAT_SURROGATE_CATEGORIES

CHANNELS = ("telegram", "whatsapp", "email")
SOURCES = ("inbound", "gmail")
OPTIONAL = ("bot", "source_account", "conversation", "space_id",
            "owner_account_id")
TRIAGE_STATUSES = ("new", "triaged", "awaiting_approval", "sent", "archived")
TRIAGE_CATEGORIES = ("inquiry", "supplier", "system", "spam", "other")
TRIAGE_PRIORITIES = ("high", "normal", "low")
_ID_MAX = 512
_LABEL_MAX = 512
_TITLE_MAX = 998
_TEXT_MAX = 200_000
_DRAFT_MAX = 100_000
_ENCODED_SHADOW = re.compile(r"%(?:2e|2f|3a|5c|00)", re.IGNORECASE)
_IDENTITY_KEYS = ("bot", "space_id", "owner_account_id")


def _shadow_or_secret(text: str) -> bool:
    # PUA/unassigned/leading-mark shadow and separator-split
    # secret are the same ride (inbox-check-b); judgement
    # delegates to the org authority, no second copy.
    from .org_value import _shadow_text, _split_secret

    if _shadow_text(text):
        return True
    # Channel composite identity (ci45): telegram:alice:1001 /
    # whatsapp:+8613800000000:SMabcdef / gmail:1 are dedupe
    # identities; judge segments, phone segment is identity.
    if re.fullmatch(
            r"(?:telegram|whatsapp|gmail|email):"
            r"(?:\+\d{7,15}|[A-Za-z0-9._%+@-]{1,128})"
            r"(?::[A-Za-z0-9._-]{1,128})?", text):
        return any(_split_secret(seg)
                   for seg in text.split(":")[1:]
                   if not re.fullmatch(r"\+\d{7,15}", seg))
    if re.fullmatch(r"\+\d{7,15}", text):
        return False
    return bool(text) and _split_secret(text)


_exact = exact_str_or_none  # sole authority (ci-other-cluster-a18)


def _bad_chars(text: str, multiline: bool = False) -> bool:
    for ch in text:
        cat = unicodedata.category(ch)
        if cat in FORMAT_SURROGATE_CATEGORIES:
            return True
        if cat == "Cc" and not (multiline is True and ch in "\n\t\r"):
            return True
    return False


def inbox_id_or_none(value: Any) -> Optional[str]:
    text = _exact(value)
    if text is None:
        return None
    # Fullwidth spelling is the one identity, never a second
    # beside it; namespace/ADS/encoded/Windows/traversal
    # spellings posed as a second inbox/dedupe identity a
    # removal or dedupe claim for the bare id never reached
    # (inbox-check-b). Composite channel:conversation:id and
    # model-colon ids keep.
    text = unicodedata.normalize("NFKC", text.strip())
    if not text or len(text) > _ID_MAX or _bad_chars(text) \
            or any(ch.isspace() for ch in text):
        return None
    from .path_value import _windows_alias_stem, mixed_homoglyph
    from .principal_names import reserved_principal_identity

    if "/" in text or "\\" in text or text.endswith(".") \
            or _ENCODED_SHADOW.search(text) \
            or text.casefold().endswith(WINDOWS_ADS_SUFFIXES) \
            or reserved_principal_identity(text) \
            or _windows_alias_stem(text) \
            or _windows_alias_stem(text.split(":", 1)[0]) \
            or mixed_homoglyph(text) or _shadow_or_secret(text):
        return None
    return text


def inbox_label_or_empty(value: Any, limit: int = _LABEL_MAX) -> str:
    if type(limit) is not int:
        return ""
    text = _exact(value)
    if text is None or len(text) > limit or _bad_chars(text):
        return ""
    text = text.strip()
    return "" if _shadow_or_secret(text) else text


def inbox_text_or_empty(value: Any, limit: int = _TEXT_MAX) -> str:
    if type(limit) is not int:
        return ""
    text = _exact(value)
    if text is None or _bad_chars(text, multiline=True):
        return ""
    return text[:limit]


def inbox_created_or_none(value: Any) -> Any:
    if value is None:
        return None
    if type(value) is str:
        text = value.strip()
        return text if text and len(text) <= 128 \
            and not _bad_chars(text) \
            and not _shadow_or_secret(text) else None
    number = finite_number_or_none(value)
    if number is not None and 0 <= number <= time.time() + 7 * 86400:
        return number + 0.0
    return None


inbox_flag = true_bool  # sole authority (ci-other-cluster-a18)


def _label_or_raise(value: Any, what: str, limit: int = _LABEL_MAX,
                    default: str = "") -> str:
    if value is None or (type(value) is str and value == ""):
        return default
    text = _exact(value)
    if text is None or type(limit) is not int \
            or len(text.strip()) > limit or _bad_chars(text) \
            or _shadow_or_secret(text.strip()):
        raise ValueError(f"invalid inbox {what}")
    return text.strip() or default


def _text_or_raise(value: Any, what: str, limit: int) -> str:
    if value is None or (type(value) is str and value == ""):
        return ""
    text = _exact(value)
    if text is None or type(limit) is not int or len(text) > limit \
            or _bad_chars(text, multiline=True):
        raise ValueError(f"invalid inbox {what}")
    return text


def judged_external_record(record: Any, *, synthesize) -> dict:
    """Write shape for persist/claim_and_persist; garbage raises."""
    if type(record) is not dict:
        raise ValueError("invalid inbox record")
    channel = _label_or_raise(record.get("channel"), "channel", 64)
    if channel not in CHANNELS:
        raise ValueError("invalid inbox channel")
    source = _label_or_raise(record.get("source"), "source", 64, "inbound")
    if source not in SOURCES:
        raise ValueError("invalid inbox source")
    sender = _label_or_raise(record.get("sender"), "sender")
    text = _text_or_raise(record.get("text"), "text", _TEXT_MAX)
    created = record.get("created_at")
    if created is not None and inbox_created_or_none(created) is None:
        raise ValueError("invalid inbox created_at")
    read = record.get("read")
    if read is not None and type(read) is not bool:
        raise ValueError("invalid inbox read")
    raw_id = record.get("id")
    if raw_id is None or raw_id == "":
        message_id = synthesize(channel, sender, text, created)
    else:
        message_id = inbox_id_or_none(raw_id)
        if message_id is None:
            raise ValueError("invalid inbox id")
    entry = {
        "id": message_id, "channel": channel, "source": source,
        "kind": _label_or_raise(record.get("kind"), "kind", 128, "message"),
        "title": _label_or_raise(record.get("title"), "title", _TITLE_MAX),
        "sender": sender, "text": text,
        "created_at": inbox_created_or_none(created),
        "read": read is True,
    }
    for key in OPTIONAL:
        raw = record.get(key)
        if key in _IDENTITY_KEYS and raw not in (None, ""):
            judged = inbox_id_or_none(raw)
            if judged is None:
                raise ValueError(f"invalid inbox {key}")
            entry[key] = judged
            continue
        value = _label_or_raise(raw, key)
        if value:
            entry[key] = value
    return entry


def clean_triage(value: Any) -> Optional[dict]:
    """Stored triage sub-record read shape; garbage reads None."""
    if type(value) is not dict:
        return None

    def _list(key):
        raw = value.get(key)
        if type(raw) is not list:
            return []
        return [inbox_label_or_empty(v, 1000) for v in raw[:50]
                if inbox_label_or_empty(v, 1000)]
    # Shadow spellings are the same enum word (triage-check-b):
    # fullwidth/upper "sent" read "new" and reopened a closed
    # triage, fullwidth "spam" read "other". NFKC-fold, then the
    # enum authority returns the canonical table word.
    from .enum_value import canonical_enum_folded_or_none

    def _enum(key, allowed, default):
        raw = inbox_label_or_empty(value.get(key), 64)
        folded = unicodedata.normalize("NFKC", raw)
        return canonical_enum_folded_or_none(
            folded, allowed) or default

    category = _enum("category", TRIAGE_CATEGORIES, "other")
    priority = _enum("priority", TRIAGE_PRIORITIES, "normal")
    status = _enum("status", TRIAGE_STATUSES, "new")
    receipt = value.get("send_receipt")
    if type(receipt) is dict:
        try:
            encoded = json.dumps(receipt, allow_nan=False)
        except (TypeError, ValueError, RecursionError):
            receipt = None
        else:
            from src.common.redaction import _is_secret_key

            def _has_secret(node):
                if type(node) is dict:
                    return any((type(k) is str and (_is_secret_key(k)
                               or _shadow_or_secret(k)))
                               or _has_secret(v) for k, v in node.items())
                if type(node) is list:
                    return any(_has_secret(v) for v in node)
                return type(node) is str and _shadow_or_secret(node)
            if len(encoded) > 10_000 or _has_secret(receipt):
                receipt = None
            else:
                receipt = json.loads(encoded)
    elif receipt is not None:
        receipt = inbox_label_or_empty(receipt, 1000) or None
    draft = inbox_text_or_empty(value.get("draft_reply"), _DRAFT_MAX)
    if _shadow_or_secret(draft):
        draft = ""
    send_error = inbox_text_or_empty(value.get("send_error"), 1000)
    if _shadow_or_secret(send_error):
        send_error = ""
    return {
        "category": category,
        "priority": priority,
        "reasons": _list("reasons"), "points": _list("points"),
        "draft_reply": draft,
        "todo": inbox_label_or_empty(value.get("todo"), 1000),
        "method": inbox_label_or_empty(value.get("method"), 64) or "rule",
        "needs_owner_attention": inbox_flag(
            value.get("needs_owner_attention")),
        "status": status,
        "approval_id": inbox_id_or_none(value.get("approval_id")) or "",
        "send_receipt": receipt,
        "triaged_at": inbox_created_or_none(value.get("triaged_at")),
        # extra triage bookkeeping kept only as bounded labels
        **{k: inbox_label_or_empty(value.get(k), 1000)
           for k in ("triaged_by", "edited_at", "edited_by", "archived_at",
                     "archived_by", "sent_at", "sent_by", "send_to",
                     "send_subject", "draft_sha256")
           if inbox_label_or_empty(value.get(k), 1000)},
        **({"send_error": send_error} if send_error else {}),
    }


def judged_update_fields(fields: Any) -> dict:
    """Only triage/read may update; identity/owner/space never."""
    if type(fields) is not dict or not fields \
            or set(fields) - {"triage", "read"}:
        raise ValueError("invalid inbox update fields")
    out: dict = {}
    if "read" in fields:
        if type(fields["read"]) is not bool:
            raise ValueError("invalid inbox read")
        out["read"] = fields["read"]
    if "triage" in fields:
        raw = fields["triage"]
        if type(raw) is not dict:
            raise ValueError("invalid inbox triage")
        try:
            encoded = json.dumps(raw, allow_nan=False)
        except (TypeError, ValueError, RecursionError) as exc:
            raise ValueError("invalid inbox triage") from exc
        if len(encoded) > 200_000:
            raise ValueError("invalid inbox triage")
        from src.common.redaction import _is_secret_key

        def _scan(node):
            if type(node) is dict:
                for k, v in node.items():
                    if type(k) is str and _is_secret_key(k):
                        raise ValueError("invalid inbox triage secret key")
                    _scan(v)
            elif type(node) is list:
                for v in node:
                    _scan(v)
        _scan(raw)
        cleaned = clean_triage(raw)
        if cleaned is None:
            raise ValueError("invalid inbox triage")
        # draft length judged on the raw value, not the truncated read
        draft = raw.get("draft_reply")
        if draft is not None and (type(draft) is not str
                                  or len(draft) > _DRAFT_MAX):
            raise ValueError("invalid inbox draft_reply")
        out["triage"] = {**cleaned,
                         **{k: v for k, v in raw.items()
                            if k in ("status", "category")
                            and cleaned.get(k) == v}}
    return out


def clean_external_row(row: Any) -> Optional[dict]:
    """Stored external row read shape; garbage row reads None."""
    if type(row) is not dict:
        return None
    message_id = inbox_id_or_none(row.get("id"))
    channel = inbox_label_or_empty(row.get("channel"), 64)
    if message_id is None or channel not in CHANNELS:
        return None
    source = inbox_label_or_empty(row.get("source"), 64)
    entry = {
        "id": message_id, "channel": channel,
        "source": source if source in SOURCES else "inbound",
        "kind": inbox_label_or_empty(row.get("kind"), 128) or "message",
        "title": inbox_label_or_empty(row.get("title"), _TITLE_MAX),
        "sender": inbox_label_or_empty(row.get("sender")),
        "text": inbox_text_or_empty(row.get("text")),
        "created_at": inbox_created_or_none(row.get("created_at")),
        "read": inbox_flag(row.get("read")),
    }
    for key in OPTIONAL:
        if key in _IDENTITY_KEYS:
            judged = inbox_id_or_none(row.get(key))
            if judged:
                entry[key] = judged
            continue
        value = inbox_label_or_empty(row.get(key))
        if value:
            entry[key] = value
    triage = clean_triage(row.get("triage"))
    if triage is not None:
        entry["triage"] = triage
    return entry


def clean_dedupe_row(row: Any) -> Optional[dict]:
    if type(row) is not dict:
        return None
    key = inbox_id_or_none(row.get("key"))
    if key is None:
        return None
    state = inbox_label_or_empty(row.get("state"), 64)
    seen = row.get("seen_at")
    seen = inbox_created_or_none(seen) \
        if type(seen) in (int, float) else None
    ttl = row.get("ttl")
    ttl = ttl + 0.0 if type(ttl) in (int, float) \
        and math.isfinite(ttl) and 0 < ttl <= 7 * 86400 else None
    return {"key": key, "seen_at": seen,
            "state": state if state in ("claimed", "committed") else "claimed",
            "ttl": ttl}


def judged_dedupe_key(value: Any) -> str:
    key = inbox_id_or_none(value)
    if key is None:
        raise ValueError("dedupe key is required")
    return key


def legacy_id_set(value: Any) -> set:
    """Bare string is one id; containers/evil items dropped."""
    if type(value) is str:
        one = inbox_id_or_none(value)
        return {one} if one else set()
    if type(value) not in (list, tuple, set, frozenset):
        return set()
    return {i for i in (inbox_id_or_none(v) for v in list(value)[:1000])
            if i}
