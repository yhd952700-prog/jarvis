"""Residual trace shape judgement sole authority (trace-check 2026-12-27).

Span/OTLP shapes stay with tracing_value, audit-trail shapes with
trail-check; this module judges the remaining trace faces only:
ReAct / chain-of-thought trace rendering and ``to_dict`` output,
capability traceability chains read back after possible tampering. Before
this, container step content/action_input/metadata (secrets
included) rode repr into trace text and dicts, a bare-string
``premises`` split per character, NaN/inf confidence/timestamp/
duration emitted as-is, ``success="false"`` read truthy in the
result dict, and a tampered traceability chain split a
bare string per character or rode container items to callers.
Judgement only; valid shapes pass through unchanged.
"""
from __future__ import annotations

import math
from enum import Enum
from typing import Any, Iterable, Optional

from .log_value import judged_jsonable
from .tracing_value import trace_id_or_none

MAX_TEXT_CHARS = 20000
MAX_ITEMS = 1000
MAX_COUNT = 10 ** 9


def judged_step_id_or_none(value: Any) -> Optional[str]:
    return trace_id_or_none(value)


def judged_text_or_none(value: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None
    if any(0xD800 <= ord(c) <= 0xDFFF for c in value):
        return None
    text = "".join(
        c if ord(c) >= 0x20 or c in "\n\t" else " "
        for c in value if ord(c) != 0x7F)
    return text[:MAX_TEXT_CHARS]


def judged_enum_value(value: Any, allowed: Iterable[str],
                      default: Optional[str] = None) -> Optional[str]:
    """Enum instance or exact allowed text; garbage reads default."""
    allowed_set = set(allowed)
    if isinstance(value, Enum):
        raw = value.value
        return raw if isinstance(raw, str) and raw in allowed_set else default
    if isinstance(value, str) and value in allowed_set:
        return value
    return default


def judged_ratio_or_none(value: Any) -> Optional[float]:
    """Confidence/severity: finite real number clamped to [0, 1]."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if not math.isfinite(number):
        return None
    return max(0.0, min(1.0, number))


def judged_epoch_or_none(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if not math.isfinite(number) or number < 0:
        return None
    return number


def judged_duration_ms_or_none(value: Any) -> Optional[float]:
    return judged_epoch_or_none(value)


def judged_count(value: Any, default: int = 0) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return default
    return max(0, min(MAX_COUNT, value))


def judged_bool(value: Any) -> bool:
    return value is True


def judged_id_list(value: Any) -> list:
    """Premises/traceability ids: list/tuple of tokens only; a bare
    string never splits per character, container items drop."""
    if not isinstance(value, (list, tuple)):
        return []
    out = []
    for item in list(value)[:MAX_ITEMS]:
        judged = trace_id_or_none(item)
        if judged is not None:
            out.append(judged)
    return out


def judged_traceability(value: Any) -> list:
    return judged_id_list(value)


def judged_metadata(value: Any) -> dict:
    if not isinstance(value, dict):
        return {}
    cleaned = judged_jsonable(value)
    return cleaned if isinstance(cleaned, dict) else {}


def judged_action_input(value: Any) -> Optional[dict]:
    if not isinstance(value, dict) or not value:
        return None
    cleaned = judged_jsonable(value)
    return cleaned if isinstance(cleaned, dict) and cleaned else None


# --- trace-check-b: dual-engine chain-of-thought contract shapes ---
# Envelope/method/params/error judgement delegates to failure_value
# (the contract-shape sole authority); no second copy here.

def judged_trace_space(value: Any) -> Optional[str]:
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_trace_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_trace_params(value: Any) -> Optional[dict]:
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def trace_error_parts(error: Any, fallback: str) -> dict:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = fallback
    return parts
