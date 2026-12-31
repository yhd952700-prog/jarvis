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
from src.common.policy_value import WINDOWS_ADS_SUFFIXES

import re
import unicodedata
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
    instead of riding into the audit hash chain.  A secret-shaped
    token (``sk-...`` / separator-split ``s.k-...``) matches the
    token shape, so secret judgement delegates to the org/session
    authority (recovery-check-b).
    """
    if type(value) is not str or not _REASON_RE.fullmatch(value):
        return ""
    from src.common.org_value import _split_secret

    return "" if _split_secret(value) else value


def _identity_ok(value: Any) -> bool:
    """Exact stored identity, no shadow second spelling.

    ``alice:ads`` / ``alice::$DATA`` / ``alice%3aads`` / edge and
    double colons / a leading combining mark held a code beside
    the bare name while grant/owner faces refused them
    (recovery-check-b); colon/encoded judgement delegates to the
    grant authority, canonical form to principal_names.
    """
    if type(value) is not str or principal_or_none(value) != value:
        return False
    if unicodedata.category(value[0]).startswith("M"):
        return False
    from src.common.grant_value import _colon_shadow, _encoded_shadow

    squashed = unicodedata.normalize("NFKC", value).casefold()
    return not (squashed.endswith(WINDOWS_ADS_SUFFIXES)
                or _colon_shadow(value) or _encoded_shadow(value))


def _fold(value: str) -> str:
    return unicodedata.normalize("NFKC", value).casefold()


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
    if not _identity_ok(principal) or not _identity_ok(root_id):
        return None
    # Depth is a tree level, not a free integer: 10**9 rode as a
    # self-service member (recovery-check-b).  64 levels is far
    # past any real account tree.
    if type(depth) is not int or not 0 <= depth <= 64:
        return None
    if parent_id is None:
        if depth == 0 and root_id == principal:
            return "root"
        return None
    if not _identity_ok(parent_id):
        return None
    # A member parented to itself (exact or shadow spelling) is
    # no member at all (recovery-check-b).
    if _fold(parent_id) == _fold(principal):
        return None
    if depth < 1 or type(source) is not str \
            or source != "self_service":
        return None
    return "self_service"


def _status(value: Any) -> Optional[str]:
    if type(value) is str and value in _STATUSES:
        return value
    return None


def _kind(value: Any) -> Optional[str]:
    # Exact kind only: an evil-eq str impersonated "root" in
    # issue/use judgement (recovery-check-b).
    if type(value) is str and value in ("root", "self_service"):
        return value
    return None


def recovery_issue_allowed(kind: Any, status: Any) -> bool:
    kind = _kind(kind)
    judged = _status(status)
    if kind == "root":
        return judged in ("active", "suspended")
    if kind == "self_service":
        return judged in ("active", "pending_approval")
    return False


def recovery_use_allowed(kind: Any, status: Any) -> bool:
    kind = _kind(kind)
    judged = _status(status)
    if kind == "root":
        return judged in ("active", "suspended")
    if kind == "self_service":
        return judged == "active"
    return False


def recovery_rotate_visible(kind: Any, status: Any) -> bool:
    """Console entry visibility: root regain or active self-service."""
    kind = _kind(kind)
    if kind == "root":
        return recovery_issue_allowed(kind, status)
    if kind == "self_service":
        return _status(status) == "active"
    return False
