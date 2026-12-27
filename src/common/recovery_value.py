"""Recovery-code lifecycle judgement (recovery-check 2026-12-27).

Single authority for who may hold / be issued / use a recovery
code and for the discard-reason label that rides the audit chain.
Exact types only: an evil-eq ``source``/``status`` subclass used
to impersonate ``self_service``/``active`` and get a member issued
a code, a deleted root verified and was resurrected by consume,
and a container discard reason rode its secret into the audit
payload.  Garbage reads ineligible / empty, fail-closed.

Status contract (legacy preserved): a suspended root may still
be issued and use a code (regain path); a pending self-service
account may be issued at registration but may not use the code
until active; deleted or garbage status never issues or uses.
"""
from __future__ import annotations

import re
from typing import Any, Optional

from src.common.principal_names import principal_or_none

__all__ = [
    "recovery_holder_kind", "recovery_issue_allowed",
    "recovery_use_allowed", "recovery_rotate_visible",
    "recovery_reason_or_empty",
]

_REASON_RE = re.compile(r"[a-z0-9][a-z0-9_.-]{0,63}")
_STATUSES = frozenset(
    {"active", "suspended", "deleted", "pending_approval"})


def recovery_reason_or_empty(value: Any) -> str:
    """Discard-reason label: bounded machine token only.

    Internal callers pass codes like ``local_handoff_failed``;
    containers, secrets, newlines and unbounded text read empty
    instead of riding into the audit hash chain.
    """
    if type(value) is str and _REASON_RE.fullmatch(value):
        return value
    return ""


def recovery_holder_kind(
    *, principal: Any, parent_id: Any, depth: Any, root_id: Any,
    source: Any,
) -> Optional[str]:
    """``root`` / ``self_service`` / None from exact node fields.

    Root is structural: no parent, depth exactly 0, root_id is
    the principal itself.  Self-service is a member whose exact
    source is ``self_service``.  Anything else (admin-created
    member, tampered depth/root, evil subclass) holds no code.
    """
    if type(principal) is not str or principal_or_none(principal) \
            != principal:
        return None
    if type(depth) is not int or type(root_id) is not str \
            or principal_or_none(root_id) != root_id:
        return None
    if parent_id is None:
        if depth == 0 and root_id == principal:
            return "root"
        return None
    if type(parent_id) is not str \
            or principal_or_none(parent_id) != parent_id:
        return None
    if depth < 1 or type(source) is not str \
            or source != "self_service":
        return None
    return "self_service"


def _status(value: Any) -> Optional[str]:
    if type(value) is str and value in _STATUSES:
        return value
    return None


def recovery_issue_allowed(kind: Any, status: Any) -> bool:
    judged = _status(status)
    if kind == "root":
        return judged in ("active", "suspended")
    if kind == "self_service":
        return judged in ("active", "pending_approval")
    return False


def recovery_use_allowed(kind: Any, status: Any) -> bool:
    judged = _status(status)
    if kind == "root":
        return judged in ("active", "suspended")
    if kind == "self_service":
        return judged == "active"
    return False


def recovery_rotate_visible(kind: Any, status: Any) -> bool:
    """Console entry visibility: root regain or active self-service."""
    if kind == "root":
        return recovery_issue_allowed(kind, status)
    if kind == "self_service":
        return _status(status) == "active"
    return False
