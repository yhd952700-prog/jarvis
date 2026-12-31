"""Payment-payload judgement (stripe check 2026-12-26).

Single authority for fields read from external payment
payloads (Stripe customer/charge/subscription/invoice/
product/price/payment-intent/refund).  The parse sites
used ``data.get(k, default)`` verbatim, so:

- an unknown or null status crashed the whole list read
  (``StripeSubscriptionStatus("future_status")`` raises),
  the same trap the currency judgement already fixed;
- ``amount: true`` landed in an int field, ``paid:
  "false"`` (truthy string) presented as paid, null
  descriptions and list metadata landed in str/dict
  fields, and a ``javascript:`` hosted-invoice URL was
  presented as a real invoice link;
- ``lines: [...]`` (list instead of ``{data: [...]}``)
  crashed with AttributeError.

Invalid reads as the safe default (0 / "" / False /
empty container / the enum's neutral member): one bad
field must not crash the whole read, and a junk value
is never guessed into a plausible payment fact.  URLs
delegate to the receipt judgement; currency delegates
to the locale judgement at the call site.
"""
from __future__ import annotations

import math
import unicodedata
from typing import Any, Dict, List, Optional
from src.common.policy_value import exact_bool_or_none
from src.common.policy_value import FORMAT_SEPARATOR_CATEGORIES
from src.common.policy_value import exact_dict_copy

#: Minor-unit amounts beyond this are malformed by
#: construction (Stripe caps charges far below it).
MAX_MINOR_AMOUNT = 10 ** 15
MAX_TEXT_CHARS = 2000
MAX_ID_CHARS = 255
MAX_METADATA_KEYS = 50
MAX_METADATA_VALUE_CHARS = 500
#: 2100-01-01 UTC; later timestamps are malformed.
MAX_TIMESTAMP = 4102444800


def _integral(value: Any) -> Optional[int]:
    # Exact types only: an int/float subclass hook must
    # never run inside judgement (payment-check-b).
    if type(value) is int:
        return value
    if type(value) is float and math.isfinite(value) \
            and value.is_integer():
        return int(value)
    return None


_INVISIBLE_FILLERS = frozenset(
    "\u2800\u3164\uffa0\u115f\u1160\ufffc\u17b4\u17b5")


def _canonical(value: Any) -> str:
    """Exact-str bounded NFKC spelling or "" (payment-check-b).

    Fullwidth is the same field, never a second identity;
    Zs reads as plain spaces; invisible/bidi/filler/
    noncharacter characters reject outright; a secret-shaped
    or split-secret text never rides a payment field.
    """
    if type(value) is not str or len(value) > 8192:
        return ""
    text = unicodedata.normalize("NFKC", value)
    out = []
    for ch in text:
        category = unicodedata.category(ch)
        if category == "Zs":
            out.append(" ")
        elif ch in _INVISIBLE_FILLERS or category in FORMAT_SEPARATOR_CATEGORIES \
                or 0xFDD0 <= ord(ch) <= 0xFDEF \
                or (ord(ch) & 0xFFFE) == 0xFFFE:
            return ""
        else:
            out.append(ch)
    text = "".join(out).strip()
    if text:
        from src.common.audit_value import _split_secret
        from src.common.redaction import redact_text

        if _split_secret(text) or redact_text(text) != text:
            return ""
    return text


def minor_amount_or_zero(value: Any) -> int:
    """Non-negative minor-unit amount, or 0 when invalid."""
    amount = _integral(value)
    if amount is None or amount < 0 or amount > MAX_MINOR_AMOUNT:
        return 0
    return amount


def signed_amount_or_zero(value: Any) -> int:
    """Signed minor-unit amount (balances, credits), or 0."""
    amount = _integral(value)
    if amount is None or abs(amount) > MAX_MINOR_AMOUNT:
        return 0
    return amount


def optional_minor_amount(value: Any) -> Optional[int]:
    """Minor-unit amount, or None when absent/invalid."""
    if value is None:
        return None
    amount = _integral(value)
    if amount is None or amount < 0 or amount > MAX_MINOR_AMOUNT:
        return None
    return amount


