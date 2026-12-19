"""Skill draft validation -- adapter over the TS core.

Provenance
----------
Upstream project : NousResearch/hermes-agent
Upstream commit  : f475d8c5e7f7a21dfeaa53317d5c4215e6bcc785
Upstream path    : tools/skill_manager_tool.py
License          : MIT, Copyright (c) 2025 Nous Research
                   (full text in THIRD_PARTY_NOTICES.md beside this
                   package; directory licence: repository root
                   LICENSE is MIT and covers tools/, no
                   enterprise/ee/AGPL/BSL/SSPL paths)
Upstream NOTICE  : none present at repository root at the pinned commit.

Dual-engine ninth batch A (2026-12-19): the skill-draft judgement
(SKILL.md frontmatter validation rules -- slug, description
required/length, body non-empty, size bounds, delimiter rules and
error ordering -- the seven risk-scan patterns, and the
approve/reject state rules) lives ONLY in
``sidecar/src/skill-draft.ts``; the Python judgement that lived
here was deleted. This module is the adapter: it extracts the
frontmatter *shape* with PyYAML (the same YAML authority as
gateway/skill_import.split_frontmatter -- the hand-written
per-line parser deleted 2026-12-19 is not resurrected in either
language), sends document text + shape to the core via
``src/dual_engine/skill_draft.py``, and mints draft IDs / the
content hash after the core validates. Shape extraction and
identity minting are not judgements. Core unavailable fails
closed with :class:`SkillDraftCoreError` (503) -- never a
fabricated clean scan, valid document or approval, no Python
fallback. The draft chain's old fail-open validation is deleted
with this port; the install preview's advisory findings field
stays honestly absent when the core is down.

Jarvis adaptations (modification record, unchanged by the port):
  * Draft-only: validation produces a pending_approval draft.
    Nothing here writes to a skills directory, enables a skill, or
    lets a skill self-modify into effect. Approval and enablement
    stay with the existing Jarvis approval flow; a skill carries
    no authorisation of its own (tool calls inside a skill still
    pass permission x approval).
  * Identity is by immutable ID: skill_id / draft_id /
    employee_id / session_id / request_id. The skill name is a
    slug, never a key for employee relationships.
  * Two distinct flags -- do not conflate them. (a) The F-line
    draft chain (src/gateway/skill_draft_chain.py) is ON by
    default: flag JARVIS_SKILL_DRAFT_CHAIN_ENABLED defaults ON,
    explicit 0/false/no/off turns it off. The chain calls
    parse_skill_markdown + scan_skill_text directly (not gated by
    the Hermes flag below): task/dialogue drafts are validated
    here, queued pending, decided through the workflow approval
    chain, and only an approved draft registers as a usable skill.
    (b) Feature flag JARVIS_HERMES_SKILL_DRAFT_ENABLED defaults ON
    (explicit 0/false/no/off is the rollback) and gates
    create_skill_draft in this module and the risk scan wired into
    the skill install preview (src/gateway/skill_packages.py
    declaration_summary) as advisory hermes_risk_findings:
    findings never block or allow installation by themselves
    (existing declared-risk and approval gates decide).
  * ``space_id`` is optional on every entry point: a caller with a
    real Space passes it (envelope + payload claim must agree);
    the principal-scoped callers are unbound and travel under the
    ``global_legacy`` envelope bucket, which grants nothing.
"""

from __future__ import annotations

import hashlib
import os
import uuid
from dataclasses import dataclass
from typing import Any, Optional

import yaml

ENABLED_ENV = "JARVIS_HERMES_SKILL_DRAFT_ENABLED"

#: Contract mirrors of the bounds in sidecar/src/skill-draft.ts,
#: pinned equal by tests/test_dual_engine_skill_draft.py. The
#: bounds themselves are judged in the TS core.
MAX_SKILL_CHARS = 100_000
MAX_DESCRIPTION_CHARS = 1024


class HermesSkillDraftDisabled(RuntimeError):
    """Raised when the Hermes skill-draft port is used while its flag is off."""


