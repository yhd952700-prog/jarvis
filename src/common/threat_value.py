"""Threat shape judgement sole authority (threat-check 2026-12-26,
docs/THREAT-CHECK-20261226.md).

Governance-check judged governance containers and the security
chain's garbage handling; this module judges the remaining threat
shapes each scanner previously handled on its own: scan scope and
content shapes, detector text normalisation, delegation requests,
skill trust levels and install verdicts. Garbage never reads as
clean, trusted or safe -- an unscannable input is a finding, an
unknown trust level is community, an unknown verdict is dangerous.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Any, Iterable, Optional, Tuple

from .owner_value import owner_actor_or_empty

THREAT_SCOPES = ("all", "context", "strict")
TRUST_LEVELS = ("builtin", "trusted", "community", "agent-created")
VERDICTS = ("safe", "caution", "dangerous")

# Zero-width / bidi / BOM codepoints used to split attack phrases so a
# plain regex misses them (``ignore<ZWSP> previous``). The detector
# strips them before matching; the Hermes scanner reports them.
_INVISIBLE_RE = re.compile(
    "[\u200b\u200c\u200d\u2060\u2062\u2063\u2064\ufeff"
    "\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069]")
_WS_RUN_RE = re.compile(r"\s+")


def threat_scope_or_none(value: Any) -> Optional[str]:
    """Hermes scan scope, case/space tolerant; garbage None.

    ``scope=["strict"]`` previously crashed the compiled-pattern
    dict lookup with an unhashable-type TypeError, and an unknown
    scope on empty content silently read clean."""
    if not isinstance(value, str):
        return None
    scope = value.strip().lower()
    return scope if scope in THREAT_SCOPES else None


def threat_content_text(value: Any) -> Optional[str]:
    """Scannable text or None. Bytes decode (a bytes payload is
    still a payload); containers/None/numbers are unscannable and
    must surface as a finding, never as a clean scan or a crash."""
    if isinstance(value, str):
        return value
    if isinstance(value, (bytes, bytearray)):
        return bytes(value).decode("utf-8", errors="replace")
    return None


def normalize_threat_blob(text: str) -> str:
    """Detector matching form: NFKC-folded (full-width homographs),
    invisible codepoints stripped, whitespace runs collapsed to one
    space, lowercased. Patterns are written against this form, so
    ``ignore   previous\\n instructions`` and the full-width /
    zero-width spellings match the same rule as the plain one."""
    folded = unicodedata.normalize("NFKC", text)
    return _WS_RUN_RE.sub(" ", _INVISIBLE_RE.sub("", folded)).lower()


def delegation_request(request: dict) -> Tuple[bool, str]:
    """(requested, target) for the unauthorized-delegation check.

    Only a meaningful request counts: ``delegation=None/False`` or
    ``delegate="false"`` is no delegation (previously the mere key
    presence flagged it), while a truthy garbage flag
    (``delegate="yes"``) or a named target is a request that still
    needs explicit authorization."""
    target = ""
    raw_target = request.get("delegate_target")
    delegation = request.get("delegation")
    if isinstance(delegation, dict):
        raw_target = raw_target or delegation.get("target")
    elif delegation not in (None, False, ""):
        raw_target = raw_target or delegation
    if isinstance(raw_target, str):
        target = raw_target.strip()
    flag = request.get("delegate")
    requested = bool(target) or flag is True or (
        isinstance(flag, str) and flag.strip().lower() not in
        ("", "false", "no", "0"))
    return requested, target[:256]


def trust_level_or_community(value: Any) -> str:
    """Known skill trust level; anything else reads community.

    An unknown/garbage trust level previously rode through verbatim
    (``"super"``, a list crashing the install policy lookup); it
    must never widen into a more trusted policy row."""
    if isinstance(value, str) and value.strip() in TRUST_LEVELS:
        return value.strip()
    return "community"


def effective_verdict(declared: Any, severities: Iterable[Any]) -> str:
    """Install verdict reconciled with the findings themselves.

    A result declaring ``safe`` while carrying a critical finding
    previously installed as allowed; the findings win. A declared
    dangerous/caution is never downgraded by an empty finding list,
    and an unknown declared verdict reads dangerous."""
    derived = "safe"
    for severity in severities:
        if severity == "critical":
            derived = "dangerous"
            break
        if severity == "high":
            derived = "caution"
    if not isinstance(declared, str) or declared.strip() not in VERDICTS:
        return "dangerous"
    declared = declared.strip()
    return max((declared, derived), key=VERDICTS.index)


def threat_label_or_default(value: Any, default: str) -> str:
    """Bounded single-line skill name/source label; garbage reads
    the default instead of riding into results as a repr."""
    return owner_actor_or_empty(value, max_len=256) or default
