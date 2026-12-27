"""Task judgement sole authority (task-check 2026-12-27).

Residual task-API shapes took tampered values straight through:
container task_id/status/title rode by repr (secret included) into
lifecycle events, a container goal-exception status crashed the HTTP
translation while 99999 passed, a non-dict task crashed retry-claim
settlement, a bare-string owner subtree split into single letters
(widening visibility), a container principal crashed owners, and a
container task_id echoed by repr in the 404 body. Garbage now fails
closed and never echoes. Text judgement delegates to
``open_value.judged_text``, HTTP status/code to ``registry_value``,
principal sets to ``catalog_value.principals_or_empty``.
"""
from __future__ import annotations

from typing import Any, Mapping, Optional

from .catalog_value import principals_or_empty
from .open_value import judged_text
from .registry_value import error_code_or_none, http_status_or_none

__all__ = [
    "goal_http_parts",
    "owners_list",
    "task_contract_error_parts",
    "task_contract_method",
    "task_contract_params",
    "task_contract_space",
    "task_count",
    "task_id_text",
    "task_key_text",
    "task_mapping",
    "task_number_or_none",
    "task_text",
]

_MAX_ID = 256
_MAX_TITLE = 500


def task_text(value: Any, max_chars: int = _MAX_TITLE) -> str:
    """Bounded real text, else empty (containers never repr-ride)."""
    return judged_text(value, max_chars)


def task_id_text(value: Any) -> str:
    """Bounded single-token id text, else empty."""
    text = judged_text(value, _MAX_ID)
    if not text or any(ch.isspace() for ch in text):
        return ""
    return text


def task_mapping(value: Any) -> Mapping[str, Any]:
    """Real mapping or empty; garbage rows read as no task fields."""
    return value if isinstance(value, Mapping) else {}


def goal_http_parts(exc: BaseException) -> tuple[int, str, str]:
    """(status, code, message) judged; garbage reads neutral 500."""
    status = http_status_or_none(getattr(exc, "status_code", None)) or 500
    code = error_code_or_none(getattr(exc, "code", None)) \
        or "goal_action_failed"
    message = task_text(getattr(exc, "detail", None), 2000) \
        or task_text(getattr(exc, "message", None), 2000)
    return status, code, message


def owners_list(principal: Any, subtree: Any,
                extra: Optional[str] = None) -> list[str]:
    """Visible owners: bare string is ONE principal, garbage nobody."""
    owners = principals_or_empty(principal)
    owners |= principals_or_empty(subtree)
    if extra:
        owners |= principals_or_empty(extra)
    return sorted(owners)


# ── task-check-b 20261227: dual-engine task contracts ──
# task_dimensions/task_priority envelope/build/unwrap/transport
# echoed container reprs (secrets), crashed on unhashable method,
# bare params, non-mapping response/outcome, and verdict decode
# crashed/rode tampered counts. Judgement delegates to
# failure_value; no second copy.

def task_contract_space(value: Any) -> Optional[str]:
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def task_contract_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def task_contract_params(value: Any) -> Optional[dict]:
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def task_contract_error_parts(error: Any, fallback: str) -> dict:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = fallback
    return parts


def task_count(value: Any) -> int:
    """Tampered verdict count: real int only, clamped, else 0."""
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return min(1000000000, max(0, value))


def task_number_or_none(value: Any) -> Optional[float]:
    """Finite real number only; bool/string/container/NaN -> None."""
    import math
    if isinstance(value, bool):
        return None
    if isinstance(value, str):
        # TS roundDecimal verdict encoding: bounded numeric text.
        text = value.strip()
        if not text or len(text) > 64:
            return None
        try:
            value = float(text)
        except ValueError:
            return None
    if not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def task_key_text(value: Any, fallback: str) -> str:
    """Bounded grouping key; container/garbage reads fallback."""
    return task_text(value, 128) or fallback
