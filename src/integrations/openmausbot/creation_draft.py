"""Bot creation draft staging core, ported from OpenMausBot.

Provenance: OpenMausBot (milind-soni/OpenMausBot) @ a6a2b8b,
src/lib/bot-creation-draft.ts (BotCreationDraft), read as plain text
via git show; not checked out/executed/imported; enterprise/ never
read or copied. Apache-2.0 outside enterprise/; LICENSE.txt and
NOTICE.txt bundled in this package. Modified: TS -> Python rewrite
(Apache-2.0 section 4(b)).

Core fusion 2026-12-19: the previous Jarvis design-port draft (flat
duty/name/avatar/advanced fields) is deleted. Draft state is now the
upstream BotCreationDraft shape, single source of truth: template
compartments profile/memory/skills/routines deep-copied in and on
export() (upstream structuredClone); consent
(acknowledgeLocalAuto/acknowledgePeerScope) held apart from profile
(upstream patch() strips consent out of the profile patch, so consent
never rides into the created Bot); patch() the only mutation entry;
export()/dispose(); operations needing a real Bot refused, never
staged and silently dropped (upstream: "This operation requires a
created bot").

Jarvis boundary adaptation only: profile keys are the Jarvis creation
whitelist (name/duty/avatar_id + reference advanced keys; secrets
rejected recursively; skill_ids rejected -- Skills default-available,
no enable-list semantics); autoApprove refused instead of upstream
approvalMode mapping (no draft-level auto-approve; a draft never
weakens approval); memory staging uses the upstream path->text
format and is applied at confirm with bot rollback on failure
(upstream createConfiguredBot cleanup); skills/routines staging
refused (no equivalent safe JARVIS store in this shard's scope --
routines are governance B-10), compartments stay empty. Confirmation gate unchanged: unconfirmed draft
allocates no employee_id/roster row/model/permissions; confirm calls
the injected single Registry employee_create, atomically claimed so
parallel confirms create at most one Bot; callback failure rolls
back. Avatar mascot family 01-14 only. Flag default ON.
"""

from __future__ import annotations

import copy
import os
import threading
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Mapping

ENABLED_ENV = "JARVIS_OPENMAUSBOT_CREATION_DRAFT_ENABLED"
AVATAR_MIN, AVATAR_MAX = 1, 14
DUTY_MAX_CHARS, NAME_MAX_CHARS = 500, 60
ADVANCED_KEYS = frozenset({
    "department", "parent_agent_id", "provider_model_id",
    "backup_model_id", "skill_ids", "permission_profile_id",
    "approval_policy_id",
})
_PROFILE_KEYS = frozenset({"name", "duty", "avatar_id"}) | ADVANCED_KEYS
_CONSENT_KEYS = frozenset({"acknowledgeLocalAuto", "acknowledgePeerScope"})
_SECRET_MARKERS = ("secret", "api_key", "apikey", "token", "password", "credential")
STATUS_DRAFT = "draft_unconfirmed"
STATUS_CONFIRMING = "confirming"
STATUS_CONFIRMED = "confirmed"
STATUS_DISCARDED = "discarded"


class OpenMausBotCreationDraftDisabled(RuntimeError):
    """Raised when the creation-draft port is used while flag is off."""


class DraftStateError(RuntimeError):
    """Raised on illegal draft transitions (double confirm, etc.)."""


def creation_draft_enabled() -> bool:
    return (os.environ.get(ENABLED_ENV) or "").strip().lower() not in {
        "0", "false", "no", "off"}


def _require_enabled() -> None:
    if not creation_draft_enabled():
        raise OpenMausBotCreationDraftDisabled(
            "OpenMausBot creation-draft port is disabled "
            f"(unset {ENABLED_ENV} or set it to 1 to enable)")


def normalize_avatar_id(avatar_id: int | str | None) -> str | None:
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


