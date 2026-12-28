"""Evolution experiment shape judgement sole authority
(experiment-check 20261227).

The mlops/eval/replay checks judged the tracker, lightweight
experiment identity and replay folding, but the evolution
experiment lifecycle (propose -> benchmark -> approve ->
deploy) still rode garbage: an infinite observed metric
approved and deployed as a fake improvement, the string
"false" counted as owner approval and as a passed sandbox
rehearsal, container description/proposer/approver rode into
the ledger, a container category crashed tier lookup, an
unhashable id crashed lookup, and stored garbage rows
(container category, string judgement/rehearsal, inf
observed, NaN created_at) crashed list/is_improved/deploy.
This module only judges shapes, fail-closed; generic
cleaning delegates to export_value, secret shape to redaction.
Safety flags count only real True -- "false" never approves.
"""
from __future__ import annotations

import math
import time
import unicodedata
from typing import Any, Optional

from src.common.export_value import clean_export_value
from src.common.redaction import contains_secret

__all__ = [
    "bounded_clean", "category_text", "gate_status", "history_rows",
    "identity_or_none", "identity_or_raise", "judgement_or_none",
    "metric_or_raise", "observed_or_none", "rehearsal_or_none",
    "rehearsal_passed", "status_or_raise", "text",
    "text_or_raise", "timestamp_or_now", "true_only",
]

_VERDICTS = ("improved", "regressed", "inconclusive", "insufficient")
_GATE_STATUSES = ("", "pending", "approved", "rejected")
MAX_HISTORY = 10000


def _exact_text(value: Any, maximum: int = 10000) -> Optional[str]:
    """Exact str only: evil strip/lower hooks never run, secret-shaped
    and bidi/control text never rides the ledger."""
    if type(value) is not str or len(value) > maximum:
        return None
    if any(unicodedata.category(ch) in ("Cc", "Cf", "Cs")
           and ch not in "\n\t" for ch in value):
        return None
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return None
    if contains_secret(value):
        return None
    return value


_DROP = object()


def bounded_clean(value: Any, depth: int = 0) -> Any:
    """Export-cleaned copy with text bounded (export cleaning alone
    keeps a 100k string; ledger rows must stay bounded and replay
    must verify the record exactly as stored)."""
    cleaned = clean_export_value(value) if depth == 0 else value
    if type(cleaned) is str:
        return cleaned if len(cleaned) <= 10000 else _DROP
    if type(cleaned) is dict:
        if depth >= 8:
            return _DROP
        out = {}
        for key, item in list(cleaned.items())[:1000]:
            item_cleaned = bounded_clean(item, depth + 1)
            if item_cleaned is not _DROP:
                out[key] = item_cleaned
        return out
    if type(cleaned) is list:
        if depth >= 8:
            return _DROP
        return [item for item in
                (bounded_clean(i, depth + 1) for i in cleaned[:10000])
                if item is not _DROP]
    return cleaned


def identity_or_none(value: Any) -> Optional[str]:
    cleaned = _exact_text(value, 256)
    if cleaned is None or not cleaned.strip():
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in cleaned):
        return None
    return cleaned.strip()


def identity_or_raise(value: Any, name: str) -> str:
    cleaned = identity_or_none(value)
    if cleaned is None:
        raise ValueError(f"{name} must be real text")
    return cleaned


def text(value: Any, default: str = "") -> str:
    cleaned = _exact_text(value)
    return cleaned if cleaned is not None else default


def text_or_raise(value: Any, name: str) -> str:
    cleaned = _exact_text(value)
    if cleaned is None or not cleaned.strip():
        raise ValueError(f"{name} must be non-empty real text")
    return cleaned


def category_text(value: Any) -> str:
    """Category label; missing reads skill, garbage reads ''
    (tier lookup fails closed to HIGH, never crashes/low)."""
    if value is None:
        return "skill"
    cleaned = _exact_text(value, 128)
    return cleaned.strip().lower() if cleaned is not None else ""


def metric_or_raise(value: Any, name: str = "metric") -> float:
    number = observed_or_none(value)
    if number is None:
        raise ValueError(f"{name} must be a finite number")
    return number


def observed_or_none(value: Any) -> Optional[float]:
    if type(value) not in (int, float):
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def true_only(value: Any) -> bool:
    """Safety flag: only real True counts ("false" never)."""
    return value is True


def status_or_raise(value: Any, enum_cls: Any) -> Any:
    if type(value) is enum_cls:
        return value
    if type(value) is str:
        for member in enum_cls:
            if member.value == value:
                return member
    raise ValueError(f"status must be a valid {enum_cls.__name__}")


def gate_status(value: Any) -> str:
    # Exact str + canonical literal: an evil-eq object must never
    # read as "approved" and skip the HIGH deploy gate.
    if type(value) is str:
        for status in _GATE_STATUSES:
            if value == status:
                return status
    return ""


def judgement_or_none(value: Any) -> Optional[dict]:
    """Count judgement; present-but-garbage reads inconclusive
    (never falls back to a bare scalar comparison)."""
    if value is None:
        return None
    if type(value) is not dict \
            or type(value.get("verdict")) is not str \
            or value.get("verdict") not in _VERDICTS:
        return {"verdict": "inconclusive"}
    cleaned = bounded_clean(dict(value))
    if type(cleaned) is not dict \
            or cleaned.get("verdict") not in _VERDICTS:
        return {"verdict": "inconclusive"}
    return cleaned


def rehearsal_or_none(value: Any) -> Optional[dict]:
    if type(value) is not dict:
        return None
    cleaned = bounded_clean(dict(value))
    if type(cleaned) is not dict:
        return None
    cleaned["passed"] = true_only(value.get("passed"))
    return cleaned


def rehearsal_passed(value: Any) -> bool:
    return type(value) is dict and true_only(value.get("passed"))


def history_rows(value: Any) -> list:
    """Ledger rows; a bare string is not a row list."""
    if type(value) not in (list, tuple):
        return []
    out = []
    for row in value[:MAX_HISTORY]:
        if type(row) is dict:
            cleaned = bounded_clean(dict(row))
            if type(cleaned) is dict:
                out.append(cleaned)
    return out


def timestamp_or_now(value: Any) -> float:
    number = observed_or_none(value)
    if number is None or number <= 0 or number > 4102444800:
        return time.time()
    return number
