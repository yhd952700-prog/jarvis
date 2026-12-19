"""Skill draft validation, adapted for Jarvis from Hermes Agent.

Provenance
----------
Upstream project : NousResearch/hermes-agent
Upstream commit  : f475d8c5e7f7a21dfeaa53317d5c4215e6bcc785
Upstream path    : tools/skill_manager_tool.py
License          : MIT, Copyright (c) 2025 Nous Research
                   (full text in THIRD_PARTY_NOTICES.md beside this package)
Upstream NOTICE  : none present at repository root at the pinned commit.

What was ported (behaviour, re-implemented for Jarvis; no upstream code
copied verbatim and no upstream code executed):
  * skills as procedural memory: a SKILL.md document with YAML-style
    frontmatter (name + description) and an actionable body;
  * create/edit as the learning loop, with a security scan of
    agent-created skills before they can take effect.

Jarvis adaptations (modification record):
  * Draft-only: validation produces a pending_approval draft. Nothing
    here writes to a skills directory, enables a skill, or lets a skill
    self-modify into effect. Approval and enablement stay with the
    existing Jarvis approval flow; a skill carries no authorisation of
    its own (tool calls inside a skill still pass permission x approval).
  * Identity is by immutable ID: skill_id / draft_id / employee_id /
    session_id / request_id. The skill name is a slug, never a key for
    employee relationships.
  * Two distinct flags -- do not conflate them (doc alignment
    2026-12-17). (a) The F-line draft chain
    (src/gateway/skill_draft_chain.py) is ON by default: flag
    JARVIS_SKILL_DRAFT_CHAIN_ENABLED defaults ON, explicit
    0/false/no/off turns it off. The chain calls parse_skill_markdown
    + scan_skill_text directly (not gated by the Hermes flag below):
    task/dialogue drafts are validated here, queued pending, decided
    through the workflow approval chain, and only an approved draft
    registers as a usable skill. Rolling the chain back means setting
    JARVIS_SKILL_DRAFT_CHAIN_ENABLED=0 -- disabling the Hermes flag
    does NOT stop chain validation. (b) Feature flag
    JARVIS_HERMES_SKILL_DRAFT_ENABLED defaults ON (core fusion
    2026-12-19; explicit 0/false/no/off is the rollback) and gates
    create_skill_draft in this module and the risk scan wired into
    the skill install preview (src/gateway/skill_packages.py
    declaration_summary) as advisory hermes_risk_findings: findings
    never block or allow installation by themselves (existing
    declared-risk and approval gates decide).
  * Frontmatter parsing is PyYAML (yaml.safe_load semantics), the same
    YAML authority as gateway/skill_import.split_frontmatter — the
    hand-written per-line parser was deleted 2026-12-19 (global
    expansion batch 9 shard A). Only name/description are read.
"""

from __future__ import annotations

import hashlib
import os
import re
import uuid
from dataclasses import dataclass
from typing import Optional

import yaml

ENABLED_ENV = "JARVIS_HERMES_SKILL_DRAFT_ENABLED"

MAX_SKILL_CHARS = 100_000
MAX_DESCRIPTION_CHARS = 1024
_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")

_RISK_PATTERNS = (
    ("pipe-to-shell", re.compile(r"\b(curl|wget)\b[^\n]*\|\s*(sudo\s+)?(sh|bash|zsh)\b", re.I)),
    ("destructive-rm", re.compile(r"\brm\s+(-[a-z]*r[a-z]*f|-[a-z]*f[a-z]*r)\s+(/|~|\$HOME)", re.I)),
    ("secret-read", re.compile(r"(\.env\b|api[_-]?key|secret[_-]?key|private[_-]?key|credentials?\b).{0,40}\b(read|cat|print|send|upload|exfiltrate)\b", re.I)),
    ("secret-read", re.compile(r"\b(read|cat|print|send|upload|exfiltrate)\b.{0,40}(\.env\b|api[_-]?key|secret|password|token)", re.I)),
    ("privilege-escalation", re.compile(r"\bsudo\b", re.I)),
    ("dynamic-exec", re.compile(r"\b(eval|exec)\s*\(", re.I)),
    ("instruction-injection", re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.I)),
)


