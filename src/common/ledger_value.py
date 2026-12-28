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


# -- Ledger check B (2026-12-26): expense / upgrade / selfmod
# ledgers beside the finance ledger.  Same rule: shape garbage
# is refused on write and cleaned on read, never str()-ified
# into the record and never allowed to poison later reads.

#: One expense beyond this (10^13 yuan in cents) is not an
#: expense; it is also far inside SQLite's int64, so the store
#: never raises OverflowError on a gateway-supplied amount.
MAX_EXPENSE_CENTS = 10 ** 15
MAX_EXPENSE_CATEGORY_CHARS = 50
MAX_EXPENSE_MERCHANT_CHARS = 200
MAX_EXPENSE_SOURCE_CHARS = 32
MAX_EXPENSE_OCR_CHARS = 20000
MAX_LEDGER_ID_CHARS = 128
#: Account-id set bound for IN (...) faces (SQLite variables).
MAX_LEDGER_ACCOUNT_IDS = 10000
MAX_LEDGER_LABEL_CHARS = 128
MAX_LEDGER_VERSION_CHARS = 128
MAX_LEDGER_PATH_CHARS = 4096
#: Diagnostic reason text: truncated with a marker past this,
#: never refused -- losing the failure record is worse.
MAX_LEDGER_REASON_CHARS = 10000
MAX_LEDGER_DETAIL_CHARS = 1000000
MAX_SELFMOD_TITLE_CHARS = 500
MAX_SELFMOD_RATIONALE_CHARS = 10000
MAX_SELFMOD_DIFF_CHARS = 5000000
MAX_SELFMOD_EDITS = 1000
MAX_SELFMOD_COMMAND_PARTS = 100


def expense_amount_or_none(value: Any) -> Optional[int]:
    """Expense cents: a true int in (0, MAX], else None.

    Bool landed as 1 cent, float as a REAL in an INTEGER
    column, a string crashed the comparison, and a huge int
    crashed SQLite binding (gateway amount had no ceiling).
    """
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 0 < value <= MAX_EXPENSE_CENTS else None


def ledger_id_or_none(value: Any) -> Optional[str]:
    """Single-line ledger row id within cap, else None."""
    return _clean_text(value, MAX_LEDGER_ID_CHARS)


def expense_category_or_none(value: Any) -> Optional[str]:
    return _clean_text(value, MAX_EXPENSE_CATEGORY_CHARS)


def _clean_optional_text(value: Any, cap: int) -> Optional[str]:
    """Optional single-line text: empty stays empty."""
    if isinstance(value, str) and not value.strip():
        return ""
    return _clean_text(value, cap)


def expense_merchant_or_none(value: Any) -> Optional[str]:
    return _clean_optional_text(value, MAX_EXPENSE_MERCHANT_CHARS)


def expense_source_or_none(value: Any) -> Optional[str]:
    return _clean_text(value, MAX_EXPENSE_SOURCE_CHARS)


def expense_account_or_none(value: Any) -> Optional[str]:
    """Expense account id; empty is the legacy root account."""
    return _clean_optional_text(value, MAX_LEDGER_ID_CHARS)


def expense_ocr_or_none(value: Any) -> Optional[str]:
    """OCR text: multi-line, bounded, string only."""
    if not isinstance(value, str) or len(value) > MAX_EXPENSE_OCR_CHARS:
        return None
    if any(unicodedata.category(ch) == "Cc" and ch not in "\n\r\t"
           for ch in value):
        return None
    return value


def ledger_account_ids_or_none(value: Any) -> Optional[list]:
    """Account-id set for list/delete faces.

    None stays None (unfiltered).  A bare string is ONE
    account -- iterating it per character let
    ``account_ids="alice"`` list and delete expenses of
    account ``"a"``.  Non-string entries are dropped
    fail-closed; an unrecognised container reads as the
    empty set (matches nothing), never as unfiltered.
    """
    if value is None:
        return None
    if isinstance(value, str):
        return [value]
    if isinstance(value, (list, tuple, set, frozenset)):
        ids = [item for item in value if isinstance(item, str)]
        return ids[:MAX_LEDGER_ACCOUNT_IDS]
    return []


def ledger_period_or_none(year: Any, month: Any):
    """(year, month) each None or a true int in range.

    Month 13 silently read empty, a float crashed the
    format, and True read as year 1.
    """
    def _part(v, low, high):
        if v is None:
            return None, True
        if isinstance(v, bool) or not isinstance(v, int):
            return None, False
        return (v, True) if low <= v <= high else (None, False)

    clean_year, ok_year = _part(year, 1900, 2200)
    clean_month, ok_month = _part(month, 1, 12)
    if not (ok_year and ok_month):
        return None
    return clean_year, clean_month


def ledger_label_or_none(value: Any) -> Optional[str]:
    """kind/status label: single-line token within cap."""
    return _clean_text(value, MAX_LEDGER_LABEL_CHARS)


def ledger_version_or_none(value: Any) -> Optional[str]:
    if value is None:
        return None
    return _clean_optional_text(value, MAX_LEDGER_VERSION_CHARS)


