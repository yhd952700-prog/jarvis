"""Receipt-field judgement (receipt check 2026-12-26).

Single authority for receipt email/number/url read from
external payment payloads (Stripe charge/invoice/payment
intent/refund).  Stripe sends these fields as null when
absent; the parse sites used ``data.get(k, "")`` so null,
numbers, lists and junk strings landed in str-typed DTO
fields verbatim -- a javascript: receipt_url or a list
receipt_number was presented as a real receipt.  Invalid
reads "" (unknown), like the currency judgement: one bad
receipt field must not crash the whole list read, and a
junk value is never guessed into a plausible receipt.
"""
from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlsplit

MAX_RECEIPT_EMAIL_CHARS = 254
MAX_RECEIPT_NUMBER_CHARS = 64
MAX_RECEIPT_URL_CHARS = 2048

_EMAIL_RE = re.compile(
    r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@"
    r"[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?"
    r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)+$")
_NUMBER_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")


def receipt_email_or_empty(value: Any) -> str:
    """Normalized receipt email, or "" when absent/invalid."""
    if not isinstance(value, str):
        return ""
    email = value.strip().lower()
    if len(email) > MAX_RECEIPT_EMAIL_CHARS:
        return ""
    return email if _EMAIL_RE.match(email) else ""


def receipt_number_or_empty(value: Any) -> str:
    """Trimmed receipt number, or "" when absent/invalid."""
    if not isinstance(value, str):
        return ""
    number = value.strip()
    if len(number) > MAX_RECEIPT_NUMBER_CHARS:
        return ""
    return number if _NUMBER_RE.match(number) else ""


def receipt_url_or_empty(value: Any) -> str:
    """http(s) receipt URL, or "" when absent/invalid."""
    if not isinstance(value, str):
        return ""
    url = value.strip()
    if len(url) > MAX_RECEIPT_URL_CHARS:
        return ""
    if any(ord(ch) <= 0x20 or ord(ch) == 0x7F for ch in url):
        return ""
    try:
        parts = urlsplit(url)
    except ValueError:
        return ""
    if parts.scheme not in ("http", "https") or not parts.netloc:
        return ""
    return url
