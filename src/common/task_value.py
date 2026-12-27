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
    "task_id_text",
    "task_mapping",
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
