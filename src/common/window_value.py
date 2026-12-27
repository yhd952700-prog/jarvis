"""Window contract shape judgement sole authority
(window-check 2026-12-27).

Window-family dual-engine adapters (windowing / window icon /
no-window flags) took tampered shapes straight through: a
container space stringified (secret fields included) into the
IPC envelope, an unhashable method crashed build_request,
unknown methods echoed, bare-string params crashed, secret
params rode, a huge space rode, non-mapping responses/errors
crashed unwrap_response while container error name/message
rode repr, transport/sidecar exceptions echoed raw, garbage
envelopes rode IPC, and a non-mapping sidecar outcome crashed.
Judgement delegates to failure_value; garbage fails closed,
nothing echoes. Breach-window (deadline-judged), Windows OS
shapes (windows_value) and the TS cores are not redone.
"""
from __future__ import annotations

from typing import Any, Optional


def judged_window_space(value: Any) -> Optional[str]:
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_window_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_window_params(value: Any) -> Optional[dict]:
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def window_error_parts(error: Any, label: str) -> dict:
    """Judged error parts; neutral message carries the core label."""
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = f"{label} core refused"
    return parts
