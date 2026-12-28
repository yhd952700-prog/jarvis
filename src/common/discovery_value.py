"""Discovery shape judgement sole authority (discovery-check b).

Discovery-check c: exact types only -- an evil str/list subclass
strip()/lower()/__contains__ hook must never impersonate a
protocol/local provider or ride a secret into an error echo.
Discovery-check d: raw length judged before any strip/NFC scan,
secret-shaped protocol/display/method/model text never rides the
catalog, and host classification understands alternate IP literal
spellings (decimal/octal/hex inet_aton forms, trailing-dot and
*.localhost names) so a private/metadata address cannot slip the
deterministic SSRF gate by respelling itself.
Model discovery reads caller config and upstream payloads at the
exact point where a wrong reading sends a credential to a
userinfo/query base URL, smuggles CRLF into an Authorization
header, rides a container ``id`` into the model catalog as a repr,
or lets a bare ``families`` string substring-match vision on.
This module only judges shapes, fail-closed; base URL / API key /
model id / timeout judgement delegates to ``provider_value``,
context length to ``catalog_value``, provider-id canonicalization
stays in ``provider_normalization``, secret shape to
``session_value``, and SSRF judgement stays in ``net_guard`` --
none redone here.
"""
from __future__ import annotations

import ipaddress
import unicodedata
from typing import Any, Optional
from urllib.parse import unquote, urlparse

from src.common.provider_value import model_or_none
from src.common.session_value import secret_shaped_text

MAX_MODELS = 1000
MAX_DISPLAY_NAME = 256
MAX_METHODS = 64
MAX_METHOD_LEN = 128
MAX_UPSTREAM_TEXT = 4096


def _unsafe(text: str) -> bool:
    return any(unicodedata.category(ch).startswith("C") for ch in text)


def protocol_or_empty(value: Any) -> str:
    """Real single-line protocol label, lowercased; garbage reads
    empty (unsupported), never a repr in the error message."""
    if type(value) is not str or len(value) > 256:
        return ""
    text = value.strip().lower()
    if not text or len(text) > 64 or _unsafe(text) \
            or secret_shaped_text(text):
        return ""
    return text


def display_name_or_none(value: Any) -> Optional[str]:
    """Upstream display name: real bounded single-line text only;
    containers/control/secret-shaped read None (caller falls back
    to model id). Raw length first: a megabyte of padding was
    NFC-normalized and strip-scanned before the cap applied (d)."""
    if type(value) is not str or len(value) > MAX_DISPLAY_NAME + 1024:
        return None
    text = unicodedata.normalize("NFC", value).strip()
    if not text or len(text) > MAX_DISPLAY_NAME or _unsafe(text) \
            or secret_shaped_text(text):
        return None
    return text


def model_id_or_none(value: Any) -> Optional[str]:
    """Upstream model id: provider_value shape plus secret shape;
    an upstream echoing the credential as a model id must not ride
    the catalog/UI as a selectable model (d)."""
    text = model_or_none(value)
    if text is None or secret_shaped_text(text):
        return None
    return text


def string_set_or_empty(value: Any) -> set:
    """Method/family set: only a real list/tuple of strings counts.
    A bare string is NOT a set (``"clip" in "eclipse"`` must never
    turn vision on); entries are stripped, bounded, and
    secret/unsafe entries dropped, capped."""
    if type(value) not in (list, tuple):
        return set()
    out = set()
    for item in value[:MAX_METHODS]:
        if type(item) is not str or len(item) > MAX_METHOD_LEN + 64:
            continue
        text = item.strip()
        if text and len(text) <= MAX_METHOD_LEN and not _unsafe(text) \
                and not secret_shaped_text(text):
            out.add(text)
    return out


def status_or_none(value: Any) -> Optional[int]:
    """HTTP status: real int in range only (True/"200" are not)."""
    if type(value) is not int or not 100 <= value <= 599:
        return None
    return value


def upstream_text_or_empty(value: Any) -> str:
    """Upstream error text: real string only, never container repr
    (which can carry a token field back into the UI)."""
    return value[:MAX_UPSTREAM_TEXT] if type(value) is str else ""


