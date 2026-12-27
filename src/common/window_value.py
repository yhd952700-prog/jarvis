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


def windowing_verdict_or_none(verdict: Any, params: Any) -> Optional[dict]:
    """Exact TS windowing verdict for the staged facts, else None.

    Window-check judged the envelope; the caller backfill was
    not: a tampered ``continue`` windowed a zero size / string
    size / mapping input, a tampered plan dropped
    complete-only, and extra secret keys rode. Only the exact
    shape the TS core emits for these facts is accepted.
    """
    if type(verdict) is not dict or type(params) is not dict:
        return None
    phase = params.get("phase")
    source = params.get("error_source")
    if phase in ("size", "step"):
        if type(source) is str and source:
            expected: dict = {"action": "raise", "source": source}
        elif params.get("kind") != "int":
            if params.get("kind") not in ("bool", "other"):
                return None
            expected = {"action": f"raise_{phase}"}
        elif params.get("lt_one") is True:
            expected = {"action": f"raise_{phase}"}
        elif params.get("lt_one") is False:
            expected = {"action": "continue"}
        else:
            return None
    elif phase == "items":
        kind = params.get("kind")
        if kind not in ("none", "bytes", "bytearray", "dict", "other"):
            return None
        expected = {"action": "continue" if kind == "other"
                    else "raise_items"}
    elif phase == "iter":
        if type(source) is str and source:
            expected = {"action": "raise", "source": source}
        elif params.get("outcome") == "type_error":
            expected = {"action": "raise_not_iterable"}
        elif params.get("outcome") == "ok":
            expected = {"action": "continue"}
        else:
            return None
    elif phase == "plan":
        size, step = params.get("size"), params.get("step")
        for text in (size, step):
            if type(text) is not str or not text.lstrip("-").isdigit():
                return None
        expected = {"action": "plan", "size": size, "step": step,
                    "complete_only": True}
    else:
        return None
    if set(verdict) != set(expected):
        return None
    for key, want in expected.items():
        got = verdict[key]
        if type(got) is not type(want) or got != want:
            return None
    return dict(verdict)


def window_row_data(value: Any) -> dict:
    """Exact dict row copy (hooks never run); garbage reads {}."""
    if not isinstance(value, dict):
        return {}
    try:
        return dict(dict.items(value))
    except Exception:
        return {}


def window_text_or_empty(value: Any) -> str:
    """Exact text only; containers/subclasses read empty."""
    return value if type(value) is str else ""


def window_bounds_or_none(value: Any) -> Optional[tuple]:
    """Exact 4-int bounds; a bare string never splits to ints."""
    if type(value) not in (list, tuple) or len(value) != 4:
        return None
    if any(type(part) is not int for part in value):
        return None
    return tuple(value)


def window_rows_or_empty(value: Any, cap: int = 1000) -> tuple:
    """Exact list/tuple rows capped; bare strings never split."""
    if type(value) not in (list, tuple):
        return ()
    return tuple(value[:cap])


def window_elements_or_empty(value: Any) -> dict:
    """Exact handle -> exact rows map; garbage entries drop."""
    if not isinstance(value, dict):
        return {}
    out: dict = {}
    for handle, rows in list(window_row_data(value).items())[:1000]:
        if type(handle) is int and handle >= 0:
            judged = window_rows_or_empty(rows)
            if judged or type(rows) in (list, tuple):
                out[handle] = judged
    return out


def window_summary_or_empty(value: Any) -> dict:
    """Judged summary: secret-named keys dropped, deep copy."""
    from src.common.action_value import clean_summary
    judged = judged_window_params(value)
    return clean_summary(judged) if judged is not None else {}


def observation_flag(value: Any) -> bool:
    """Only a real True opens/reads; "false"/1/containers never do."""
    return value is True


def observation_scope_or_none(value: Any, enum_cls: Any) -> Any:
    """Exact enum member or exact value text; subclasses/garbage None."""
    try:
        members = list(enum_cls)
    except Exception:
        return None
    for member in members:
        if value is member:
            return member
    if type(value) is str:
        for member in members:
            if value == member.value:
                return member
    return None


def observation_rows(value: Any, row_type: Any, cap: int = 100000) -> tuple:
    """Exact list/tuple of exact row type, capped; else empty.

    A bare string never splits into rows and a tampered
    container never crashes truncation or rides to_dict.
    """
    if type(value) not in (list, tuple):
        return ()
    return tuple(item for item in value[:cap]
                 if isinstance(item, row_type))


def observation_backend_text(value: Any) -> str:
    """Bounded exact backend label; containers read empty."""
    text = window_text_or_empty(value)
    return text[:128] if text and not any(
        ord(c) < 32 for c in text) else ""