class SkillDraftCoreError(RuntimeError):
    """Skill-draft core unavailable/refused; fail closed.

    ``status`` mirrors the message-pages adapter shape so gateway
    surfaces can report 503 honestly instead of a fabricated
    verdict.
    """

    status = 503
    code = "skill_draft_unavailable"

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


_OFF_VALUES = {"0", "false", "no", "off"}


def skill_draft_enabled() -> bool:
    """Default ON; explicit 0/false/no/off is the rollback."""
    return (os.environ.get(ENABLED_ENV) or "").strip().lower() not in _OFF_VALUES


@dataclass(frozen=True)
class SkillDraft:
    draft_id: str
    skill_id: str
    name: str
    description: str
    body: str
    content_sha256: str
    status: str  # pending_approval | approved | rejected
    risk_findings: tuple
    employee_id: Optional[str] = None
    source_session_id: Optional[str] = None
    source_request_id: Optional[str] = None
    version: int = 1


# -- YAML shape extraction (syntax only; judgement is the TS core's) ---------


class _FrontmatterLoader(yaml.SafeLoader):
    """SafeLoader without YAML 1.1 bool resolution.

    Frontmatter name/description are strings: ``name: yes`` is the slug
    "yes", not boolean True (slug names yes/no/on/off/true/false must
    survive).
    """


_FrontmatterLoader.yaml_implicit_resolvers = {
    key: [
        (tag, regexp)
        for tag, regexp in resolvers
        if tag != "tag:yaml.org,2002:bool"
    ]
    for key, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()
}


def _reject_aliases(node, seen: set) -> None:
    """Fail closed on anchor aliases (alias-expansion surface).

    PyYAML compose returns the anchored node object itself at each alias
    site, so a repeated node identity is an alias (merge keys included).
    """
    if id(node) in seen:
        raise ValueError("frontmatter aliases are not allowed")
    seen.add(id(node))
    value = getattr(node, "value", None)
    if isinstance(value, list):
        for item in value:
            if isinstance(item, tuple):
                for sub in item:
                    _reject_aliases(sub, seen)
            else:
                _reject_aliases(item, seen)


def _value_shape(value: Any) -> dict:
    """Tag a raw YAML value by kind for the TS core; no verdict here."""
    if value is None:
        return {"kind": "null"}
    if isinstance(value, bool):
        return {"kind": "bool"}
    if isinstance(value, list):
        return {"kind": "list"}
    if isinstance(value, dict):
        return {"kind": "dict"}
    return {"kind": "scalar", "value": str(value)}


def _frontmatter_shape(text: Any) -> Optional[dict]:
    """Extract the frontmatter shape, or None when there is none to read.

    Delimiter/emptiness/size *judgement* is the TS core's; this only
    locates the frontmatter block so PyYAML can read its syntax. When
    the block cannot be located the core judges the document from the
    text alone. YAML syntax failures travel as the error class string
    (never echoing the offending frontmatter) for the core to order
    against the other rules.
    """
    if not isinstance(text, str):
        return None
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end is None:
        return None
    raw = "\n".join(lines[1:end])
    loader = _FrontmatterLoader(raw)
    try:
        node = loader.get_single_node()
        if node is None:
            return {"name": {"kind": "missing"},
                    "description": {"kind": "missing"}, "error": None}
        _reject_aliases(node, set())
        data = loader.construct_document(node)
    except ValueError as exc:
        return {"error": str(exc)}
    except yaml.YAMLError:
        return {"error": "frontmatter is not valid YAML"}
    finally:
        loader.dispose()
    if data is None:
        return {"name": {"kind": "missing"},
                "description": {"kind": "missing"}, "error": None}
    if not isinstance(data, dict):
        return {"error": "frontmatter must be a YAML mapping"}
    meta = {str(key).strip().lower(): value for key, value in data.items()}
    return {
        "name": _value_shape(meta["name"]) if "name" in meta
        else {"kind": "missing"},
        "description": _value_shape(meta["description"])
        if "description" in meta else {"kind": "missing"},
        "error": None,
    }


