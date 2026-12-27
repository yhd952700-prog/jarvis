"""Catalog shape judgement sole authority (catalog-check 20261226).

Catalogues (model-management routing catalog, executor capability
catalog, local skill catalog) read stored/caller shapes at the exact
point where a wrong reading puts a disabled model into routing,
splits a bare owner string into single characters so account "a"
borrows alice's Key, or rides a list ``name`` into the directory as
a repr. This module only judges shapes, fail-closed: text is never
str()-ified from containers, a bare string is one principal /
capability (never split), safety flags are on only for the real
``True``/``1``, and bad stored rows are skipped instead of poisoning
the whole catalog. Which model routes, which capability may run and
whether a skill may install stay with their existing gates; the
adapter catalog judgement stays with the TS core
(``adapter.catalog``) and the skill-library display/version/install
judgement with ``skill.library`` -- neither is redone here.
"""
from __future__ import annotations

import unicodedata
import urllib.parse
from typing import Any, Optional

MAX_LABEL = 200
MAX_PRINCIPAL = 200
MAX_CAPABILITIES = 128
MAX_URL = 2000


def label_or_none(value: Any, high: int = MAX_LABEL) -> Optional[str]:
    """Single-line bounded label; containers/control read None."""
    if not isinstance(value, str):
        return None
    text = unicodedata.normalize("NFC", value).strip()
    if not text or len(text) > high:
        return None
    if any(unicodedata.category(ch).startswith("C") for ch in text):
        return None
    return text


def label_or_empty(value: Any, high: int = MAX_LABEL) -> str:
    """Stored label read surface: garbage reads empty, never repr."""
    return label_or_none(value, high) or ""


def enabled_or_false(value: Any) -> bool:
    """Enabled flag: only real True / int 1 is on.

    A stored ``"false"`` (or ``"true"``) string, 0, None and any
    other garbage read disabled -- fail-closed, never bool() truth.
    Callers that keep a legacy missing-means-on default pass the
    default themselves before judging.
    """
    return value is True or (type(value) is int and value == 1)


def principals_or_empty(value: Any) -> set:
    """Owner/visibility set: a bare string is ONE principal.

    ``"alice"`` must never become {'a', 'l', 'i', 'c', 'e'} (that
    let account "a" match alice's scope). Dicts/other containers
    and non-string entries authorise nobody.
    """
    if isinstance(value, str):
        label = label_or_none(value, MAX_PRINCIPAL)
        return {label} if label else set()
    if not isinstance(value, (list, tuple, set, frozenset)):
        return set()
    out = set()
    for item in value:
        label = label_or_none(item, MAX_PRINCIPAL)
        if label:
            out.add(label)
    return out


def capabilities_or_none(value: Any) -> Optional[list]:
    """Capability selection: bare string is one capability.

    None means unset ([]); a real list/tuple/set of labels deduped
    in order; any garbage entry rejects the whole selection.
    """
    if value is None:
        return []
    if isinstance(value, str):
        label = label_or_none(value, 128)
        return [label] if label else None
    if not isinstance(value, (list, tuple)):
        return None
    if len(value) > MAX_CAPABILITIES:
        return None
    out: list = []
    for item in value:
        label = label_or_none(item, 128)
        if label is None:
            return None
        if label not in out:
            out.append(label)
    return out


def base_url_or_none(value: Any) -> Optional[str]:
    """Model base_url: unset reads "", garbage reads None.

    Only http(s) URLs with a host and no embedded credentials or
    whitespace/control; a list/``javascript:``/userinfo value must
    never ride into a routing profile (caller skips the record).
    """
    if value is None:
        return ""
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text:
        return ""
    if len(text) > MAX_URL or any(
            ch.isspace() or unicodedata.category(ch).startswith("C")
            for ch in text):
        return None
    try:
        parsed = urllib.parse.urlparse(text)
    except ValueError:
        return None
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return None
    if parsed.username or parsed.password:
        return None
    return text


def flag_or_none(value: Any) -> Optional[bool]:
    """Write-surface flag: only real bool / int 0/1 judge.

    A written ``"false"`` must never enable a model or claim the
    default slot (bool() truth); garbage reads None so the caller
    rejects the write instead of guessing.
    """
    if value is True or (type(value) is int and value == 1):
        return True
    if value is False or (type(value) is int and value == 0):
        return False
    return None


def timeout_or_none(value: Any, low: float = 1.0,
                    high: float = 600.0) -> Optional[float]:
    """Write-surface timeout seconds: real finite number in range.

    ``True`` is not 1 second and ``"30"`` is not a number the store
    may silently coerce; garbage reads None (caller rejects).
    """
    if type(value) not in (int, float):
        return None
    out = float(value)
    if out != out or out in (float("inf"), float("-inf")):
        return None
    if not low <= out <= high:
        return None
    return out


def preset_row_or_none(item: Any) -> Optional[dict]:
    """Custom vendor preset row: judged shape or None (skip/reject).

    id/label must be bounded single-line labels and base_url a real
    http(s) URL without credentials; a stored ``javascript:`` row or
    list label must never ride into the preset payload or crash it.
    model/hint garbage reads empty, never repr.
    """
    if not isinstance(item, dict):
        return None
    pid = label_or_none(item.get("id"), 64)
    label = label_or_none(item.get("label"), 128)
    base_url = base_url_or_none(item.get("base_url"))
    if pid is None or label is None or not base_url:
        return None
    return {
        "id": pid,
        "label": label,
        "base_url": base_url,
        "model": label_or_empty(item.get("model"), 128),
        "hint": label_or_empty(item.get("hint"), 512),
    }
