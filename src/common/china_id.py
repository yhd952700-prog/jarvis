"""China resident ID validation via id-validator.

Single exit point: validating a Chinese resident identity card number
(15/18 digit, address code + birthday + check bit) delegates to
``id-validator`` 1.0.20 (MIT License, Copyright (c) 金小龙(jxlwqq),
LICENSE original read; zero runtime dependencies), instead of
hand-written checksum/address tables at call sites. Added 2026-12-30
patrol takeover99; verified by real install/run (isolated target).
Email stays with email-validator, phone with phonenumberslite,
domain suffix with tldextract; this exit is China ID only, no dual
authority.

Fail-closed pitfalls measured upstream and blocked here: non-str
input raises TypeError leaking internals (``object of type 'int'
has no len()``), so inputs are type-checked (bool is not str) and
every upstream exception returns None, never a guess. The full ID
number is never returned or logged by this exit; info carries only
derived fields (address/birthday/sex/length).
"""
from __future__ import annotations

from typing import Optional


def _checked(value: object) -> Optional[str]:
    if type(value) is not str:
        return None
    text = value.strip().upper()
    if len(text) not in (15, 18):
        return ""
    return text


def is_valid_china_id(value: object) -> Optional[bool]:
    """True/False for a well-formed candidate; garbage type -> None."""
    checked = _checked(value)
    if checked is None:
        return None
    if not checked:
        return False
    try:
        from id_validator import validator

        return bool(validator.is_valid(checked))
    except Exception:
        return None


def china_id_info(value: object) -> Optional[dict]:
    """Derived fields for a valid ID; invalid/garbage -> None.

    Never echoes the ID number itself.
    """
    checked = _checked(value)
    if not checked:
        return None
    try:
        from id_validator import validator

        info = validator.get_info(checked)
    except Exception:
        return None
    if not info:
        return None
    return {
        "address_code": info["address_code"],
        "address": info["address"],
        "address_tree": list(info["address_tree"]),
        "birthday_code": info["birthday_code"],
        "sex": "male" if info["sex"] == 1 else "female",
        "length": info["length"],
        "abandoned": bool(info["abandoned"]),
    }
