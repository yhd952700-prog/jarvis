"""Quality residual shape judgement sole authority (quality-check).

Judges the quality faces around the TS cores: employee-quality and
eval-report contract envelopes (space/method/params/response/error),
takeover identity facts, evaluation-report adapter inputs (results,
score, top_n/limit, metrics/markdown) and employee-quality ledger
identity ids / verdict decode. Before this, a container space_id was
``str()``-ified and its repr (sensitive fields riding) became the
envelope space, an unhashable method crashed raw, container error
name/message repr-rode contract errors, a container previous-assignee
name matched its own repr, a bare-string agent_ids widened the ledger
match to single characters, a falsy injected evaluator silently
widened to the global evaluator, and NaN/inf metrics plus newline
feedback rode into metrics/markdown. TS cores keep all quality
judgement; this module only judges Python-side shapes, fail-closed.
"""
from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any, Optional

from src.common.policy_value import finite_number_or_none

MAX_SPACE_CHARS = 200
MAX_LABEL_CHARS = 500
MAX_TOP_N = 1000
MAX_LIMIT = 100000
MAX_IDS = 100


def _clean_text(value: Any, max_chars: int) -> Optional[str]:
    if type(value) is not str:
        return None
    text = value.strip()
    if not text or len(text) > max_chars:
        return None
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in text):
        return None
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return text


def space_or_none(value: Any, global_space: str) -> Optional[str]:
    """Envelope space: None/blank -> global bucket, real label -> itself.

    Garbage (container/number/bool/control text) reads None so the
    caller fails closed instead of widening to the global bucket or
    repr-riding the value into the envelope.
    """
    if value is None:
        return global_space
    if isinstance(value, str) and not value.strip():
        return global_space
    return _clean_text(value, MAX_SPACE_CHARS)


def method_or_none(value: Any, methods: Any) -> Optional[str]:
    from src.common.policy_value import exact_str_member
    text = _clean_text(value, 100)
    if text is None or not exact_str_member(text, methods):
        return None
    return text


def params_or_none(value: Any) -> Optional[dict]:
    if value is None:
        return {}
    if not isinstance(value, Mapping):
        return None
    return dict(value)


def error_parts(response: Any) -> Optional[tuple]:
    """(name, message, reason, params) judged, or None if not an error face.

    Container name/message never repr-ride; garbage params read {}.
    """
    if not type(response) is dict:
        return None
    if response.get("ok") is True:
        return None
    error = response.get("error")
    if not type(error) is dict:
        return ("Error", "quality core refused", None, {})
    name = _clean_text(error.get("name"), 100) or "Error"
    message = _clean_text(error.get("message"), MAX_LABEL_CHARS) \
        or "quality core refused"
    reason = _clean_text(error.get("reason"), 100)
    params = error.get("params")
    return (name, message, reason,
            dict(params) if type(params) is dict else {})


def outcome_or_none(outcome: Any) -> Optional[Any]:
    """Sidecar outcome value only from a judged mapping face."""
    if not isinstance(outcome, Mapping) or "outcome" not in outcome:
        return None
    return outcome["outcome"]


def identity_text(value: Any) -> str:
    """Real identity text or ""; containers never match by repr."""
    return _clean_text(value, MAX_LABEL_CHARS) or ""


def employee_ids(stable_id: Any, agent_ids: Any) -> list:
    """Judged ledger identity ids, deduped and capped.

    A bare string is ONE id (never widened to its characters);
    container/blank/control ids are dropped, never repr-matched.
    """
    raw = [stable_id]
    if type(agent_ids) is str:
        raw.append(agent_ids)
    elif type(agent_ids) in (list, tuple, set, frozenset):
        raw.extend(agent_ids)
    ids = []
    for item in raw:
        text = _clean_text(item, MAX_LABEL_CHARS)
        if text and text not in ids:
            ids.append(text)
        if len(ids) >= MAX_IDS:
            break
    return ids


def bounded_count(value: Any, *, maximum: int, name: str) -> int:
    """Real int count in [0, maximum]; bool/garbage/huge fail closed."""
    if type(value) is not int:
        raise TypeError(f"{name} must be an integer")
    if type(maximum) is not int or value < 0 or value > maximum:
        raise ValueError(f"{name} must be in [0, {maximum}]")
    return value


def score_or_raise(value: Any) -> float:
    """Finite real score; bool/string/container/NaN/inf fail closed."""
    number = finite_number_or_none(value)
    if number is None:
        raise ValueError("score must be a finite number")
    return number


def finite_metric(value: Any) -> float:
    """Gauge-safe metric: garbage/bool/NaN/inf read 0.0."""
    number = finite_number_or_none(value)
    return number if number is not None else 0.0


def markdown_line(value: Any) -> str:
    """Single-line markdown text; newlines/control never inject lines."""
    if not isinstance(value, str):
        return ""
    cleaned = "".join(
        ch if ord(ch) >= 32 and ord(ch) != 127 else " " for ch in value)
    return cleaned.strip()[:MAX_LABEL_CHARS]


def verdict_int(value: Any) -> int:
    """Verdict int; TS bigint fields cross as decimal strings."""
    if isinstance(value, bool):
        raise ValueError("quality verdict shape invalid")
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.strip().lstrip("-").isdecimal() \
            and len(value.strip()) <= 30:
        return int(value.strip())
    raise ValueError("quality verdict shape invalid")


def verdict_rate(value: Any) -> Optional[float]:
    if value is None:
        return None
    if isinstance(value, bool):
        raise ValueError("quality verdict shape invalid")
    if isinstance(value, str):
        text = value.strip()
        if not text or len(text) > 40:
            raise ValueError("quality verdict shape invalid")
        try:
            value = float(text)
        except ValueError:
            raise ValueError(
                "quality verdict shape invalid") from None
    if not isinstance(value, (int, float)):
        raise ValueError("quality verdict shape invalid")
    try:
        number = float(value)
    except OverflowError:
        raise ValueError("quality verdict shape invalid") from None
    if not math.isfinite(number):
        raise ValueError("quality verdict shape invalid")
    return number
