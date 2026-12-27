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
identity/text/metric/enum/cleaning delegates to mlops_value.
Safety flags count only real True -- "false" never approves.
"""
from __future__ import annotations

import time
from typing import Any, Optional

from src.common import mlops_value as mv

__all__ = [
    "category_text", "gate_status", "history_rows",
    "identity_or_none", "identity_or_raise", "judgement_or_none",
    "metric_or_raise", "observed_or_none", "rehearsal_or_none",
    "rehearsal_passed", "status_or_raise", "text",
    "text_or_raise", "timestamp_or_now", "true_only",
]

_VERDICTS = ("improved", "regressed", "inconclusive", "insufficient")
_GATE_STATUSES = ("", "pending", "approved", "rejected")
MAX_HISTORY = 10000


def identity_or_none(value: Any) -> Optional[str]:
    return mv.identity(value) or None


def identity_or_raise(value: Any, name: str) -> str:
    return mv.identity_or_raise(value, name)


def text(value: Any, default: str = "") -> str:
    return mv.text(value, default)


def text_or_raise(value: Any, name: str) -> str:
    cleaned = mv.text(value)
    if not cleaned.strip():
        raise ValueError(f"{name} must be non-empty real text")
    return cleaned


def category_text(value: Any) -> str:
    """Category label; missing reads skill, garbage reads ''
    (tier lookup fails closed to HIGH, never crashes/low)."""
    if value is None:
        return "skill"
    return mv.text(value).strip().lower()


def metric_or_raise(value: Any, name: str = "metric") -> float:
    return mv.metric_or_raise(value, name)


def observed_or_none(value: Any) -> Optional[float]:
    return mv.finite_or_none(value)


def true_only(value: Any) -> bool:
    """Safety flag: only real True counts ("false" never)."""
    return value is True


def status_or_raise(value: Any, enum_cls: Any) -> Any:
    return mv.enum_or_raise(value, enum_cls, "status")


def gate_status(value: Any) -> str:
    return value if value in _GATE_STATUSES else ""


def judgement_or_none(value: Any) -> Optional[dict]:
    """Count judgement; present-but-garbage reads inconclusive
    (never falls back to a bare scalar comparison)."""
    if value is None:
        return None
    if not isinstance(value, dict) \
            or value.get("verdict") not in _VERDICTS:
        return {"verdict": "inconclusive"}
    cleaned = mv.clean_value(dict(value))
    if not isinstance(cleaned, dict) \
            or cleaned.get("verdict") not in _VERDICTS:
        return {"verdict": "inconclusive"}
    return cleaned


def rehearsal_or_none(value: Any) -> Optional[dict]:
    if not isinstance(value, dict):
        return None
    cleaned = mv.clean_value(dict(value))
    if not isinstance(cleaned, dict):
        return None
    cleaned["passed"] = true_only(value.get("passed"))
    return cleaned


def rehearsal_passed(value: Any) -> bool:
    return isinstance(value, dict) and true_only(value.get("passed"))


def history_rows(value: Any) -> list:
    """Ledger rows; a bare string is not a row list."""
    if not isinstance(value, (list, tuple)):
        return []
    out = []
    for row in value[:MAX_HISTORY]:
        if isinstance(row, dict):
            cleaned = mv.clean_value(dict(row))
            if isinstance(cleaned, dict):
                out.append(cleaned)
    return out


def timestamp_or_now(value: Any) -> float:
    number = mv.finite_or_none(value)
    if number is None or number <= 0:
        return time.time()
    return number
