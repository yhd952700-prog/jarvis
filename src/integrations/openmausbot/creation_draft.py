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
(batch2 shard D) holds bounded, whitelist-only entries in the
upstream compartments and hands them to the confirm callback:
skills must go through the existing skill approval chain (never
enabled by staging; grade/enabled/status keys refused here) and
routines through the existing routines backend bound to the new
Bot and its Space (space/agent/owner keys refused here, forced at
confirm). Confirmation gate unchanged: unconfirmed draft
allocates no employee_id/roster row/model/permissions; confirm calls
the injected single Registry employee_create, atomically claimed so
parallel confirms create at most one Bot; callback failure rolls
back. Avatar mascot family 01-14 only. Flag default ON.
"""

from __future__ import annotations

import copy
import math
import threading
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Mapping

from src.common.role_value import (
    collaboration_role_specified, parse_collaboration_role)

ENABLED_ENV = "JARVIS_OPENMAUSBOT_CREATION_DRAFT_ENABLED"
AVATAR_MIN, AVATAR_MAX = 1, 14
DUTY_MAX_CHARS, NAME_MAX_CHARS = 500, 60
ADVANCED_KEYS = frozenset({
    "department", "parent_agent_id", "provider_model_id",
    "backup_model_id", "skill_ids", "permission_profile_id",
    "approval_policy_id", "collaboration_role", "memory_scope", "position",
    "monthly_usage_limit", "collaboration_mode", "plugins_enabled",
    "mcp_enabled",
})
_PROFILE_KEYS = frozenset({"name", "duty", "avatar_id"}) | ADVANCED_KEYS
_CONSENT_KEYS = frozenset({"acknowledgeLocalAuto", "acknowledgePeerScope"})
MAX_STAGED_SKILLS = 10
MAX_STAGED_ROUTINES = 10
_SKILL_KEYS = frozenset({"name", "description", "content", "slug"})
_ROUTINE_KEYS = frozenset({
    "name", "trigger_type", "schedule", "schedule_text", "timezone",
    "window_start", "window_end", "auto_run", "enabled",
    "confirm_duplicate", "cost_limit", "cost_period", "action_kind",
    "action_text", "plan_title", "plan_goal", "plan_steps",
    "trigger_config",
})
_ROUTINE_STR_KEYS = frozenset({
    "name", "trigger_type", "schedule", "schedule_text", "timezone",
    "window_start", "window_end", "cost_period", "action_kind",
    "action_text", "plan_title", "plan_goal",
})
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
    from src.common.env_parse import env_flag
    return env_flag(ENABLED_ENV)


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
    for key in ADVANCED_KEYS - {"skill_ids", "monthly_usage_limit",
                                "plugins_enabled", "mcp_enabled"}:
        if key in cleaned and cleaned[key] is not None and not isinstance(cleaned[key], str):
            raise ValueError(f"{key} must be a string reference")
    if cleaned.get("monthly_usage_limit") is not None:
        v = cleaned["monthly_usage_limit"]
        if (isinstance(v, bool) or not isinstance(v, (int, float))
                or not math.isfinite(v) or v < 0):
            raise ValueError("monthly_usage_limit must be a number >= 0")
    for key in ("plugins_enabled", "mcp_enabled"):
        if key in cleaned and cleaned[key] is not None \
                and not isinstance(cleaned[key], bool):
            raise ValueError(f"{key} must be a boolean")
    if cleaned.get("collaboration_mode") not in (
            None, "", "same_space", "selected", "none"):
        raise ValueError(
            "collaboration_mode must be same_space, selected or none")
    if collaboration_role_specified(cleaned.get("collaboration_role")):
        _role = parse_collaboration_role(
            cleaned["collaboration_role"], default=None)
        if _role is None:
            raise ValueError(
                "collaboration_role must be chief, lead or member")
        cleaned["collaboration_role"] = _role
    if cleaned.get("department") is not None:
        # department-check-b: any department string staged
        # (reserved/namespace/secret/5000-char) beside the
        # registry face that refuses it at confirm; judgement
        # delegates to the registry department authority and
        # the canonical spelling is what stages.
        from src.common.profile_value import registry_or_none
        _dept = registry_or_none("department", cleaned["department"])
        if _dept is None:
            raise ValueError("department is not a valid department")
        cleaned["department"] = _dept
    if cleaned.get("memory_scope") not in (None, "", "private", "department", "global"):
        raise ValueError("memory_scope must be private, department or global")
    return cleaned


def _validate_staged_skills(value: Any) -> list[dict[str, Any]]:
    """Structural staging validation only; SKILL.md semantics and the
    approval chain run in the gateway at patch/confirm time. Keys
    that could pre-approve or enable a skill are refused outright."""
    if not isinstance(value, list) or len(value) > MAX_STAGED_SKILLS:
        raise ValueError(
            f"skills must be a list of at most {MAX_STAGED_SKILLS} entries")
    cleaned: list[dict[str, Any]] = []
    names: set[str] = set()
    for entry in value:
        if not isinstance(entry, Mapping):
            raise ValueError("each staged skill must be an object")
        unknown = set(entry) - _SKILL_KEYS
        if unknown:
            raise ValueError(
                "staged skill keys not allowed (approval/enabled state "
                f"is never staged): {sorted(unknown)!r}")
        _reject_secrets(entry, "skills")
        name = entry.get("name")
        content = entry.get("content")
        if not isinstance(name, str) or not name.strip() or len(name) > 100:
            raise ValueError("staged skill name must be 1-100 characters")
        if (not isinstance(content, str) or not content.strip()
                or len(content) > 20000):
            raise ValueError(
                "staged skill content must be 1-20000 characters")
        description = entry.get("description") or ""
        if not isinstance(description, str) or len(description) > 500:
            raise ValueError("staged skill description must be <=500 chars")
        slug = entry.get("slug") or ""
        if not isinstance(slug, str) or len(slug) > 64:
            raise ValueError("staged skill slug must be <=64 chars")
        if name.strip().casefold() in names:
            raise ValueError(f"duplicate staged skill name: {name!r}")
        names.add(name.strip().casefold())
        item = {"name": name.strip(), "description": description.strip(),
                "content": content}
        if slug.strip():
            item["slug"] = slug.strip()
        cleaned.append(item)
    return cleaned


def _validate_staged_routines(value: Any) -> list[dict[str, Any]]:
    """Structural staging validation only; trigger/action/cron/Space
    semantics run through the existing routines validators in the
    gateway. Space/agent/owner/secret keys are refused: confirm
    forces the new Bot, its Space and a server-generated secret."""
    if not isinstance(value, list) or len(value) > MAX_STAGED_ROUTINES:
        raise ValueError(
            f"routines must be a list of at most {MAX_STAGED_ROUTINES} entries")
    cleaned: list[dict[str, Any]] = []
    names: set[str] = set()
    for entry in value:
        if not isinstance(entry, Mapping):
            raise ValueError("each staged routine must be an object")
        unknown = set(entry) - _ROUTINE_KEYS
        if unknown:
            raise ValueError(
                "staged routine keys not allowed (Space/agent/owner/"
                f"secret are forced at confirm): {sorted(unknown)!r}")
        _reject_secrets(entry, "routines")
        item: dict[str, Any] = {}
        for key, item_value in entry.items():
            if key in _ROUTINE_STR_KEYS:
                if not isinstance(item_value, str) or len(item_value) > 2000:
                    raise ValueError(f"staged routine {key} must be a string")
                item[key] = item_value
            elif key in ("auto_run", "enabled", "confirm_duplicate"):
                if not isinstance(item_value, bool):
                    raise ValueError(f"staged routine {key} must be a boolean")
                item[key] = item_value
            elif key == "cost_limit":
                if item_value is not None and (
                        isinstance(item_value, bool)
                        or not isinstance(item_value, (int, float))
                        or item_value < 0):
                    raise ValueError("staged routine cost_limit must be >= 0")
                item[key] = item_value
            elif key == "plan_steps":
                if (not isinstance(item_value, list)
                        or not all(isinstance(s, Mapping) for s in item_value)):
                    raise ValueError("staged routine plan_steps must be objects")
                item[key] = copy.deepcopy(list(item_value))
            elif key == "trigger_config":
                if not isinstance(item_value, Mapping):
                    raise ValueError("staged routine trigger_config must be an object")
                item[key] = copy.deepcopy(dict(item_value))
        for required in ("name", "trigger_type", "action_kind"):
            if not str(item.get(required) or "").strip():
                raise ValueError(f"staged routine {required} is required")
        item["name"] = item["name"].strip()
        if (item["name"].casefold() in names
                and not item.get("confirm_duplicate")):
            raise ValueError(f"duplicate staged routine name: {item['name']!r}")
        names.add(item["name"].casefold())
        cleaned.append(item)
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

    Refused with draft unchanged: autoApprove, unknown keys,
    secret-looking keys at any depth, approval/Space bypass keys in
    staged skills/routines, patching a non-draft. Staged
    skills/routines replace their compartment wholesale (empty list
    clears). Validation completes before any mutation.
    """
    _require_enabled()
    if not isinstance(value, Mapping):
        raise ValueError("draft patch must be an object")
    value = dict(value)
    if "autoApprove" in value:
        raise ValueError(
            "autoApprove is not a draft setting: approval policy is "
            "chosen via approval_policy_id, never weakened by a draft")
    staged: dict[str, list[dict[str, Any]]] = {}
    if "skills" in value:
        staged["skills"] = _validate_staged_skills(value.pop("skills"))
    if "routines" in value:
        staged["routines"] = _validate_staged_routines(value.pop("routines"))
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
        for compartment, entries in staged.items():
            draft.template[compartment] = entries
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
    payload = {**exported["profile"], "memory": exported["memory"],
               "skills": exported["skills"],
               "routines": exported["routines"]}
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
