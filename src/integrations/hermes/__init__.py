"""Hermes Agent ports for Jarvis (F line, feature/open-source-integration).

Two low-coupling modules adapted from NousResearch/hermes-agent
(commit f475d8c5e7f7a21dfeaa53317d5c4215e6bcc785, MIT):
bounded curated memory and skill-draft validation. Both are behind
feature flags that default OFF; neither forms a second runtime.
See THIRD_PARTY_NOTICES.md and SBOM-hermes.json in this package.
"""

from .bounded_memory import (
    BoundedMemoryStore,
    FrozenSnapshot,
    HermesMemoryDisabled,
    MemoryEntry,
    MemoryScope,
    PendingWrite,
    memory_enabled,
    scan_memory_content,
)
from .skill_draft import (
    HermesSkillDraftDisabled,
    SkillDraft,
    approve_skill_draft,
    create_skill_draft,
    parse_skill_markdown,
    reject_skill_draft,
    scan_skill_text,
    skill_draft_enabled,
)

__all__ = [
    "BoundedMemoryStore",
    "FrozenSnapshot",
    "HermesMemoryDisabled",
    "HermesSkillDraftDisabled",
    "MemoryEntry",
    "MemoryScope",
    "PendingWrite",
    "SkillDraft",
    "approve_skill_draft",
    "create_skill_draft",
    "memory_enabled",
    "parse_skill_markdown",
    "reject_skill_draft",
    "scan_memory_content",
    "scan_skill_text",
    "skill_draft_enabled",
]