def _aton_part(text: str) -> Optional[int]:
    """One inet_aton numeric part: hex 0x, octal leading 0, decimal."""
    if not text or len(text) > 32:
        return None
    try:
        if text[:2].lower() == "0x":
            if len(text) == 2 or any(
                    ch not in "0123456789abcdefABCDEF" for ch in text[2:]):
                return None
            return int(text, 16)
        if any(ch not in "0123456789" for ch in text):
            return None
        if len(text) > 1 and text[0] == "0":
            if any(ch not in "01234567" for ch in text):
                return None
            return int(text, 8)
        return int(text, 10)
    except ValueError:
        return None


def _aton_address(host: str) -> Optional[ipaddress.IPv4Address]:
    """inet_aton spelling (1-4 numeric parts) as an IPv4 address.

    Resolvers accept 2130706433 / 0x7f000001 / 0177.0.0.1 / 127.1 /
    192.168.1 for loopback/private targets; classifying only the
    canonical dotted quad let those spellings carry a credential
    past the private-literal gate (d). Numeric-looking garbage
    (999.1.1.1) returns the unspecified address so callers fail
    closed instead of treating it as a public name.
    """
    parts = host.split(".")
    if not 1 <= len(parts) <= 4:
        return None
    values = [_aton_part(part) for part in parts]
    if any(value is None for value in values):
        # All-numeric/hex-looking but unparseable: fail closed.
        if all(part and all(ch in "0123456789abcdefABCDEFxX"
                            for ch in part) for part in parts):
            return ipaddress.IPv4Address(0)
        return None
    if any(value > 255 for value in values[:-1]):
        return ipaddress.IPv4Address(0)
    last_cap = 256 ** (5 - len(values))
    if values[-1] >= last_cap:
        return ipaddress.IPv4Address(0)
    number = values[-1]
    for index, value in enumerate(values[:-1]):
        number += value << (8 * (3 - index))
    return ipaddress.IPv4Address(number)


def numeric_host_ok(host: Any) -> bool:
    """Numeric-looking host spellings must be a real inet_aton
    address (caldav-check-b): 999.999.999.999 / 1.2.3.4.5 /
    4294967296 passed other callers as DNS names. Non-numeric
    names read True here (name judgement stays with the caller);
    the unspecified address is legitimate only spelled as zero.
    """
    if type(host) is not str or not host or len(host) > 253:
        return False
    parts = host.rstrip(".").split(".")
    if not all(part and all(ch in "0123456789abcdefABCDEFxX"
                            for ch in part) for part in parts):
        return True
    addr = _aton_address(host.rstrip("."))
    if addr is None:
        return False
    if int(addr) == 0:
        values = [_aton_part(part) for part in parts]
        return all(value == 0 for value in values)
    return True


def host_class_or_none(base_url: Any) -> Optional[str]:
    """Classify a base URL host: "loopback" | "private" | "public".

    Loopback is the owner's explicit local endpoint (any spelling:
    127.1, 2130706433, localhost., sub.localhost); private covers
    RFC1918/link-local/metadata/reserved/multicast/unspecified and
    every non-global literal. Names that are not literals read
    "public" here -- DNS resolution stays net_guard's judgement.
    Garbage reads None (fail closed at the caller).
    """
    if type(base_url) is not str or len(base_url) > 2048:
        return None
    try:
        host = urlparse(base_url).hostname or ""
    except ValueError:
        return None
    host = unicodedata.normalize("NFKC", unquote(host)).lower()
    host = host.replace("\u3002", ".").replace("\uff61", ".")
    host = host.rstrip(".")
    if not host:
        return None
    if host == "localhost" or host.endswith(".localhost"):
        return "loopback"
    addr = None
    try:
        addr = ipaddress.ip_address(host)
    except ValueError:
        addr = _aton_address(host)
    if addr is None:
        return "public"
    if addr.is_loopback:
        return "loopback"
    if not addr.is_global:
        return "private"
    return "public"