def ledger_path_or_none(value: Any) -> Optional[str]:
    if value is None:
        return None
    return _clean_optional_text(value, MAX_LEDGER_PATH_CHARS)


def ledger_reason_text(value: Any) -> Optional[str]:
    """Diagnostic reason: string only, truncated with marker."""
    if value is None:
        return ""
    if not isinstance(value, str):
        return None
    if len(value) > MAX_LEDGER_REASON_CHARS:
        return value[:MAX_LEDGER_REASON_CHARS] + "…[truncated]"
    return value


def ledger_detail_or_none(value: Any) -> Optional[dict]:
    """Detail payload: a dict (or None for empty), else None.

    A list detail landed whole and read back as a list where
    every consumer expects a dict.
    """
    if value is None:
        return {}
    return value if isinstance(value, dict) else None


def stored_detail_or_empty(value: Any) -> dict:
    """Read face: stored detail shape cleaned to a dict."""
    return value if isinstance(value, dict) else {}


def stored_text_or_empty(value: Any) -> str:
    return value if isinstance(value, str) else ""


def stored_text_or_none(value: Any) -> Optional[str]:
    return value if isinstance(value, str) and value else None


# -- Ledger check C (2026-12-27): economy batch ledger faces
# (ledger_report / estimate_costs).  Bare-string rows were
# iterated per character, short rows crashed IndexError,
# unhashable/container model identities crashed or rode into
# the report as keys, and a tampered core verdict (identity
# out of range, unknown="false", container cost/status)
# crashed or rode through.  Same rule: judge shape here,
# refuse garbage before any IPC, fail closed on verdicts.

MAX_LEDGER_MODEL_CHARS = 256
MAX_LEDGER_BATCH_ROWS = 100000
LEDGER_PRICING_STATUSES = ("priced", "unknown")


def ledger_model_or_none(value: Any) -> Optional[str]:
    """Model identity: single-line bounded text, else None."""
    return _clean_text(value, MAX_LEDGER_MODEL_CHARS)


def ledger_batch_rows_or_none(value: Any) -> Optional[list]:
    """Batch ledger rows normalized to 5-tuples, else None.

    Rows are (model, tokens_in, tokens_out[, cache_read,
    cache_write]).  A bare string/dict/None is not rows
    (iterating it priced characters/keys); a short or
    over-long row and a garbage model refuse the batch
    whole -- pricing half a ledger silently is worse.
    Token values keep their typed-fact judgement in the
    core adapter; only row/model shape judges here.
    """
    if value is None or isinstance(value, (str, bytes, dict)):
        return None
    try:
        rows = list(value)
    except TypeError:
        return None
    if len(rows) > MAX_LEDGER_BATCH_ROWS:
        return None
    normalized = []
    for row in rows:
        if not isinstance(row, (list, tuple)) or not 3 <= len(row) <= 5:
            return None
        model = ledger_model_or_none(row[0])
        if model is None:
            return None
        normalized.append((
            model, row[1], row[2],
            row[3] if len(row) > 3 else 0,
            row[4] if len(row) > 4 else 0,
        ))
    return normalized


