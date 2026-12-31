"""Price extraction from raw text via price-parser.

Single exit point: extracting an amount+currency pair from messy
supplier/quote text delegates to ``price-parser`` 0.5.1
(BSD-3-Clause, LICENSE original read; transitive attrs already
locked/registered), instead of hand-written price regex at call
sites. Added 2026-12-30 patrol takeover103; verified by real
install/run (isolated target). Currency formatting stays with
babel, unit conversion with pint -- no dual authority.

Fail-closed pitfalls measured upstream and blocked here: non-str
input raises TypeError leaking internals; the word "free" parses
to a fabricated amount 0 with no currency; a leading minus sign
is silently dropped ("-5 USD" -> 5 USD); a bare number parses
with currency None. So inputs are type-checked, a currency must
be present, negative-marked text is refused, absurd magnitudes
are refused, and every upstream exception returns None.
"""
from __future__ import annotations

import re
from typing import Dict, Optional

_MAX_CHARS = 1_000
_MAX_INTEGER_DIGITS = 15
_NEGATIVE = re.compile(r"-\s*(?:[$€£¥₹]|USD|EUR|GBP|CNY|HKD|JPY|\d)")


def extract_price(value: object) -> Optional[Dict[str, str]]:
    """{'amount', 'currency', 'amount_text'}; garbage -> None."""
    if type(value) is not str or not value.strip():
        return None
    if len(value) > _MAX_CHARS or _NEGATIVE.search(value):
        return None
    try:
        from price_parser import Price

        price = Price.fromstring(value)
    except Exception:
        return None
    if price.amount is None or not price.currency:
        return None
    if len(str(abs(int(price.amount)))) > _MAX_INTEGER_DIGITS:
        return None
    return {
        "amount": str(price.amount),
        "currency": price.currency,
        "amount_text": price.amount_text or str(price.amount),
    }
