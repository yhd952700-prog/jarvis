"""Skill record residual judgement (skill-check 20261227).

Single authority for the skill-store faces the TS record core
never judged: it only received typed facts (lengths, equality
tokens) extracted with ``str(value or "")``, so a container name
or capability item was stored as its repr (secret included),
``enabled="false"`` / ``has_scripts="false"`` bool()-read as
True in create and set_enabled, content/origin/version rode
unbounded, permission_manifest/import_report kept secret keys
and caller aliases, unhashable ids crashed get, and tampered
rows rode list/get verbatim.

Label judgement delegates ``draft_value``; flags delegate
``bool_value.parse_bool_or_none`` (``"false"`` is False,
garbage is None and the write refuses); dict shapes delegate
``metadata_value.metadata_or_empty`` (bounded judged copy,
secret keys stripped).  This module only judges skill shapes.
Stock bad rows are cleaned/skipped on read, never rewritten
or deleted here.
"""
from __future__ import annotations

import unicodedata
from typing import Any, Optional

from src.common.bool_value import parse_bool, parse_bool_or_none
from src.common.draft_value import clean_draft_body, clean_draft_label
from src.common.draft_value import draft_label_or_none
from src.common.metadata_value import metadata_or_empty

__all__ = [
    "clean_skill_record", "skill_body_or_none", "skill_flag_or_none",
    "skill_id_or_none", "skill_label_or_none",
    "MAX_SKILL_CONTENT", "MAX_SKILL_FIELD",
]

MAX_SKILL_CONTENT = 1_000_000
MAX_SKILL_FIELD = 512
MAX_SKILL_ID = 128

_ALLOWED_SOURCES = ("user", "imported", "learned")
_FORMAT_KEEP = frozenset("\u200c\u200d")


def skill_label_or_none(
    value: Any, limit: int = MAX_SKILL_FIELD,
) -> Optional[str]:
    """Bounded single-line label, "" unset, None invalid."""
    label = draft_label_or_none(value)
    if label is None or len(label) > limit:
        return None
    return label


def skill_body_or_none(
    value: Any, limit: int = MAX_SKILL_CONTENT,
) -> Optional[str]:
    """Verbatim bounded multiline body; None unset/invalid.

    Callers distinguish unset from invalid by checking the
    input is not None.  Controls (except newline/tab), lone
    surrogates and bidi/format chars refuse; text itself is
    never stripped or rewritten.
    """
    if value is None or not isinstance(value, str):
        return None
    if len(value) > limit:
        return None
    for char in value:
        if char in "\n\t\r":
            continue
        code = ord(char)
        if 0xD800 <= code <= 0xDFFF:
            return None
        category = unicodedata.category(char)
        if category == "Cc":
            return None
        if category == "Cf" and char not in _FORMAT_KEEP:
            return None
    return value


def skill_flag_or_none(value: Any) -> Optional[bool]:
    """Real flag judgement; garbage reads None (refuse)."""
    return parse_bool_or_none(value)


def skill_id_or_none(value: Any) -> Optional[str]:
    """Bounded single-token skill id, else None."""
    label = skill_label_or_none(value, MAX_SKILL_ID)
    if not label or any(char.isspace() for char in label):
        return None
    return label


def _clean_str_list(value: Any, limit: int = 50) -> list[str]:
    if not isinstance(value, (list, tuple)):
        return []
    out: list[str] = []
    for item in value[:limit]:
        label = clean_draft_label(item, MAX_SKILL_FIELD)
        if label and label not in out:
            out.append(label)
    return out


def _clean_dependencies(value: Any) -> list[dict[str, str]]:
    if not isinstance(value, (list, tuple)):
        return []
    out: list[dict[str, str]] = []
    for row in value[:20]:
        if not isinstance(row, dict):
            continue
        name = clean_draft_label(row.get("name"), MAX_SKILL_FIELD)
        if name:
            out.append({
                "name": name,
                "version": clean_draft_label(
                    row.get("version"), MAX_SKILL_FIELD),
            })
    return out


def clean_skill_record(record: Any) -> Optional[dict[str, Any]]:
    """Read-face cleaned skill record; None for a bad row.

    Known fields only: unknown/secret keys never ride, flags
    re-judged fail-closed, text/lists/dicts bounded copies.
    A row without a clean id+name is skipped by readers; the
    stock row itself stays on disk untouched.
    """
    if not isinstance(record, dict):
        return None
    skill_id = skill_id_or_none(record.get("id"))
    name = clean_draft_label(record.get("name"), 80)
    if skill_id is None or not name:
        return None
    source = clean_draft_label(record.get("source"), 32)
    content = record.get("content")
    report = record.get("import_report")
    return {
        "id": skill_id,
        "name": name,
        "description": clean_draft_body(
            record.get("description"), 2000),
        "source": source if source in _ALLOWED_SOURCES else "user",
        "version": clean_draft_label(
            record.get("version"), MAX_SKILL_FIELD),
        "author": clean_draft_label(record.get("author"), 80),
        "dependencies": _clean_dependencies(
            record.get("dependencies")),
        "capabilities": _clean_str_list(record.get("capabilities")),
        "declared_permissions": _clean_str_list(
            record.get("declared_permissions")),
        "permission_manifest": metadata_or_empty(
            record.get("permission_manifest")),
        "declared_risk": clean_draft_label(
            record.get("declared_risk"), MAX_SKILL_FIELD),
        "content": (
            skill_body_or_none(content)
            if isinstance(content, str) else None),
        "origin": clean_draft_label(
            record.get("origin"), MAX_SKILL_FIELD) or None,
        "enabled": parse_bool(record.get("enabled")),
        "created_at": clean_draft_label(
            record.get("created_at"), 64),
        "updated_at": clean_draft_label(
            record.get("updated_at"), 64),
        "format": clean_draft_label(
            record.get("format"), 64) or "manual",
        "license": clean_draft_label(
            record.get("license"), MAX_SKILL_FIELD),
        "allowed_tools": _clean_str_list(
            record.get("allowed_tools")),
        "metadata": metadata_or_empty(record.get("metadata")),
        "raw_frontmatter": metadata_or_empty(
            record.get("raw_frontmatter")),
        "has_scripts": parse_bool(record.get("has_scripts")),
        "script_refs": _clean_str_list(record.get("script_refs")),
        "files": _clean_str_list(record.get("files")),
        "name_source": clean_draft_label(
            record.get("name_source"), MAX_SKILL_FIELD),
        "import_report": [
            metadata_or_empty(row)
            for row in report[:50] if isinstance(row, dict)
        ] if isinstance(report, list) else [],
        "execution_allowed": False,
        "source_tier": clean_draft_label(
            record.get("source_tier"), MAX_SKILL_FIELD),
        "category": clean_draft_label(record.get("category"), 40),
    }
