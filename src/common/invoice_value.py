"""Invoice extraction judgement (invoice check B 2026-12-28).

Single authority for the Python data-plane shapes of
labelled invoice fields: OCR text normalization
(fullwidth digits/punctuation read as one spelling,
bidi/zero-width filler never rides into buyer/seller
names), money cents (garbage comma grouping and
over-cap amounts rejected, never guessed), and tax
rate range.  Field acceptance/warnings stay with the
TS judgement core; this module only judges extracted
values so a truncated or shadow spelling cannot be
presented as a real invoice field.
"""
from __future__ import annotations

import math
import re
import unicodedata
from decimal import Decimal, InvalidOperation
from typing import Any, Optional

MAX_INVOICE_TEXT_CHARS = 20000
MAX_INVOICE_CENTS = 10 ** 15
_MONEY_RE = re.compile(r"^(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,2})?$")


def normalize_invoice_text(raw: Any) -> str:
    """NFKC one-spelling OCR text, filler stripped, bounded."""
    if type(raw) is not str:
        return ""
    text = unicodedata.normalize("NFKC", raw[:MAX_INVOICE_TEXT_CHARS])
    return "".join(
        ch for ch in text
        if ch in "\n\t" or unicodedata.category(ch) != "Cf")


def invoice_money_cents_or_none(raw: Any) -> Optional[int]:
    """Exact cents for a labelled money string, else None."""
    if type(raw) is not str or not _MONEY_RE.fullmatch(raw):
        return None
    try:
        cents = int((Decimal(raw.replace(",", "")) * 100)
                    .to_integral_value())
    except InvalidOperation:
        return None
    return cents if 0 <= cents <= MAX_INVOICE_CENTS else None


def invoice_rate_or_none(value: Any) -> Optional[float]:
    """Tax-rate percent in [0, 100], else None."""
    if type(value) not in (int, float):
        return None
    rate = float(value)
    if not math.isfinite(rate) or not 0 <= rate <= 100:
        return None
    return rate + 0.0  # normalize -0.0
