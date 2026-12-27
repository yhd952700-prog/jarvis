"""Hermes Agent ports for Jarvis (core fusion 2026-12-19).

Modules adapted from NousResearch/hermes-agent
(commit f475d8c5e7f7a21dfeaa53317d5c4215e6bcc785, MIT): bounded
curated memory (kernel-backed, Space-isolated), skill-draft
validation, terminal-text sanitizing, tool-argument coercion, and
the session lifecycle model (chat_sessions sole persistence).
All three feature flags default ON; explicit 0/false/no/off is the
per-module rollback. Skill-draft parse/scan validation also runs in
the draft chain (src/gateway/skill_draft_chain.py), ON by default
under its own flag. None of these forms a second runtime or a second
memory truth. See THIRD_PARTY_NOTICES.md and SBOM-hermes.json.
"""

from .arg_coercion import coerce_tool_args
from .bounded_memory import (
    CuratedSnapshot,
    HermesMemoryDisabled,
    HermesMemoryScope,
    bound_curated_texts,
    curated_add,
    curated_entries,
    curated_key,
    curated_patch,
    curated_remove,
    curated_render,
    curated_snapshot,
    memory_enabled,
    parse_curated,
    scan_memory_content,
)
from .session_lifecycle import (
    safe_session_filename_component,
    session_lifecycle_enabled,
)
from .skill_draft import (
    HermesSkillDraftDisabled,
    SkillDraft,
    SkillDraftCoreError,
    approve_skill_draft,
    create_skill_draft,
    parse_skill_markdown,
    reject_skill_draft,
    scan_skill_text,
    skill_draft_enabled,
)
from .text_sanitize import (
    HermesTextSanitizeDisabled,
    sanitize_display_text,
    strip_ansi,
    strip_tool_metadata_text,
    strip_unicode_tags,
    strip_unicode_tags_deep,
    text_sanitize_enabled,
)

__all__ = [
    "CuratedSnapshot",
    "HermesMemoryDisabled",
    "HermesSkillDraftDisabled",
    "HermesTextSanitizeDisabled",
    "HermesMemoryScope",
    "SkillDraft",
    "SkillDraftCoreError",
    "approve_skill_draft",
    "bound_curated_texts",
    "coerce_tool_args",
    "create_skill_draft",
    "curated_add",
    "curated_entries",
    "curated_key",
    "curated_patch",
    "curated_remove",
    "curated_render",
    "curated_snapshot",
    "memory_enabled",
    "safe_session_filename_component",
    "session_lifecycle_enabled",
    "parse_curated",
    "parse_skill_markdown",
    "reject_skill_draft",
    "sanitize_display_text",
    "scan_memory_content",
    "scan_skill_text",
    "skill_draft_enabled",
    "strip_ansi",
    "strip_tool_metadata_text",
    "strip_unicode_tags",
    "strip_unicode_tags_deep",
    "text_sanitize_enabled",
]
