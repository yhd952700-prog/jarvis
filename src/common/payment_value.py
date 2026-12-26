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
from typing import Any, Dict, List, Optional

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
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float) and math.isfinite(value) \
            and value.is_integer():
        return int(value)
    return None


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
    floor = 0 if allow_zero else 1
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
    if not isinstance(value, str):
        return ""
    text = value.strip()
    if len(text) > max_chars:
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
    return value if isinstance(value, bool) else default


def optional_bool(value: Any) -> Optional[bool]:
    return value if isinstance(value, bool) else None


def dict_or_empty(value: Any) -> Dict[str, Any]:
    return value if isinstance(value, dict) else {}


def optional_dict(value: Any) -> Optional[Dict[str, Any]]:
    return value if isinstance(value, dict) else None


def metadata_or_empty(value: Any) -> Dict[str, str]:
    """Stripe metadata is str->str, at most 50 keys."""
    if not isinstance(value, dict):
        return {}
    out: Dict[str, str] = {}
    for key, val in value.items():
        if len(out) >= MAX_METADATA_KEYS:
            break
        if isinstance(key, str) and isinstance(val, str) \
                and len(val) <= MAX_METADATA_VALUE_CHARS:
            out[key] = val
    return out


def str_list_or_empty(value: Any) -> List[str]:
    if not isinstance(value, list):
        return []
    return [v for v in value if isinstance(v, str) and v.strip()]


def url_list_or_empty(value: Any) -> List[str]:
    from src.common.receipt_value import receipt_url_or_empty

    if not isinstance(value, list):
        return []
    return [u for u in (receipt_url_or_empty(v) for v in value) if u]


def nested_data_list(value: Any) -> List[Dict[str, Any]]:
    """``{data: [...]}`` list fields (items/lines)."""
    if not isinstance(value, dict):
        return []
    data = value.get("data")
    if not isinstance(data, list):
        return []
    return [row for row in data if isinstance(row, dict)]


def dict_list_or_empty(value: Any) -> List[Dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [row for row in value if isinstance(row, dict)]


def status_or_default(enum_cls: Any, value: Any, default: Any) -> Any:
    """Known status member, else the neutral default.

    A future Stripe status must not crash the whole
    list read; it reads as the not-yet/unknown member,
    never as a success state.
    """
    if isinstance(value, str):
        try:
            return enum_cls(value.strip().lower())
        except ValueError:
            return default
    return default
