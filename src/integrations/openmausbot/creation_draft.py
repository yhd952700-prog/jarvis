"""One-sentence creation draft + confirmation gate, design-ported.

Provenance
----------
Upstream project : OpenMausBot (milind-soni/OpenMausBot)
Upstream basis   : DESIGN.md creation flow (New bot + /setup interview)
                   as registered in the F-line preparation docs;
                   upstream source was NOT checked out or copied, and
                   the upstream ``enterprise/`` directory was never
                   checked out or read (see THIRD_PARTY_NOTICES.md).
License          : Apache-2.0 outside ``enterprise/``
                   (see THIRD_PARTY_NOTICES.md)
Upstream NOTICE  : present at repository root; attribution retained in
                   THIRD_PARTY_NOTICES.md.

What was ported (design / contract, re-implemented for Jarvis; no
upstream code copied verbatim and no upstream code executed):
  * the low-friction "zero form" entry: one sentence of duty (plus
    optional name and mascot choice) becomes a creation *draft*;
  * Jarvis keeps its confirmation gate (contract module 3 / K2):
    an unconfirmed draft allocates no employee_id, occupies no roster
    row, emits no status event, binds no model and no permissions;
    only confirmation calls the single Registry ``employee_create``
    entry point (injected here as a callback) and the immutable
    employee_id it returns is authoritative;
  * avatar choice is the mascot family 01-14 only; the Jarvis body
    (00) is not selectable;
  * discarding a draft leaves zero residue; a confirmed draft cannot
    be discarded or re-confirmed.

Jarvis adaptation: in-memory draft value object only; the gateway
(src/gateway/workbench.py, feature/openmaus-wire) holds drafts
owner-scoped and confirmation calls the real Bot creation path
(_create_bot -> WorkbenchStore.create_bot) as the injected callback.
Feature flag defaults ON; explicit 0/false/no/off disables.

Concurrency (audit fix 2026-12-17): confirmation is claimed atomically
under a per-draft lock by moving the draft to the intermediate
STATUS_CONFIRMING state before the injected callback runs, so parallel
confirm calls (the gateway endpoint is sync, i.e. threadpool-served)
cannot both create a Bot from one draft: the loser sees
confirming/confirmed and raises DraftStateError, and discard during
confirming is likewise refused. A callback failure rolls the draft
back to STATUS_DRAFT so the owner can retry.
"""

from __future__ import annotations

import os
import threading
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Mapping

ENABLED_ENV = "JARVIS_OPENMAUSBOT_CREATION_DRAFT_ENABLED"

AVATAR_MIN = 1
AVATAR_MAX = 14
DUTY_MAX_CHARS = 500
NAME_MAX_CHARS = 60

# Advanced settings stay collapsed in the UI but are retained in the
# draft; only these reference keys may ride along. Secrets never do:
# provider keys go through the Model Hub backend channel, not creation.
ADVANCED_KEYS = frozenset(
    {
        "department",
        "parent_agent_id",
        "provider_model_id",
        "backup_model_id",
        "skill_ids",
        "permission_profile_id",
        "approval_policy_id",
    }
)
_SECRET_MARKERS = ("secret", "api_key", "apikey", "token", "password", "credential")

STATUS_DRAFT = "draft_unconfirmed"
STATUS_CONFIRMING = "confirming"
STATUS_CONFIRMED = "confirmed"
STATUS_DISCARDED = "discarded"


class OpenMausBotCreationDraftDisabled(RuntimeError):
    """Raised when the creation-draft port is used while its flag is off."""


class DraftStateError(RuntimeError):
    """Raised on illegal draft transitions (double confirm, etc.)."""


def creation_draft_enabled() -> bool:
    # Wired into a real Jarvis path (feature/openmaus-wire): default ON;
    # only an explicit 0/false/no/off disables (rollback switch).
    return (os.environ.get(ENABLED_ENV) or "").strip().lower() not in {
        "0",
        "false",
        "no",
        "off",
    }


def _require_enabled() -> None:
    if not creation_draft_enabled():
        raise OpenMausBotCreationDraftDisabled(
            "OpenMausBot creation-draft port is disabled "
            f"(unset {ENABLED_ENV} or set it to 1 to enable)"
        )


def normalize_avatar_id(avatar_id: int | str | None) -> str | None:
    """Normalize a mascot-family choice to '01'..'14'; 00 is rejected."""
    if avatar_id is None:
        return None
    if isinstance(avatar_id, bool):
        raise ValueError("avatar_id must be a mascot family id 01-14")
    if isinstance(avatar_id, int):
        number = avatar_id
    elif isinstance(avatar_id, str) and avatar_id.strip().isdigit():
        number = int(avatar_id.strip())
    else:
        raise ValueError("avatar_id must be a mascot family id 01-14")
    if number == 0:
        raise ValueError("avatar_id 00 is the Jarvis body and is not selectable")
    if not AVATAR_MIN <= number <= AVATAR_MAX:
        raise ValueError("avatar_id must be a mascot family id 01-14")
    return f"{number:02d}"


