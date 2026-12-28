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
SEVERITIES = ("critical", "high", "medium", "low")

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
    if type(value) is not str:
        return None
    scope = value.strip().lower()
    return scope if scope in THREAT_SCOPES else None


def threat_content_text(value: Any) -> Optional[str]:
    """Scannable text or None. Bytes decode (a bytes payload is
    still a payload); containers/None/numbers are unscannable and
    must surface as a finding, never as a clean scan or a crash."""
    if type(value) is str:
        return value
    if type(value) in (bytes, bytearray):
        return bytes(value).decode("utf-8", errors="replace")
    return None


def normalize_threat_blob(text: str) -> str:
    if type(text) is not str:
        return ""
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
    needs explicit authorization. Exact shapes only
    (threat-check-b): an evil dict/str subclass hook must not
    supply the judged target or flag, and an unjudgeable request
    reads as a delegation request, never as none."""
    if type(request) is not dict:
        return True, ""
    get = dict.get
    target = ""
    raw_target = get(request, "delegate_target")
    delegation = get(request, "delegation")
    if type(delegation) is dict:
        raw_target = raw_target or get(delegation, "target")
    elif delegation not in (None, False, ""):
        raw_target = raw_target or delegation
    if type(raw_target) is str:
        target = raw_target.strip()
    elif raw_target not in (None, False, ""):
        # A named-but-unjudgeable target is still a request.
        return True, ""
    flag = get(request, "delegate")
    requested = bool(target) or flag is True or (
        type(flag) is str and flag.strip().lower() not in
        ("", "false", "no", "0")) or (
        flag not in (None, False, "") and type(flag) is not str)
    return requested, target[:256]


def trust_level_or_community(value: Any) -> str:
    """Known skill trust level; anything else reads community.

    An unknown/garbage trust level previously rode through verbatim
    (``"super"``, a list crashing the install policy lookup); it
    must never widen into a more trusted policy row."""
    if type(value) is str and value.strip() in TRUST_LEVELS:
        return value.strip()
    return "community"


def effective_verdict(declared: Any, severities: Iterable[Any]) -> str:
    """Install verdict reconciled with the findings themselves.

    A result declaring ``safe`` while carrying a critical finding
    previously installed as allowed; the findings win. A declared
    dangerous/caution is never downgraded by an empty finding list,
    and an unknown declared verdict reads dangerous."""
    if type(severities) not in (list, tuple) or len(severities) > 10000:
        return "dangerous"
    derived = "safe"
    for severity in severities:
        # A garbage severity (``"banana"``, None, an evil-eq subclass)
        # is not a low finding: it is an unjudged finding, and an
        # unjudged finding never reads safe.
        if type(severity) is not str or severity not in SEVERITIES:
            derived = "dangerous"
            break
        if severity == "critical":
            derived = "dangerous"
            break
        if severity == "high":
            derived = "caution"
    if type(declared) is not str or declared.strip() not in VERDICTS:
        return "dangerous"
    declared = declared.strip()
    return max((declared, derived), key=VERDICTS.index)


def threat_label_or_default(value: Any, default: str) -> str:
    """Bounded single-line skill name/source label; garbage reads
    the default instead of riding into results as a repr."""
    if type(value) is not str or any(
            0xD800 <= ord(ch) <= 0xDFFF for ch in value):
        return default
    return owner_actor_or_empty(value, max_len=256) or default


def finding_severities(value: Any) -> list:
    """Severities of a findings collection, fail-closed.

    A non-list findings value or a row without an exact known
    severity (dict rows, bare strings) reads as one critical
    finding instead of being silently skipped into an allow."""
    if type(value) not in (list, tuple) or len(value) > 10000:
        return ["critical"]
    severities = []
    for item in value:
        severity = _safe_attr(item, "severity")
        severities.append(
            severity if type(severity) is str
            and severity in SEVERITIES else "critical")
    return severities


def _safe_attr(item: Any, name: str) -> Any:
    """Attribute read that never lets a property hook crash the
    judgement or ride its exception text out (threat-check-b)."""
    try:
        return object.__getattribute__(item, name)
    except Exception:
        return None


def _bounded_exact_text(value: Any, limit: int) -> str:
    if type(value) is not str or len(value) > limit or any(
            0xD800 <= ord(ch) <= 0xDFFF for ch in value):
        return ""
    return " ".join(value.split())[:limit]


def judged_scan_findings(value: Any) -> list:
    """Presentation rows for scan findings, judged field by field.

    Garbage rows/fields (container secret reprs, None severity,
    string line) never ride into a report/payload or crash it;
    each garbage row reads as one critical invalid finding."""
    if type(value) not in (list, tuple):
        value = [None]
    rows = []
    for item in list(value)[:10000]:
        severity = _safe_attr(item, "severity")
        line = _safe_attr(item, "line")
        row = {
            "pattern_id": _bounded_exact_text(
                _safe_attr(item, "pattern_id"), 128),
            "severity": severity if type(severity) is str
            and severity in SEVERITIES else "critical",
            "category": _bounded_exact_text(
                _safe_attr(item, "category"), 128),
            "file": _bounded_exact_text(
                _safe_attr(item, "file"), 512),
            "line": line if type(line) is int
            and 0 <= line <= 10_000_000 else 0,
            "match": _bounded_exact_text(
                _safe_attr(item, "match"), 512),
            "description": _bounded_exact_text(
                _safe_attr(item, "description"), 1024),
        }
        if not row["pattern_id"]:
            row["pattern_id"] = "invalid_finding"
            row["severity"] = "critical"
        rows.append(row)
    return rows