def require_minor_amount(value: Any, *, allow_zero: bool = False) -> int:
    """Write-side amount: refuse junk before it reaches Stripe."""
    amount = _integral(value)
    floor = 0 if allow_zero is True else 1
    if amount is None or amount < floor or amount > MAX_MINOR_AMOUNT:
        raise ValueError(
            f"amount must be an integer of minor units >= {floor}")
    return amount


def timestamp_or_zero(value: Any) -> int:
    ts = _integral(value)
    if ts is None or ts < 0 or ts > MAX_TIMESTAMP:
        return 0
    return ts


def optional_timestamp(value: Any) -> Optional[int]:
    if value is None:
        return None
    ts = timestamp_or_zero(value)
    return ts if ts else None


def text_or_empty(value: Any, max_chars: int = MAX_TEXT_CHARS) -> str:
    """Bounded single-value text, or "" when absent/invalid."""
    text = _canonical(value)
    if type(max_chars) is not int or len(text) > max_chars:
        return ""
    if any(ord(ch) < 0x20 and ch not in "\n\t" for ch in text):
        return ""
    return text


def id_or_empty(value: Any) -> str:
    """Object id, or "" -- ids carry no whitespace/control."""
    text = text_or_empty(value, MAX_ID_CHARS)
    if any(ch.isspace() for ch in text):
        return ""
    return text


def bool_or_default(value: Any, default: bool = False) -> bool:
    """Real JSON bool only; "false"/1 are junk, not truth."""
    return value if type(value) is bool else default


optional_bool = exact_bool_or_none  # sole authority (ci-other-cluster-a18)


dict_or_empty = exact_dict_copy


def optional_dict(value: Any) -> Optional[Dict[str, Any]]:
    return dict(value) if type(value) is dict else None


def metadata_or_empty(value: Any) -> Dict[str, str]:
    """Stripe metadata is str->str, at most 50 keys."""
    if type(value) is not dict:
        return {}
    out: Dict[str, str] = {}
    seen = set()
    for key, val in list(value.items())[:MAX_METADATA_KEYS * 2]:
        canon_key = _canonical(key)
        canon_val = _canonical(val)
        if not canon_key or len(canon_key) > MAX_ID_CHARS \
                or len(canon_val) > MAX_METADATA_VALUE_CHARS \
                or (type(val) is str and val.strip() and not canon_val):
            continue
        if canon_key in seen:
            # Shadow duplicate keys conflict: drop the field,
            # never let one spelling silently win.
            out.pop(canon_key, None)
            continue
        seen.add(canon_key)
        if len(out) < MAX_METADATA_KEYS:
            out[canon_key] = canon_val
    return out


def str_list_or_empty(value: Any) -> List[str]:
    if type(value) is not list:
        return []
    out = []
    for v in value[:1000]:
        text = _canonical(v)
        if text and text not in out:
            out.append(text)
    return out


def url_list_or_empty(value: Any) -> List[str]:
    from src.common.receipt_value import receipt_url_or_empty

    if type(value) is not list:
        return []
    return [u for u in (receipt_url_or_empty(v) for v in value[:1000]) if u]


def nested_data_list(value: Any) -> List[Dict[str, Any]]:
    """``{data: [...]}`` list fields (items/lines)."""
    if type(value) is not dict:
        return []
    data = dict.get(value, "data")
    if type(data) is not list:
        return []
    return [dict(row) for row in data[:1000] if type(row) is dict]


def dict_list_or_empty(value: Any) -> List[Dict[str, Any]]:
    if type(value) is not list:
        return []
    return [dict(row) for row in value[:1000] if type(row) is dict]


def status_or_default(enum_cls: Any, value: Any, default: Any) -> Any:
    """Known status member, else the neutral default.

    A future Stripe status must not crash the whole
    list read; it reads as the not-yet/unknown member,
    never as a success state.
    """
    text = _canonical(value)
    if text:
        try:
            return enum_cls(text.lower())
        except ValueError:
            return default
    return default