def _validate_advanced(advanced: Mapping[str, Any] | None) -> dict[str, Any]:
    if not advanced:
        return {}
    cleaned: dict[str, Any] = {}
    for key, value in advanced.items():
        lowered = str(key).lower()
        if any(marker in lowered for marker in _SECRET_MARKERS):
            raise ValueError(
                f"advanced setting {key!r} looks like a secret; secrets are "
                "never collected in the creation flow"
            )
        if key not in ADVANCED_KEYS:
            raise ValueError(f"unknown advanced setting: {key!r}")
        cleaned[key] = value
    return cleaned


@dataclass
class CreationDraft:
    draft_id: str
    duty: str
    proposed_name: str | None
    avatar_id: str | None
    advanced: dict[str, Any] = field(default_factory=dict)
    status: str = STATUS_DRAFT
    employee_id: str | None = None
    # Guards status transitions (confirm claim / discard); never held
    # while the injected employee_create callback runs.
    _lock: threading.Lock = field(
        default_factory=threading.Lock, repr=False, compare=False
    )

    @property
    def is_unconfirmed(self) -> bool:
        return self.status == STATUS_DRAFT


def create_creation_draft(
    duty: str,
    *,
    name: str | None = None,
    avatar_id: int | str | None = None,
    advanced: Mapping[str, Any] | None = None,
) -> CreationDraft:
    """Build an unconfirmed draft. Allocates no employee_id."""
    _require_enabled()
    if not isinstance(duty, str) or not duty.strip():
        raise ValueError("duty (one sentence) is required")
    duty = duty.strip()
    if len(duty) > DUTY_MAX_CHARS:
        raise ValueError(f"duty must be at most {DUTY_MAX_CHARS} characters")
    proposed_name = name.strip() if isinstance(name, str) and name.strip() else None
    if proposed_name is not None and len(proposed_name) > NAME_MAX_CHARS:
        raise ValueError(f"name must be at most {NAME_MAX_CHARS} characters")
    return CreationDraft(
        draft_id=f"draft-{uuid.uuid4().hex}",
        duty=duty,
        proposed_name=proposed_name,
        avatar_id=normalize_avatar_id(avatar_id),
        advanced=_validate_advanced(advanced),
    )


def confirm_creation_draft(
    draft: CreationDraft,
    employee_create: Callable[[dict[str, Any]], Mapping[str, Any] | str],
) -> str:
    """Confirm a draft through the single Registry entry point.

    ``employee_create`` is injected by the caller (the real Registry
    write lives outside this port). Returns the immutable employee_id
    it allocated. Confirmation is the only transition that can produce
    an employee; it happens at most once per draft.
    """
    _require_enabled()
    # Atomically claim the draft: only the thread that moves it
    # draft -> confirming may call employee_create. Concurrent
    # confirms/discards observe the intermediate state and fail fast
    # instead of creating a second Bot.
    with draft._lock:
        if draft.status == STATUS_CONFIRMED:
            raise DraftStateError("draft is already confirmed")
        if draft.status == STATUS_CONFIRMING:
            raise DraftStateError("draft confirmation is already in progress")
        if draft.status == STATUS_DISCARDED:
            raise DraftStateError("a discarded draft cannot be confirmed")
        draft.status = STATUS_CONFIRMING
    payload: dict[str, Any] = {
        "name": draft.proposed_name,
        "duty": draft.duty,
        "avatar_id": draft.avatar_id,
        **draft.advanced,
    }
    try:
        result = employee_create(payload)
        employee_id = (
            result.get("employee_id") if isinstance(result, Mapping) else result
        )
        if not employee_id or not isinstance(employee_id, str):
            raise DraftStateError("employee_create did not return an employee_id")
    except BaseException:
        # Roll back to unconfirmed so the owner can retry; no employee
        # was recorded on the draft.
        with draft._lock:
            if draft.status == STATUS_CONFIRMING:
                draft.status = STATUS_DRAFT
        raise
    with draft._lock:
        draft.status = STATUS_CONFIRMED
        draft.employee_id = employee_id
    return employee_id


def discard_creation_draft(draft: CreationDraft) -> None:
    """Discard an unconfirmed draft, leaving zero residue."""
    _require_enabled()
    with draft._lock:
        if draft.status == STATUS_CONFIRMED:
            raise DraftStateError(
                "a confirmed employee is retired via pause/archive/delete, "
                "not by discarding the draft"
            )
        if draft.status == STATUS_CONFIRMING:
            raise DraftStateError(
                "draft confirmation is in progress and cannot be discarded"
            )
        draft.status = STATUS_DISCARDED
        draft.employee_id = None
