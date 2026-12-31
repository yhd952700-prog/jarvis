"""Preview residual shape judgement sole authority (preview-check).

``web_value`` already judges the static preview server itself; this
module judges the preview faces around it: the local preview tool
wrappers (``tools_local``), the transmission preview notice
(``e11_capabilities``) and the model discovery preview echo
(``model_hub_api``). Before this, container root/entry/idle/handle
values were ``str()``-ified and their repr (sensitive fields riding)
echoed in tool errors, an explicit empty/garbage preview handle
silently widened to stop-ALL, control characters in a transmission
host rode into the notice, a tampered payload repr-rode provider /
host, and the discovery preview echoed the caller's base_url verbatim
(userinfo password and ``?api_key=`` query included) while a tampered
body or non-dict discovery result crashed raw. Text/idle/id judgement
delegates to ``web_value``; this module only adds host, count, flag
and safe-echo shapes.
"""
from __future__ import annotations

from src.common.policy_value import JOINER_CHARS, HTTP_SCHEMES, DOT_SEGMENTS
from src.common.policy_value import LINE_PARAGRAPH_SEPARATOR_CATEGORIES

import math
import re
import unicodedata
import urllib.parse
from typing import Any, Optional

from .path_value import alias_component_or_none
from .principal_names import shadow_fold_text
from .session_value import secret_shaped_text
from .web_value import (
    idle_seconds_or_none,
    preview_id_or_none,
    web_text_or_none,
)
from src.common.policy_value import true_bool as _true_bool
flag_is_true = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)

MAX_LABEL_CHARS = 200
MAX_HOST_CHARS = 500
MAX_URL_CHARS = 2048
MAX_MESSAGE_CHARS = 10_000_000

_HOST_RE = re.compile(
    r"^(?=.{1,253}$)[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
    r"(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)*$"
)

_FILLERS = {"\u2800", "\u1160", "\uffa0", "\ufffc", "\u17b4",
            "\u17b5", "\u180b", "\u180c", "\u180d"}
_SECRET_SEP_RE = re.compile(r"[\s.|/_]+")


def _unsafe_text(text: str) -> bool:
    for ch in text:
        code = ord(ch)
        if code < 32 or code == 127 or ch in _FILLERS \
                or 0xFDD0 <= code <= 0xFDEF \
                or (code & 0xFFFE) == 0xFFFE:
            return True
        category = unicodedata.category(ch)
        if category in LINE_PARAGRAPH_SEPARATOR_CATEGORIES:
            return True
        if category == "Cf" and ch not in JOINER_CHARS:
            return True
    return False


def _secret_shaped(text: str) -> bool:
    # Exact/space-split via the session authority; separator-split
    # spellings (sk-|..., s.k.-..., sk_-...) compact to the same
    # judgement (preview-check-b). Benign paths stay benign.
    if secret_shaped_text(text):
        return True
    compact = _SECRET_SEP_RE.sub("", text)
    return compact != text and secret_shaped_text(compact)


def _has_substance(text: str) -> bool:
    return any(ch.isalnum()
               or unicodedata.category(ch).startswith("S")
               for ch in text)


def label_or_empty(value: Any, max_chars: int = MAX_LABEL_CHARS) -> str:
    """Bounded single-line label or ""; containers never repr-ride."""
    if type(max_chars) is not int:
        return ""
    text = web_text_or_none(value, max_chars)
    if text is None or _unsafe_text(text) or _secret_shaped(text):
        return ""
    # One identity (b): fullwidth/NFD spellings canonicalize, Zs
    # variants and multi-space collapse; pure punctuation is no
    # label. Secret-shaped labels never echo (provider/model/name).
    canonical = unicodedata.normalize("NFKC", text)
    canonical = " ".join(
        "".join(" " if unicodedata.category(ch) == "Zs" else ch
                for ch in canonical).split())
    if not canonical or not _has_substance(canonical):
        return ""
    return canonical


def secret_input_or_empty(value: Any,
                          max_chars: int = MAX_LABEL_CHARS) -> str:
    """Bounded secret input kept verbatim (api_key caller only).

    label_or_empty rejects secret shapes so they never echo; the
    discovery-preview key is an input, not an echo, so it keeps
    its own judgement: exact bounded text, no control/invisible
    riding, stripped.
    """
    if type(max_chars) is not int:
        return ""
    text = web_text_or_none(value, max_chars)
    if text is None or _unsafe_text(text):
        return ""
    return text.strip()


