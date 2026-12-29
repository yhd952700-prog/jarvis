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
from .enum_value import canonical_enum_or_none

import math
from typing import Any, Iterable, Optional

from .log_value import judged_jsonable
from .tracing_value import trace_id_or_none

MAX_TEXT_CHARS = 20000
MAX_ITEMS = 1000
MAX_COUNT = 10 ** 9


def judged_step_id_or_none(value: Any) -> Optional[str]:
    return trace_id_or_none(value)


def judged_text_or_none(value: Any) -> Optional[str]:
    # Secret/shadow text rode trace rendering verbatim while the
    # history face judged it (history-check-b): one judgement.
    from .history_value import history_text_or_none
    if type(value) is not str:
        return None
    from .path_value import filler_or_noncharacter
    if filler_or_noncharacter(value):
        return None
    text = "".join(
        c if ord(c) >= 0x20 or c in "\n\t" else " "
        for c in value if ord(c) != 0x7F)
    return history_text_or_none(text[:MAX_TEXT_CHARS],
                                MAX_TEXT_CHARS)


def _redact_secret(text: str) -> str:
    from .history_value import history_text_or_none
    judged = history_text_or_none(text, MAX_TEXT_CHARS)
    return judged if judged is not None else "[redacted]"


def judged_enum_value(value: Any, allowed: Iterable[str],
                      default: Optional[str] = None) -> Optional[str]:
    """Enum instance or exact allowed text; garbage reads default."""
    raw = canonical_enum_or_none(value, allowed)
    return raw if raw is not None else default


def _exact_number(value: Any) -> Optional[float]:
    # Exact types only: evil hooks never run and an astronomical
    # int reads garbage, never OverflowError (trace-check-c).
    if type(value) not in (int, float):
        return None
    try:
        number = float(value)
    except OverflowError:
        return None
    return number if math.isfinite(number) else None


def judged_ratio_or_none(value: Any) -> Optional[float]:
    """Confidence/severity: finite real number clamped to [0, 1]."""
    number = _exact_number(value)
    if number is None:
        return None
    return max(0.0, min(1.0, number)) + 0.0


def judged_epoch_or_none(value: Any) -> Optional[float]:
    # A far-future epoch is a fabricated/fresh-forever row; a
    # little clock skew stays legitimate (trace-check-c).
    import time
    number = _exact_number(value)
    if number is None or number < 0 \
            or number > time.time() + 7 * 86400:
        return None
    return number + 0.0


def judged_duration_ms_or_none(value: Any) -> Optional[float]:
    number = _exact_number(value)
    if number is None or number < 0:
        return None
    return min(number, 7 * 24 * 3600 * 1000.0) + 0.0


def judged_count(value: Any, default: int = 0) -> int:
    if type(value) is not int:
        return default
    return max(0, min(MAX_COUNT, value))


def judged_bool(value: Any) -> bool:
    return value is True


def judged_id_list(value: Any) -> list:
    """Premises/traceability ids: list/tuple of tokens only; a bare
    string never splits per character, container items drop."""
    if type(value) not in (list, tuple):
        return []
    out = []
    seen: set = set()
    # Garbage prefix rows never eat the cap and hide true ids
    # behind them (trace-check-d): bounded wide scan collecting
    # judged ids to the cap.
    for item in list(value)[:100000]:
        if len(out) >= MAX_ITEMS:
            break
        judged = trace_id_or_none(item)
        # Case-shadow spellings are one id, never two premises.
        if judged is not None and judged.casefold() not in seen:
            seen.add(judged.casefold())
            out.append(judged)
    return out


def judged_traceability(value: Any) -> list:
    return judged_id_list(value)


def judged_metadata(value: Any) -> dict:
    if type(value) is not dict:
        return {}
    cleaned = judged_jsonable(value, _redact_secret)
    return cleaned if isinstance(cleaned, dict) else {}


def judged_action_input(value: Any) -> Optional[dict]:
    if type(value) is not dict or not value:
        return None
    cleaned = judged_jsonable(value, _redact_secret)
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


# --- openai-agents-audit 20261229: tracing export judgement ---
# OpenAI Agents SDK (MIT) tracing is on by default and exports
# sensitive inputs/outputs unless opted out. Jarvis inverse sole
# authority: export only on exact True, sensitive payload only on
# exact True with export on; garbage/strings/ints never export.


def judged_trace_export(enabled: Any, include_sensitive: Any) -> dict:
    export = enabled is True
    sensitive = export and include_sensitive is True
    return {"export": export, "sensitive": sensitive}
