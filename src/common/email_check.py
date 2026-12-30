"""Email syntax check single exit, backed by email-validator.

email-validator (Unlicense) is the sole authority for email syntax
validation in Jarvis; callers must not hand-roll email regexes or
import email_validator elsewhere. Syntax only:
``check_deliverability=False`` -- no DNS lookup, no mail is sent.
Fail-closed: non-str/blank/oversized/malformed input returns None,
never raises. Daily entry: text-tools ``email-check``.
"""
from __future__ import annotations

from email_validator import EmailNotValidError, validate_email

__all__ = ["check_email", "is_valid_email"]

_MAX_CHARS = 254


def check_email(value: object) -> dict | None:
    if not isinstance(value, str):
        return None
    text = value
    if not text.strip() or len(text) > _MAX_CHARS:
        return None
    try:
        result = validate_email(text, check_deliverability=False)
    except EmailNotValidError:
        return None
    return {
        "valid": True,
        "normalized": result.normalized,
        "local_part": result.local_part,
        "domain": result.domain,
        "ascii_email": result.ascii_email,
    }


def is_valid_email(value: object) -> bool:
    return check_email(value) is not None