def host_or_none(value: Any) -> Optional[str]:
    """Judged hostname from a bare host or URL, else None.

    Control/space/surrogate text, containers and non-host shapes read
    None (unregistered), never a repr or a notice-riding string.
    Userinfo/query in a URL are dropped, only the hostname survives.
    """
    text = web_text_or_none(value, MAX_HOST_CHARS)
    if text is None:
        return None
    raw = text.strip().lower()
    if not raw or any(ord(ch) <= 32 or ord(ch) == 127 for ch in raw):
        return None
    if "://" in raw:
        try:
            host = urllib.parse.urlparse(raw).hostname or ""
        except ValueError:
            return None
    else:
        host = raw.split("/")[0].split(":")[0].split("@")[-1]
    host = host.strip().rstrip(".")
    if not host or not _HOST_RE.match(host):
        return None
    return host


def message_chars_or_zero(value: Any) -> int:
    """Bounded non-negative char count; garbage reads 0."""
    if type(value) is not int:
        return 0
    if value <= 0:
        return 0
    return min(value, MAX_MESSAGE_CHARS)


def idle_input_or_none(value: Any) -> Optional[float]:
    """Tool idle input: finite number or numeric text, capped.

    Bool/container/NaN/inf/huge read None (garbage); the caller
    distinguishes unset (absent/None/"") before calling.
    """
    if isinstance(value, str):
        text = web_text_or_none(value, 64)
        if text is None or not text.strip():
            return None
        try:
            value = float(text.strip())
        except ValueError:
            return None
    if type(value) is int and abs(value) > 10 ** 15:
        return None
    judged = idle_seconds_or_none(value)
    if judged is None or not math.isfinite(judged):
        return None
    return judged + 0.0 if judged else 0.0


def handle_or_none(value: Any) -> Optional[str]:
    """Judged preview handle id or None (delegates to web_value)."""
    judged = preview_id_or_none(value)
    if not judged:
        return None
    canonical = unicodedata.normalize("NFKC", judged.strip())
    if not canonical or _unsafe_text(canonical) \
            or _secret_shaped(canonical) \
            or not _has_substance(canonical):
        return None
    # Mixed homoglyph spelling is a shadow handle, never the
    # canonical one beside it (b); pure non-Latin stays itself.
    folded = shadow_fold_text(canonical)
    if folded != canonical.casefold() and any(
            "a" <= ch <= "z" for ch in folded) and any(
            ord(ch) > 127 and ch.isalpha() for ch in canonical):
        return None
    return canonical


def entry_or_none(value: Any) -> Optional[str]:
    """Judged preview entry path text or None."""
    text = web_text_or_none(value, 4096)
    if text is None or not text.strip():
        return None
    entry = text.strip()
    if _unsafe_text(entry) or _secret_shaped(entry):
        return None
    # Windows alias components (CON.html, ADS colon, trailing dot)
    # are a second spelling of another file (b); a drive prefix
    # on a workspace root stays legitimate.
    parts = re.split(r"[/\\\\]", entry)
    for index, part in enumerate(parts):
        if not part or part in DOT_SEGMENTS:
            continue
        if index == 0 and re.fullmatch(r"[A-Za-z]:", part):
            continue
        if alias_component_or_none(part) is None:
            return None
    return entry


def safe_base_url_echo(value: Any) -> Optional[str]:
    """Credential-free base_url echo or None.

    Only http/https URLs with a judged host survive; userinfo, query
    and fragment (where passwords and api keys ride) are stripped,
    the clean path is kept so a normal base_url echoes verbatim.
    """
    text = web_text_or_none(value, MAX_URL_CHARS)
    if text is None:
        return None
    raw = text.strip()
    if not raw or any(ord(ch) <= 32 or ord(ch) == 127 for ch in raw):
        return None
    try:
        parts = urllib.parse.urlparse(raw)
        port = parts.port
    except ValueError:
        return None
    if parts.scheme not in HTTP_SCHEMES:
        return None
    host = host_or_none(raw)
    if host is None:
        return None
    netloc = host
    if port is not None:
        if not 1 <= port <= 65535:
            return None
        netloc = f"{host}:{port}"
    path = parts.path or ""
    if _unsafe_text(path):
        return None
    # Secret riding the path segment echoes just like userinfo
    # did (b): exact, separator-split and percent-encoded forms
    # all refuse the echo.
    decoded = urllib.parse.unquote(path)
    if _secret_shaped(path) or _secret_shaped(decoded):
        return None
    return urllib.parse.urlunparse((parts.scheme, netloc, path, "", "", ""))
