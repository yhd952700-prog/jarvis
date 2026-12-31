"""Draft text judgement (draft check 2026-12-26).

Single authority for draft text faces that had no judgement of
their own: support-draft channel/customer/message/model text and
approve edits, social-queue draft text, and task-draft intake
fields.  State machines, Space gates, platform whitelist and
truncation lengths stay with their existing authorities (TS
cores for support/social); this module only judges the text
itself.

Two faces, because the callers differ:

- ``draft_label_or_none`` / ``draft_body_or_none`` refuse:
  non-string, control characters (body keeps newline/tab),
  lone surrogates and bidi/format characters read None so the
  write is refused and retryable, never str()-ified into a
  repr or stored verbatim.  ``None``/blank reads "" (unset).
  Before this, a list message was stored as ``"['hi']"``, a
  newline channel/customer rode into the sender face, and
  model draft text was only truncated -- credential-shaped
  spans included (greeting-check registered residual).
- ``clean_draft_label`` / ``clean_draft_body`` clean external
  intake (mail subject/sender, WhatsApp title): unsafe
  characters become spaces, label whitespace collapses to one
  line, and the result is bounded.  One hostile email must
  not break the whole sync batch, and an unbounded subject
  must not land in the store or a later task title.
"""
from __future__ import annotations

import unicodedata
from typing import Any, Optional
from src.common.policy_value import JOINER_CHARS

#: Task-draft intake caps (title later becomes a task title).
TASK_DRAFT_CAPS = {
    "source": 64,
    "title": 500,
    "detail": 5000,
    "external_ref": 512,
    "from_label": 200,
    "account_id": 200,
}

# ZWNJ/ZWJ are legitimate in some scripts/emoji; every other
# format character (bidi controls, BOM, word joiner) is refused.
_FORMAT_KEEP = frozenset(JOINER_CHARS)


def _unsafe(char: str, *, body: bool) -> bool:
    code = ord(char)
    if 0xD800 <= code <= 0xDFFF:
        return True
    if body is True and char in "\n\t":
        return False
    category = unicodedata.category(char)
    if category == "Cc":
        return True
    return category == "Cf" and char not in _FORMAT_KEEP


def draft_label_or_none(value: Any) -> Optional[str]:
    """Trimmed single-line label, "" unset, None invalid.

    Length truncation stays with the caller/TS core; this only
    refuses text that must never be stored or sent as a label.
    """
    if value is None:
        return ""
    if not isinstance(value, str):
        return None
    trimmed = value.strip()
    if any(_unsafe(char, body=False) for char in trimmed):
        return None
    return trimmed


def draft_body_or_none(value: Any) -> Optional[str]:
    """Multiline draft body, "" unset, None invalid.

    CRLF/CR normalize to LF; newline and tab are legitimate
    draft text, other controls/surrogates/format chars refuse.
    """
    if value is None:
        return ""
    if not isinstance(value, str):
        return None
    text = value.replace("\r\n", "\n").replace("\r", "\n").strip()
    if any(_unsafe(char, body=True) for char in text):
        return None
    return text


def clean_draft_label(value: Any, max_chars: int) -> str:
    """External intake label: one bounded clean line, "" if none."""
    if not isinstance(value, str) or type(max_chars) is not int \
            or max_chars <= 0:
        return ""
    cleaned = "".join(
        " " if _unsafe(char, body=False) else char for char in value)
    return " ".join(cleaned.split())[:max_chars].strip()


def clean_draft_body(value: Any, max_chars: int) -> str:
    """External intake body: bounded clean multiline, "" if none."""
    if not isinstance(value, str) or type(max_chars) is not int \
            or max_chars <= 0:
        return ""
    text = value.replace("\r\n", "\n").replace("\r", "\n")
    cleaned = "".join(
        " " if _unsafe(char, body=True) else char for char in text)
    return cleaned.strip()[:max_chars].strip()


#: Skill-draft state keys extra metadata must never override.
SKILL_DRAFT_RESERVED = frozenset({
    "origin", "status", "grade", "slug", "role", "plan_id", "task_id",
    "learned_from", "approved_by", "approved_at", "rejected_by",
    "rejected_at", "default_available", "registered_at", "risk_findings",
})
_SECRET_KEY_PARTS = ("key", "token", "secret", "password", "credential")


def draft_grade_or_none(value: Any) -> Optional[str]:
    """Only exact A/B/D grades are real; anything else is None."""
    return value if type(value) is str and value in ("A", "B", "D") else None


def record_metadata(record: Any) -> dict:
    """Metadata dict of a possibly tampered record, {} if garbage."""
    if not type(record) is dict:
        return {}
    metadata = record.get("metadata")
    return metadata if type(metadata) is dict else {}


def clean_extra_metadata(value: Any, *, allow_reserved: bool = False) -> dict:
    """Bounded extra metadata: reserved/secret keys dropped.

    Values keep only bounded JSON-ish shapes (str/int/float/bool/
    None, flat lists/dicts of those); containers with secret keys
    or unbounded text never ride into the store.
    """
    if type(value) is not dict:
        return {}
    cleaned: dict = {}
    for key, item in list(value.items())[:50]:
        if type(key) is not str or not key or len(key) > 100:
            continue
        if key in SKILL_DRAFT_RESERVED and allow_reserved is not True:
            continue
        if key not in ("auto_source_key", "review_evidence_key") and any(
                part in key.lower() for part in _SECRET_KEY_PARTS):
            continue
        judged = _bounded_value(item)
        if judged is not _DROP:
            cleaned[key] = judged
    return cleaned


class _Drop:
    pass


_DROP = _Drop()


def _bounded_value(item: Any) -> Any:
    if item is None or type(item) is bool:
        return item
    if type(item) in (int, float):
        return item if item == item and abs(item) != float("inf") else _DROP
    if type(item) is str:
        label = draft_label_or_none(item[:2000])
        return label[:500] if label else _DROP
    if type(item) is list:
        out = []
        for entry in item[:300]:
            judged = _bounded_value(entry) if type(entry) not in (list, dict) else _DROP
            if judged is not _DROP:
                out.append(judged)
        return out
    if type(item) is dict:
        out = {}
        for key, entry in list(item.items())[:20]:
            if type(key) is not str or any(
                    part in key.lower() for part in _SECRET_KEY_PARTS):
                continue
            judged = _bounded_value(entry) if type(entry) not in (list, dict) else _DROP
            if judged is not _DROP:
                out[key[:100]] = judged
        return out
    return _DROP
