"""Finance-ledger judgement (ledger check 2026-12-26).

Single authority for the finance ledger's identity and
date faces.  The old write faces str()-ified whatever
arrived: an account name of ``["Cash"]`` landed as the
repr ``"['Cash']"``, a 100k-char name landed whole, and a
newline in the name injected a fake transaction line
into the Beancount export (the memo face was bounded in
memo-check; the account name beside it was not).
``space_id`` was str()-ified the same way, so a list
became a Space of its own.  Period bounds were compared
as raw strings, so ``since="garbage"`` silently read as
an empty ledger and a reversed tax period silently
produced a zero worksheet.

Invalid reads None so the caller refuses the write/read
fail-closed; nothing is truncated or str()-ified into
the financial record.
"""
from __future__ import annotations

import re
import unicodedata
from datetime import date
from typing import Any, Optional

MAX_ACCOUNT_NAME_CHARS = 100
MAX_SPACE_ID_CHARS = 128
#: A double-entry posting beyond this is not a posting.
MAX_ENTRY_LINES = 1000
#: A chart of accounts beyond this in one Space is not a
#: chart; each add rewrites the whole ledger file.
MAX_ACCOUNTS_PER_SPACE = 10000
#: The five account types; sole judgement in
#: account_type_or_none (account-check 2026-12-26).
ACCOUNT_TYPES = ("asset", "liability", "equity",
                 "income", "expense")
#: Bidi/zero-width format characters that spoof account
#: identity (a second, visually identical account).
#: ZWNJ/ZWJ stay allowed: they are meaningful in names.
_SPOOF_FORMAT = frozenset(
    "\u200b\u200e\u200f\u061c\ufeff"
    "\u202a\u202b\u202c\u202d\u202e"
    "\u2066\u2067\u2068\u2069")

_DATE_SHAPE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _clean_text(value: Any, cap: int) -> Optional[str]:
    if not isinstance(value, str):
        return None
    # NFC canonical identity (account-check 2026-12-26):
    # the same visual name in NFD was a second account,
    # and posting in the other normalization missed it.
    trimmed = unicodedata.normalize("NFC", value.strip())
    if not trimmed or len(trimmed) > cap:
        return None
    if any(unicodedata.category(ch) == "Cc"
           or ch in _SPOOF_FORMAT for ch in trimmed):
        return None
    return trimmed


def account_type_or_none(value: Any) -> Optional[str]:
    """Canonical account type, else None.

    The write face compared raw: ``" Asset "`` was refused
    while name/currency beside it were normalized, and a
    legacy ``" Income "`` row was silently dropped from
    the tax worksheet (kind check on the raw string).
    """
    if not isinstance(value, str):
        return None
    kind = value.strip().lower()
    return kind if kind in ACCOUNT_TYPES else None


def account_name_or_none(value: Any) -> Optional[str]:
    """Trimmed single-line account name within cap, or None."""
    return _clean_text(value, MAX_ACCOUNT_NAME_CHARS)


def space_id_or_none(value: Any) -> Optional[str]:
    """Trimmed single-line Space id within cap, or None."""
    return _clean_text(value, MAX_SPACE_ID_CHARS)


def ledger_date_or_none(value: Any) -> Optional[str]:
    """Canonical ``YYYY-MM-DD`` ledger date, or None.

    Strict shape: an int ``20261201`` or a datetime string
    is not a ledger date, and an impossible day
    (``2026-02-31``) is refused rather than compared as a
    string bound that silently matches nothing/everything.
    """
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not _DATE_SHAPE.match(text):
        return None
    try:
        return date.fromisoformat(text).isoformat()
    except ValueError:
        return None


def name_for_export(value: Any) -> str:
    """One-line export form of a stored (possibly legacy) name.

    Legacy rows may hold control characters written before
    this authority; export must neither crash nor let a
    name inject extra Beancount lines.
    """
    text = value if isinstance(value, str) else ""
    cleaned = "".join(
        " " if unicodedata.category(ch) == "Cc" else ch
        for ch in text)
    return " ".join(cleaned.split())