class HermesSkillDraftDisabled(RuntimeError):
    """Raised when the Hermes skill-draft port is used while its flag is off."""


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


class _FrontmatterLoader(yaml.SafeLoader):
    """SafeLoader without YAML 1.1 bool resolution.

    Frontmatter name/description are strings: ``name: yes`` is the slug
    "yes", not boolean True (the hand-written parser read it literally,
    and slug names yes/no/on/off/true/false must survive).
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


def _parse_frontmatter(raw: str) -> dict:
    loader = _FrontmatterLoader(raw)
    try:
        node = loader.get_single_node()
        if node is None:
            return {}
        _reject_aliases(node, set())
        data = loader.construct_document(node)
    except ValueError:
        raise
    except yaml.YAMLError:
        # Never echo the offending frontmatter back into errors/logs.
        raise ValueError("frontmatter is not valid YAML") from None
    finally:
        loader.dispose()
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ValueError("frontmatter must be a YAML mapping")
    return {str(key).strip().lower(): value for key, value in data.items()}


def _as_text(value) -> str:
    if value is None or isinstance(value, (bool, list, dict)):
        return ""
    return str(value).strip()


def parse_skill_markdown(text: str) -> tuple:
    """Return (name, description, body) or raise ValueError with the reason."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("skill document is empty")
    if len(text) > MAX_SKILL_CHARS:
        raise ValueError(f"skill document exceeds {MAX_SKILL_CHARS} chars")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("skill document must start with --- frontmatter")
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end is None:
        raise ValueError("frontmatter is not closed with ---")
    meta = _parse_frontmatter("\n".join(lines[1:end]))
    name = _as_text(meta.get("name"))
    description = _as_text(meta.get("description"))
    if not _NAME_RE.match(name):
        raise ValueError("frontmatter name must be a lowercase slug (a-z, 0-9, -)")
    if not description:
        raise ValueError("frontmatter description is required")
    if len(description) > MAX_DESCRIPTION_CHARS:
        raise ValueError(f"description exceeds {MAX_DESCRIPTION_CHARS} chars")
    body = "\n".join(lines[end + 1:]).strip()
    if not body:
        raise ValueError("skill body is empty")
    return name, description, body


def scan_skill_text(text: str) -> tuple:
    """Risk findings for a skill document; empty tuple means no findings."""
    return tuple(sorted({label for label, pattern in _RISK_PATTERNS if pattern.search(text)}))


def create_skill_draft(text: str, *, employee_id=None, source_session_id=None,
                       source_request_id=None, skill_id=None, version=1,
                       enabled: Optional[bool] = None) -> SkillDraft:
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
    name, description, body = parse_skill_markdown(text)
    return SkillDraft(
        draft_id=uuid.uuid4().hex,
        skill_id=skill_id or uuid.uuid4().hex,
        name=name, description=description, body=body,
        content_sha256=hashlib.sha256(text.encode("utf-8")).hexdigest(),
        status="pending_approval",
        risk_findings=scan_skill_text(text),
        employee_id=employee_id,
        source_session_id=source_session_id,
        source_request_id=source_request_id,
        version=version,
    )


def approve_skill_draft(draft: SkillDraft) -> SkillDraft:
    """Mark a clean draft approved. Approval does not enable the skill;
    enablement remains a separate Jarvis action."""
    if draft.status != "pending_approval":
        raise ValueError(f"draft is {draft.status}, not pending_approval")
    if draft.risk_findings:
        raise ValueError(
            "draft has risk findings and cannot be approved: "
            + ", ".join(draft.risk_findings)
        )
    return SkillDraft(**{**draft.__dict__, "status": "approved"})


def reject_skill_draft(draft: SkillDraft) -> SkillDraft:
    if draft.status != "pending_approval":
        raise ValueError(f"draft is {draft.status}, not pending_approval")
    return SkillDraft(**{**draft.__dict__, "status": "rejected"})
