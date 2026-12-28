"""Intel client/budget shape judgement sole authority (intel-check).

Exact types only (evil subclass hooks never run), bounded single-line
text, no secret echo. TS budget core stays judgement authority; this
module only judges the verdict shape backfilled into Python state.
"""
from __future__ import annotations

import math
import re
from urllib.parse import urlsplit

_PART = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,99}$")
_PKG = re.compile(r"^@?[A-Za-z0-9][A-Za-z0-9._/@-]{0,212}$")
_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")


def exact_text(value, maximum, *, allow_newline=False):
    if type(value) is not str or len(value) > maximum:
        return None
    if any(ord(c) < 32 and not (allow_newline and c in "\n\t") for c in value):
        return None
    return value


def repo_part(value):
    text = exact_text(value, 100)
    if text is None or text in (".", "..") or not _PART.match(text):
        return None
    if text.endswith(".git"):
        text = text[:-4]
    return text if text and text not in (".", "..") else None


def parse_repo(value):
    text = exact_text(value, 500)
    if text is None:
        return None
    text = text.strip()
    for prefix in ("https://github.com/", "http://github.com/",
                   "git@github.com:", "ssh://git@github.com/"):
        if text.startswith(prefix):
            text = text[len(prefix):]
            break
    else:
        if "://" in text or "@" in text or "?" in text or "#" in text:
            return None
    parts = text.strip("/").split("/")
    if len(parts) != 2:
        return None
    owner, name = repo_part(parts[0]), repo_part(parts[1])
    return (owner, name) if owner and name else None


def base_url(value, allowed_hosts):
    text = exact_text(value, 500)
    if text is None:
        return None
    text = text.rstrip("/")
    try:
        parsed = urlsplit(text)
        port = parsed.port
    except ValueError:
        return None
    if (parsed.scheme != "https" or parsed.hostname not in allowed_hosts
            or parsed.username or parsed.password or parsed.query
            or parsed.fragment or port not in (None, 443)):
        return None
    return text


def https_url(value):
    text = exact_text(value, 2000)
    if text is None:
        return None
    try:
        parsed = urlsplit(text)
    except ValueError:
        return None
    if parsed.scheme != "https" or not parsed.hostname or parsed.username:
        return None
    return text


def timeout_or_none(value):
    if type(value) not in (int, float) or not math.isfinite(value):
        return None
    return float(value) if 0 < value <= 120 else None


def package_name(value):
    text = exact_text(value, 214)
    if text is None:
        return None
    text = text.strip()
    return text if _PKG.match(text) else None


def advisory_id(value):
    text = exact_text(value, 128)
    return text if text and _ID.match(text) else "unknown"


def clean_text(value, maximum):
    text = exact_text(value, maximum, allow_newline=True)
    if text is None:
        return None
    return " ".join(text.split())[:maximum] or None


def budget_verdict(verdict, *, kind=None, exhausted=None, negative=None,
                   over=None):
    """Exact TS verdict shape + staged-fact agreement; None = reject."""
    if type(verdict) is not dict:
        return None
    action = verdict.get("action")
    if action == "raise":
        if set(verdict) != {"action", "source"}:
            return None
        return verdict if verdict["source"] in ("used", "max", "cmp", "add") else None
    if kind is not None:  # reserve_gate
        field = {"repo": "repos_reserved", "api": "api_calls_used"}.get(kind)
        if exhausted:
            ok = verdict == {"action": "return", "value": False}
        else:
            ok = verdict == {"action": "increment", "field": field,
                             "by": 1, "value": True}
        return verdict if ok else None
    if negative is not None:
        want = "raise_negative" if negative else "proceed"
        return verdict if verdict == {"action": want} else None
    if over is not None:
        want = "raise_quota" if over else "apply_consumption"
        return verdict if verdict == {"action": want} else None
    return None