def _reject_secrets(value: Any, path: str) -> None:
    if isinstance(value, Mapping):
        for key, item in value.items():
            if any(m in str(key).lower() for m in _SECRET_MARKERS):
                raise ValueError(
                    f"setting {path}.{key} looks like a secret; secrets "
                    "are never collected in the creation flow")
            _reject_secrets(item, f"{path}.{key}")
    elif isinstance(value, (list, tuple)):
        for item in value:
            _reject_secrets(item, path)


def _validate_profile(profile: Mapping[str, Any]) -> dict[str, Any]:
    cleaned: dict[str, Any] = {}
    for key, value in profile.items():
        if key in _CONSENT_KEYS or key == "autoApprove":
            raise ValueError(f"{key} is not a profile setting")
        if key not in _PROFILE_KEYS:
            raise ValueError(f"unknown profile setting: {key!r}")
        if key == "skill_ids":
            raise ValueError(
                "skill_ids has no Jarvis setting: Skills are available "
                "by default and can be disabled after creation")
        _reject_secrets(value, key)
        cleaned[key] = copy.deepcopy(value)
    if "duty" in cleaned:
        duty = cleaned["duty"]
        if not isinstance(duty, str) or not duty.strip():
            raise ValueError("duty (one sentence) is required")
        cleaned["duty"] = duty.strip()
        if len(cleaned["duty"]) > DUTY_MAX_CHARS:
            raise ValueError(f"duty must be at most {DUTY_MAX_CHARS} characters")
    if "name" in cleaned:
        name = cleaned["name"]
        if name is not None and not isinstance(name, str):
            raise ValueError("name must be a string")
        cleaned["name"] = (
            name.strip() if isinstance(name, str) and name.strip() else None)
        if cleaned["name"] is not None and len(cleaned["name"]) > NAME_MAX_CHARS:
            raise ValueError(f"name must be at most {NAME_MAX_CHARS} characters")
    if "avatar_id" in cleaned:
        cleaned["avatar_id"] = normalize_avatar_id(cleaned["avatar_id"])
    for key in ADVANCED_KEYS - {"skill_ids"}:
        if key in cleaned and cleaned[key] is not None and not isinstance(cleaned[key], str):
            raise ValueError(f"{key} must be a string reference")
    return cleaned


@dataclass
class CreationDraft:
    """Upstream BotCreationDraft shape: template + consent + status."""

    draft_id: str
    template: dict[str, Any] = field(default_factory=lambda: {
        "profile": {}, "memory": {}, "skills": [], "routines": []})
    consent: dict[str, bool] = field(default_factory=dict)
    status: str = STATUS_DRAFT
    employee_id: str | None = None
    _lock: threading.Lock = field(
        default_factory=threading.Lock, repr=False, compare=False)

    @property
    def duty(self) -> str:
        return str(self.template["profile"].get("duty") or "")

    @property
    def proposed_name(self) -> str | None:
        return self.template["profile"].get("name")

    @property
    def avatar_id(self) -> str | None:
        return self.template["profile"].get("avatar_id")

    @property
    def advanced(self) -> dict[str, Any]:
        return copy.deepcopy({k: v for k, v in
                              self.template["profile"].items()
                              if k in ADVANCED_KEYS})

    @property
    def is_unconfirmed(self) -> bool:
        return self.status == STATUS_DRAFT

    def export(self) -> dict[str, Any]:
        return copy.deepcopy(self.template)

    def dispose(self) -> None:
        self.template["memory"].clear()
        self.template["skills"].clear()
        self.template["routines"].clear()


def create_creation_draft(duty: str, *, name: str | None = None,
                          avatar_id: int | str | None = None,
                          advanced: Mapping[str, Any] | None = None) -> CreationDraft:
    _require_enabled()
    profile = _validate_profile(
        {"duty": duty, "name": name, "avatar_id": avatar_id,
         **dict(advanced or {})})
    for key in ("name", "avatar_id"):
        if profile.get(key) is None:
            profile.pop(key, None)
    draft = CreationDraft(draft_id=f"draft-{uuid.uuid4().hex}")
    draft.template["profile"] = profile
    return draft


