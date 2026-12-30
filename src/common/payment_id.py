"""Payment identifier validation single exit, backed by validators.

validators (MIT, Copyright (c) 2013-2026 Konsta Vesterinen) is the
sole authority for IBAN (ISO 13616 mod-97 + country format) and
payment card number (Luhn) checks in Jarvis; callers must not
hand-roll mod-97/Luhn or import validators elsewhere. Email stays
with email-validator, phone with phonenumbers, China ID with
china_id -- different jobs, no dual authority. schwifty was rejected
for its LGPL pycountry transitive; validators has zero runtime
dependencies.

Fail-closed shell around upstream pitfalls (probed 2026-12-30,
validators 0.36.0): human-spaced IBAN/card formats are rejected
upstream, and failures return a ValidationError object rather than
False. So: spaces/hyphens are stripped, IBAN is upper-cased, only a
strict True passes, and values are never echoed back. Validation
only -- this exit never stores or transmits payment identifiers.
Daily entry (workbench) is still owed.
"""
from __future__ import annotations

import re

__all__ = ["is_valid_iban", "is_valid_card_number"]

_IBAN_RE = re.compile(r"^[A-Z]{2}[0-9]{2}[A-Z0-9]{11,30}$")
_CARD_RE = re.compile(r"^[0-9]{13,19}$")


def _normalize(text: object) -> str:
    if not isinstance(text, str):
        return ""
    return text.replace(" ", "").replace("-", "").strip().upper()


def is_valid_iban(text: object) -> bool:
    """True only for a structurally valid IBAN; garbage -> False."""
    value = _normalize(text)
    if not _IBAN_RE.match(value):
        return False
    try:
        import validators
    except Exception:
        return False
    try:
        return validators.iban(value) is True
    except Exception:
        return False


def is_valid_card_number(text: object) -> bool:
    """True only for a Luhn-valid card number; garbage -> False."""
    value = _normalize(text)
    if not _CARD_RE.match(value):
        return False
    try:
        import validators
    except Exception:
        return False
    try:
        return validators.card_number(value) is True
    except Exception:
        return False
