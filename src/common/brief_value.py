"""Brief shape judgement sole authority (brief-check 20261227).

Briefing-speech residuals took tampered shapes straight
through: a container space stringified (secret fields
included) into the IPC envelope, an unhashable method
crashed ``build_request``, unknown methods echoed, bare
params crashed, secret params rode, non-mapping
responses/errors crashed ``unwrap_response`` while
container error name/message rode repr, transport/sidecar
exceptions echoed raw, garbage envelopes rode IPC, a
non-mapping sidecar outcome crashed, tampered verdict
units crashed or wrapped in the refill, container raw
text was stringified for speech, and container owners /
garbage chunk indices crashed the broadcast service.
Judgement delegates to ``failure_value``; garbage fails
closed, nothing echoes. Daily-brief/morning-briefing
(daily-check) and daily-summary (summary-check-b) are
not redone.
"""
from __future__ import annotations

from typing import Any, Optional

__all__ = [
    "brief_error_parts",
    "judged_brief_index",
    "judged_brief_method",
    "judged_brief_owner",
    "judged_brief_params",
    "judged_brief_space",
    "judged_brief_units",
]


def judged_brief_space(value: Any) -> Optional[str]:
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_brief_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_brief_params(value: Any) -> Optional[dict]:
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def brief_error_parts(error: Any) -> dict:
    """Judged error parts; neutral message carries the core label."""
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "briefing speech core refused"
    return parts


def judged_brief_units(value: Any, length: int) -> Optional[list]:
    """Verdict kept-indices: real list of -1 or in-range ints.

    Bool/float/container/bare-string units and out-of-range
    or wrapping negatives are garbage; the whole verdict
    reads None so the caller fails closed, never IndexError.
    """
    if not isinstance(value, list) or len(value) > 1000000:
        return None
    for unit in value:
        if isinstance(unit, bool) or not isinstance(unit, int):
            return None
        if unit != -1 and not 0 <= unit < length:
            return None
    return value


def judged_brief_owner(value: Any) -> Optional[str]:
    """Bounded single-line owner/id text; garbage reads None."""
    from src.common.failure_value import failure_text_or_empty
    return failure_text_or_empty(value, 256) or None


def judged_brief_index(value: Any, length: int) -> Optional[int]:
    """Real in-range chunk index; bool/float/str read None."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 0 <= value < length else None
