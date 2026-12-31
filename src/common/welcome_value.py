"""Welcome judgement: greeting names + first-run wizard inputs.

Single authority for the welcome surfaces (external draft greeting,
first-run wizard model setup).  Before this module the greeting
took ``(contact.get("name") or "").split(" ")[0]`` -- a stored
non-string name crashed the draft, a newline in the name injected
extra lines into the outbound draft (``Dear Alice\\nBcc: ...``),
the template ``{name}`` carried the raw name unbounded, the
wizard read any truthy ``enabled`` (the string ``"false"``) as
"model configured" and skipped setup, and wizard model
name/base_url/api_key were stored unvalidated.

Judgement here is fail-closed and honest: a bad greeting name
reads as no name (``Hello,``), never a fabricated one; a bad
wizard input is rejected, never silently stored.

Greeting-check 2026-12-26 extended this authority to the other
greeting surfaces: quoted references inside greeting drafts
(inbox triage subject, support template customer quote) are
single-line bounded here, never raw external text with injected
lines, control/format characters, or lone surrogates.
"""
from __future__ import annotations

from src.common.policy_value import JOINER_CHARS, HTTP_SCHEMES
from src.common.policy_value import CONTROL_FORMAT_CATEGORIES
from src.common.policy_value import WHITESPACE_JOINER_CHARS

import unicodedata
from typing import Any
from urllib.parse import urlsplit

MAX_GREETING_NAME = 64
MAX_CONTACT_NAME = 128

# Format characters that can disguise a name (bidi overrides,
# zero-width joiner kept for emoji/Indic scripts, ZWNJ kept).
_BAD_FORMAT = {"\u200b", "\u2060", "\ufeff"}


def _clean_name(value: Any, max_chars: int) -> str:
    if not isinstance(value, str):
        return ""
    text = unicodedata.normalize("NFC", value)
    for ch in text:
        if ch in _BAD_FORMAT:
            return ""
        cat = unicodedata.category(ch)
        if cat == "Cs":
            return ""
        if cat in CONTROL_FORMAT_CATEGORIES and ch not in WHITESPACE_JOINER_CHARS:
            return ""
    collapsed = " ".join(text.split())
    if not collapsed or len(collapsed) > max_chars:
        return ""
    return collapsed


def contact_name_or_empty(value: Any) -> str:
    """Full contact name for draft templates, single-line bounded.

    Non-string/overlong/control-carrying names read as empty so
    the template never carries injected lines.
    """
    return _clean_name(value, MAX_CONTACT_NAME)


def greeting_first_name(value: Any) -> str:
    """First name for ``Dear X,`` or empty (caller says Hello,)."""
    if not isinstance(value, str):
        return ""
    # Only the first line may greet: a name that starts with a
    # newline is an injected header line, not a name.
    full = _clean_name(value.splitlines()[0] if value.splitlines()
                       else "", MAX_CONTACT_NAME)
    if not full:
        return ""
    first = full.split(" ")[0].strip("\"'\u201c\u201d\u2018\u2019()[]{}<>")
    first = first.rstrip(",:;\u3002\uff0e")
    if not first or len(first) > MAX_GREETING_NAME:
        return ""
    return first


def greeting_quote_or_empty(value: Any, max_chars: Any) -> str:
    """Quoted reference inside a greeting draft, single-line bounded.

    External titles/customer text quoted after ``Hello,`` must
    not inject extra lines, control/format characters, or lone
    surrogates into the outbound draft. Whitespace (including
    newlines) collapses to one space and the quote truncates to
    ``max_chars``; non-string, control-carrying, or surrogate-
    carrying values read as empty so the greeting stays honest
    without a fabricated reference. Credential scrubbing stays
    with the caller (governance).
    """
    if type(max_chars) is not int:
        return ""
    if max_chars < 1 or not isinstance(value, str):
        return ""
    text = unicodedata.normalize("NFC", value)
    for ch in text:
        if ch in _BAD_FORMAT:
            return ""
        cat = unicodedata.category(ch)
        if cat == "Cs":
            return ""
        if cat in CONTROL_FORMAT_CATEGORIES and ch not in WHITESPACE_JOINER_CHARS:
            return ""
    collapsed = " ".join(text.split())
    return collapsed[:max_chars].rstrip()


def model_item_enabled(item: Any) -> bool:
    """True only when a stored model row is really enabled.

    ``enabled: "false"`` must not read as configured (the wizard
    would skip model setup and chat would stay unusable).
    """
    if type(item) is not dict:
        return False
    from src.common.bool_value import parse_bool

    return parse_bool(item.get("enabled"), False) is True


def wizard_text_or_none(value: Any, max_chars: int) -> str | None:
    """Bounded single-line wizard input, or None when invalid."""
    if not isinstance(value, str) or type(max_chars) is not int:
        return None
    text = value.strip()
    if not text or len(text) > max_chars:
        return None
    if any(unicodedata.category(ch) in CONTROL_FORMAT_CATEGORIES
           and ch not in JOINER_CHARS for ch in text):
        return None
    return text


def wizard_base_url_or_none(value: Any) -> str | None:
    """http(s) base URL with a host, or None when invalid."""
    text = wizard_text_or_none(value, 512)
    if text is None or any(ch.isspace() for ch in text):
        return None
    try:
        parts = urlsplit(text)
    except ValueError:
        return None
    if parts.scheme not in HTTP_SCHEMES or not parts.netloc:
        return None
    return text
