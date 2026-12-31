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

from src.common.policy_value import HTTP_SCHEMES
from src.common.policy_value import FORMAT_SEPARATOR_CATEGORIES

import ipaddress
import re
import unicodedata
from typing import Any
from urllib.parse import urlsplit, urlunsplit

MAX_RECEIPT_EMAIL_CHARS = 254
MAX_RECEIPT_NUMBER_CHARS = 64
MAX_RECEIPT_URL_CHARS = 2048

_EMAIL_RE = re.compile(
    r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@"
    r"[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?"
    r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)+$")
_NUMBER_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")
_HOST_LABEL_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]*[a-z0-9])?$")
# Reserved spellings are absent-value markers, never a real
# receipt number (receipt-check-b).
_RESERVED_NUMBERS = frozenset(
    {"null", "none", "undefined", "nil", "na", "n/a", "n-a"})
# Invisible filler with a visible category (principal-check-h set).
_INVISIBLE_FILLERS = frozenset(
    "\u2800\u3164\uffa0\u115f\u1160\ufffc\u17b4\u17b5")
# Raw text past this is garbage padding, not a receipt field;
# bound the scan before any strip/normalize work.
_MAX_RAW_CHARS = 8192


def _canonical(value: Any) -> str:
    """Exact-str, bounded, NFKC spelling or "" (receipt-check-b).

    A str subclass strip/lower hook must never run inside
    judgement, a fullwidth spelling is the same receipt field
    (never a second identity beside it), Zs padding reads as
    plain spaces, and invisible/bidi/filler/noncharacter
    characters anywhere reject the field outright.
    """
    if type(value) is not str or len(value) > _MAX_RAW_CHARS:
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
    return "".join(out).strip()


def receipt_email_or_empty(value: Any) -> str:
    """Normalized receipt email, or "" when absent/invalid."""
    email = _canonical(value).lower()
    if not email:
        return ""
    if len(email) > MAX_RECEIPT_EMAIL_CHARS:
        return ""
    local = email.partition("@")[0]
    if local.startswith(".") or local.endswith(".") or ".." in local:
        return ""
    return email if _EMAIL_RE.match(email) else ""


def receipt_number_or_empty(value: Any) -> str:
    """Trimmed receipt number, or "" when absent/invalid."""
    number = _canonical(value)
    from src.common.catalog_value import _leet_reserved_refused
    if not number or number.casefold() in _RESERVED_NUMBERS \
            or _leet_reserved_refused(number):
        return ""
    if len(number) > MAX_RECEIPT_NUMBER_CHARS:
        return ""
    return number if _NUMBER_RE.match(number) else ""


def receipt_url_or_empty(value: Any) -> str:
    """http(s) receipt URL, or "" when absent/invalid."""
    url = _canonical(value)
    if not url:
        return ""
    if len(url) > MAX_RECEIPT_URL_CHARS:
        return ""
    if any(ord(ch) <= 0x20 or ord(ch) == 0x7F for ch in url):
        return ""
    try:
        parts = urlsplit(url)
    except ValueError:
        return ""
    if parts.scheme.lower() not in HTTP_SCHEMES \
            or not parts.netloc or parts.username or parts.password:
        return ""
    host = (parts.hostname or "").lower()
    if not host or host == "localhost" or host.endswith(".localhost"):
        return ""
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        if any(not _HOST_LABEL_RE.match(label)
               for label in host.split(".")):
            return ""
    else:
        if not address.is_global:
            return ""
    netloc = host if ":" not in host else "[%s]" % host
    try:
        port = parts.port
    except ValueError:
        return ""
    if port:
        netloc = "%s:%d" % (netloc, port)
    return urlunsplit((parts.scheme.lower(), netloc, parts.path,
                       parts.query, parts.fragment))