def patch_creation_draft(draft: CreationDraft,
                         value: Mapping[str, Any]) -> CreationDraft:
    """Upstream patch(): consent split out, rest merges profile.

    Refused with draft unchanged: autoApprove, memory/skills/routines
    staging, unknown keys, secret-looking keys at any depth, patching
    a non-draft. Validation completes before any mutation.
    """
    _require_enabled()
    if not isinstance(value, Mapping):
        raise ValueError("draft patch must be an object")
    value = dict(value)
    if "autoApprove" in value:
        raise ValueError(
            "autoApprove is not a draft setting: approval policy is "
            "chosen via approval_policy_id, never weakened by a draft")
    for compartment in ("skills", "routines"):
        if value.get(compartment):
            raise ValueError(
                f"staging {compartment} requires a created bot; "
                "it is not applied from a creation draft")
        value.pop(compartment, None)
    memory_patch: dict[str, str | None] = {}
    if value.get("memory") is not None:
        raw_memory = value.pop("memory")
        if not isinstance(raw_memory, Mapping) or len(raw_memory) > 20:
            raise ValueError("memory must be an object of at most 20 entries")
        for path, text in raw_memory.items():
            if not isinstance(path, str) or not path.strip() or len(path) > 200:
                raise ValueError("memory path must be 1-200 characters")
            if text is not None and (not isinstance(text, str)
                                     or len(text) > 8000):
                raise ValueError("memory text must be at most 8000 characters")
            _reject_secrets({path: text}, "memory")
            memory_patch[path.strip()] = text
    consent: dict[str, bool] = {}
    for key in _CONSENT_KEYS:
        if key in value:
            flag = value.pop(key)
            if not isinstance(flag, bool):
                raise ValueError(f"{key} must be a boolean")
            consent[key] = flag
    profile_patch = _validate_profile(value)
    with draft._lock:
        if draft.status != STATUS_DRAFT:
            raise DraftStateError(f"a {draft.status} draft cannot be patched")
        draft.consent.update(consent)
        for path, text in memory_patch.items():  # upstream setMemory
            if text is None:
                draft.template["memory"].pop(path, None)
            else:
                draft.template["memory"][path] = text
        draft.template["profile"].update(profile_patch)
        for key in ("name", "avatar_id"):
            if draft.template["profile"].get(key) is None:
                draft.template["profile"].pop(key, None)
    return draft


def confirm_creation_draft(
        draft: CreationDraft,
        employee_create: Callable[[dict[str, Any]], Mapping[str, Any] | str]) -> str:
    """Confirm via single Registry entry, at most once. Payload is the
    exported profile only -- consent never rides into the Bot."""
    _require_enabled()
    with draft._lock:
        if draft.status == STATUS_CONFIRMED:
            raise DraftStateError("draft is already confirmed")
        if draft.status == STATUS_CONFIRMING:
            raise DraftStateError("draft confirmation is already in progress")
        if draft.status == STATUS_DISCARDED:
            raise DraftStateError("a discarded draft cannot be confirmed")
        draft.status = STATUS_CONFIRMING
    exported = draft.export()
    payload = {**exported["profile"], "memory": exported["memory"]}
    try:
        result = employee_create(payload)
        employee_id = (result.get("employee_id")
                       if isinstance(result, Mapping) else result)
        if not employee_id or not isinstance(employee_id, str):
            raise DraftStateError("employee_create did not return an employee_id")
    except BaseException:
        with draft._lock:
            if draft.status == STATUS_CONFIRMING:
                draft.status = STATUS_DRAFT
        raise
    with draft._lock:
        draft.status = STATUS_CONFIRMED
        draft.employee_id = employee_id
    return employee_id


def discard_creation_draft(draft: CreationDraft) -> None:
    _require_enabled()
    with draft._lock:
        if draft.status == STATUS_CONFIRMED:
            raise DraftStateError(
                "a confirmed employee is retired via pause/archive/delete, "
                "not by discarding the draft")
        if draft.status == STATUS_CONFIRMING:
            raise DraftStateError(
                "draft confirmation is in progress and cannot be discarded")
        draft.status = STATUS_DISCARDED
        draft.employee_id = None
    draft.dispose()