# -- core transport -----------------------------------------------------------


def _core_client():
    from src.dual_engine.skill_draft import default_client

    return default_client()


#: TS refusal reasons that preserve the pre-port ValueError contract.
_VALUE_ERROR_REASONS = {"invalid_document", "invalid_status", "risk_findings"}


def _call(method: str, space_id: Optional[str], params: dict) -> Any:
    from src.dual_engine.skill_draft import (
        SkillDraftRefusalError,
        envelope_space_id,
    )

    envelope = envelope_space_id(space_id)
    payload = dict(params)
    if space_id:
        payload["space_id"] = envelope
    try:
        return _core_client().call(method, envelope, payload)
    except SkillDraftRefusalError as exc:
        if exc.reason in _VALUE_ERROR_REASONS:
            # Preserve the pre-port ValueError contract.
            raise ValueError(str(exc)) from exc
        raise SkillDraftCoreError(
            f"skill draft core refused ({exc.reason}): {exc}"
        ) from exc
    except Exception as exc:  # transport boundary: fail closed
        raise SkillDraftCoreError(
            f"skill draft core unavailable: {exc}") from exc


# -- public API (contracts unchanged; judgement in the TS core) --------------


def parse_skill_markdown(text: str, *,
                         space_id: Optional[str] = None) -> tuple:
    """Return (name, description, body) or raise ValueError with the reason."""
    outcome = _call("parse_skill_markdown", space_id, {
        "text": text,
        "frontmatter": _frontmatter_shape(text),
    })
    return outcome["name"], outcome["description"], outcome["body"]


def scan_skill_text(text: str, *,
                    space_id: Optional[str] = None) -> tuple:
    """Risk findings for a skill document; empty tuple means no findings."""
    outcome = _call("scan_skill_text", space_id, {"text": text})
    return tuple(outcome["risk_findings"])


def create_skill_draft(text: str, *, employee_id=None, source_session_id=None,
                       source_request_id=None, skill_id=None, version=1,
                       enabled: Optional[bool] = None,
                       space_id: Optional[str] = None) -> SkillDraft:
    """Validate a SKILL.md document into a pending-approval draft.

    A draft with risk findings is still returned (status pending_approval)
    so a human approver sees the findings; it can never be approved
    through approve_skill_draft while findings are present.
    """
    if enabled is None:
        enabled = skill_draft_enabled()
    if not enabled:
        raise HermesSkillDraftDisabled(
            f"{ENABLED_ENV} is explicitly off; Hermes skill drafts are disabled"
        )
    outcome = _call("validate_skill_draft", space_id, {
        "text": text,
        "frontmatter": _frontmatter_shape(text),
    })
    return SkillDraft(
        draft_id=uuid.uuid4().hex,
        skill_id=skill_id or uuid.uuid4().hex,
        name=outcome["name"],
        description=outcome["description"],
        body=outcome["body"],
        content_sha256=hashlib.sha256(text.encode("utf-8")).hexdigest(),
        status="pending_approval",
        risk_findings=tuple(outcome["risk_findings"]),
        employee_id=employee_id,
        source_session_id=source_session_id,
        source_request_id=source_request_id,
        version=version,
    )


def approve_skill_draft(draft: SkillDraft, *,
                        space_id: Optional[str] = None) -> SkillDraft:
    """Mark a clean draft approved. Approval does not enable the skill;
    enablement remains a separate Jarvis action."""
    outcome = _call("approve_skill_draft", space_id, {
        "status": draft.status,
        "risk_findings": list(draft.risk_findings),
    })
    return SkillDraft(**{**draft.__dict__, "status": outcome["status"]})


def reject_skill_draft(draft: SkillDraft, *,
                       space_id: Optional[str] = None) -> SkillDraft:
    outcome = _call("reject_skill_draft", space_id, {
        "status": draft.status,
    })
    return SkillDraft(**{**draft.__dict__, "status": outcome["status"]})