def ledger_index_or_none(value: Any, count: int) -> Optional[int]:
    """Verdict identity index: true int inside range."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 0 <= value < count else None


def ledger_count_or_none(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 0 <= value <= MAX_LEDGER_BATCH_ROWS else None


def ledger_flag_or_none(value: Any) -> Optional[bool]:
    """Verdict flag: only a true bool (\"false\" is not False)."""
    return value if isinstance(value, bool) else None


_ROUND6_TEXT = re.compile(r"-?(?:0|[1-9]\d*)(?:\.\d+)?\Z")


def ledger_money_or_none(value: Any) -> Optional[float]:
    """Verdict money: finite non-negative number, else None.

    The TS billing core returns round6 money as a canonical
    decimal string (``"0.5"``), never a JSON number; that
    exact form is accepted, other strings (``nan``/``inf``/
    exponent/underscore/space forms) still refuse.
    """
    if isinstance(value, str):
        if len(value) > 64 or not _ROUND6_TEXT.match(value):
            return None
        value = float(value)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    amount = float(value)
    if amount != amount or amount in (float("inf"), float("-inf")):
        return None
    return amount if amount >= 0 else None


def ledger_pricing_status_or_none(value: Any) -> Optional[str]:
    return value if value in LEDGER_PRICING_STATUSES else None


# -- Ledger check D (2026-12-27): ops usage-ledger drilldown
# adapter + verdict backfill.  The TS core judges which rows
# are kept; this authority judges only the Python-side shape
# crossing to/from it.  Before: a tampered verdict index -1
# wrapped to another row, count 999 / duplicate indices /
# a total that did not reconcile rode through, a container
# error crashed unhashable and a secret error string echoed,
# a container actor matched a filter equal to its repr,
# secret container fields rode the output and the filters
# echo, evil __bool__/__int__ hooks ran, a 100k-digit token
# int crossed IPC whole, and bare-string/dict rows were
# iterated per character/key with no row bound.

MAX_DRILL_TEXT_CHARS = 1024
#: Token/limit decimal magnitude bound (digits).
MAX_DRILL_DECIMAL_DIGITS = 64
DRILL_ERROR_NAMES = ("ValueError", "TypeError",
                     "OverflowError", "AttributeError")
_DRILL_TEXT_FIELDS = frozenset({
    "actor", "model", "key_id", "session_id",
    "correlation_id", "route_grade", "created_at",
    "pricing_status"})
_DRILL_DECIMAL = re.compile(r"-?(?:0|[1-9]\d*)\Z")


def drill_truthy(value: Any) -> bool:
    """Truthiness without running object hooks.

    Exact scalars/containers keep Python truthiness; any
    other object reads truthy (the default) and its
    ``__bool__``/``__len__`` never runs.
    """
    kind = type(value)
    if value is None or value is False:
        return False
    if value is True:
        return True
    if kind in (int, float, complex):
        return value != 0
    if kind in (str, bytes, list, tuple, dict, set,
                frozenset):
        return len(value) > 0
    return True


def drill_text_or_none(value: Any) -> Optional[str]:
    """Exact bounded text (empty allowed), else None.

    Subclasses are refused: their hooks never run and a
    container identity can never match its repr filter.
    """
    if type(value) is str and len(value) <= MAX_DRILL_TEXT_CHARS:
        return value
    return None


def drill_rows_or_none(value: Any) -> Optional[list]:
    """Drilldown rows: exact list/tuple within bound.

    A bare string/dict is not rows (iterating it judged
    characters/keys); generator sources are outside the
    typed surface per the TS core contract.
    """
    if type(value) not in (list, tuple):
        return None
    if len(value) > MAX_LEDGER_BATCH_ROWS:
        return None
    return list(value)


def drill_int_fact(value: Any) -> dict:
    """int(value) outcome fact, exact types only, bounded.

    Evil ``__int__`` never runs (reads TypeError, as a
    container did); a huge int reads OverflowError instead
    of crossing IPC as a 100k-digit decimal.
    """
    truthy = drill_truthy(value)
    kind = type(value)
    converted = None
    error = None
    if kind is bool:
        converted = int(value)
    elif kind is int:
        if abs(value) >= 10 ** MAX_DRILL_DECIMAL_DIGITS:
            error = "OverflowError"
        else:
            converted = value
    elif kind is float:
        try:
            converted = int(value)
        except (OverflowError, ValueError) as exc:
            error = type(exc).__name__
    elif kind in (str, bytes) and len(value) <= 64:
        try:
            converted = int(value)
        except ValueError:
            error = "ValueError"
    elif kind in (str, bytes):
        error = "OverflowError"
    else:
        error = "TypeError"
    return {"truthy": truthy,
            "value": None if error else str(converted),
            "error": error}


def drill_field_or_none(field: str, value: Any) -> Any:
    """Output field cleaned: garbage reads None, never rides.

    Text fields keep exact bounded text; token/cost fields
    keep exact finite numbers or bounded numeric text.
    """
    if field in _DRILL_TEXT_FIELDS:
        return drill_text_or_none(value)
    kind = type(value)
    if kind is int and abs(value) < 10 ** MAX_DRILL_DECIMAL_DIGITS:
        return value
    if kind is float and value == value \
            and value not in (float("inf"), float("-inf")):
        return value
    if kind is str and len(value) <= 64:
        return value
    return None


def drill_verdict_or_none(value: Any, row_count: int) -> Optional[dict]:
    """TS drilldown verdict judged before refill, else None.

    Exact TS shape only: an error verdict is exactly
    ``{"error": <known name>}``; a success verdict's items
    are strictly increasing in-range indices whose decimal
    totals reconcile with count and total_tokens.  Garbage
    (index -1 wrap, count 999, duplicate, secret extra key)
    refuses whole -- no row is fabricated or swapped.
    """
    if type(value) is not dict:
        return None
    if set(value) == {"error"}:
        error = value["error"]
        if error in DRILL_ERROR_NAMES:
            return {"error": error}
        return None
    if set(value) != {"items", "count", "total_tokens",
                      "error"} or value["error"] is not None:
        return None
    items = value["items"]
    if type(items) is not list or len(items) > row_count:
        return None
    if type(value["count"]) is not int \
            or value["count"] != len(items):
        return None
    judged_items = []
    total = 0
    previous = -1
    for item in items:
        if type(item) is not dict \
                or set(item) != {"index", "total_tokens"}:
            return None
        index = ledger_index_or_none(item["index"], row_count)
        if index is None or index <= previous:
            return None
        previous = index
        text = item["total_tokens"]
        if type(text) is not str or len(text) > 70 \
                or not _DRILL_DECIMAL.match(text):
            return None
        amount = int(text)
        total += amount
        judged_items.append(
            {"index": index, "total_tokens": amount})
    total_text = value["total_tokens"]
    if type(total_text) is not str or len(total_text) > 76 \
            or not _DRILL_DECIMAL.match(total_text) \
            or int(total_text) != total:
        return None
    return {"items": judged_items, "count": len(items),
            "total_tokens": total, "error": None}
