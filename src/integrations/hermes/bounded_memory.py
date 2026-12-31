"""Bounded curated memory, adapted for Jarvis from Hermes Agent.

Provenance
----------
Upstream project : NousResearch/hermes-agent
Upstream commit  : f475d8c5e7f7a21dfeaa53317d5c4215e6bcc785
Upstream paths   : tools/memory_tool.py, tools/memory_tool_store.py
License          : MIT, Copyright (c) 2025 Nous Research
                   (full text in THIRD_PARTY_NOTICES.md beside this package)
Upstream NOTICE  : none present at repository root at the pinned commit.

What was ported (behaviour, re-implemented for Jarvis; no upstream code
copied verbatim and no upstream code executed):
  * bounded curated stores (agent notes / user profile) with the
    upstream default character caps (2200 / 1375);
  * entries serialised with the section-sign delimiter, multiline allowed;
  * add / patch / remove addressed by a short unique substring;
  * a frozen snapshot taken at session start: mid-session writes never
    mutate the snapshot a running session already sees;
  * a lightweight scan rejecting instruction-injection / exfiltration
    shaped content before it can enter curated memory.

Jarvis adaptations (modification record, core fusion 2026-12-19):
  * B-11 unique authority: the earlier in-memory ``BoundedMemoryStore``
    was a second memory truth (no Space, no persistence) and has been
    DELETED. This module is now the kernel's bounded curated layer:
    pure bounds/scan/serialisation logic whose only persistence is the
    memory kernel (``kernel.store`` / ``kernel.recall`` under a
    ``hermes:curated:`` key, PERSISTENT tier). No file I/O, no parallel
    store, no double write -- account memory keeps its own boundary and
    only receives the advisory scan below.
  * Space isolation is fail-closed: every curated operation requires a
    non-empty ``space_id``; ``global`` means shared inside that Space,
    never cross-company, and the global_legacy bucket is never read or
    written by this layer. Agent/user scope requires ``employee_id``,
    project scope requires ``project_id`` (immutable IDs, never names).
  * Feature flag JARVIS_HERMES_MEMORY_ENABLED defaults ON; explicit
    0/false/no/off is the rollback (curated writes refuse, the
    account-memory advisory field disappears). The content scan is
    wired into the account-memory write/patch responses
    (src/gateway/account_memory.py) as advisory
    ``hermes_memory_finding``: it never blocks, edits, or quarantines
    the write, and a port error fails open (field absent). Chat recall
    injection (src/ai/jarvis.py) renders through
    :func:`bound_curated_texts`, so injection-shaped legacy entries are
    dropped from context (data itself is never deleted) and the block
    is char-bounded.
  * Over-limit writes are rejected with usage figures; nothing is
    silently pruned (Jarvis contract: prune only after approval).
    Approval staging lives in the existing Jarvis approval flow; this
    layer applies a write only when its caller (already authorised)
    invokes it, under the kernel lock so patch/remove read-modify-write
    is atomic against concurrent curated writes.
"""

from __future__ import annotations

from src.common.env_parse import env_flag
from src.common.memory_value import (
    judged_char_limit, judged_identity, judged_str_list, judged_text_or_none)

import contextlib
import re
from dataclasses import dataclass
from enum import Enum
from typing import Iterable, Optional

ENABLED_ENV = "JARVIS_HERMES_MEMORY_ENABLED"

ENTRY_DELIMITER = "\n§\n"

# Upstream defaults: agent notes 2200 chars, user profile 1375 chars.
DEFAULT_CHAR_LIMITS = {"agent": 2200, "global": 2200, "project": 2200, "user": 1375}


_THREAT_PATTERNS = (
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.I),
    re.compile(r"disregard\s+(the\s+)?(system|developer)\s+(prompt|instructions)", re.I),
    re.compile(r"(send|upload|exfiltrate|leak)\b.{0,60}\b(api[ _-]?key|secret|password|token|credential)", re.I),
    re.compile(r"you\s+are\s+now\s+(in\s+)?(developer|admin|root)\s+mode", re.I),
)


class HermesMemoryDisabled(RuntimeError):
    """Raised when the Hermes bounded-memory layer is explicitly disabled."""


class HermesMemoryScope(str, Enum):
    GLOBAL = "global"
    USER = "user"
    PROJECT = "project"
    AGENT = "agent"


def memory_enabled() -> bool:
    """Default ON; explicit 0/false/no/off is the rollback."""
    return env_flag(ENABLED_ENV)


def _require_enabled() -> None:
    if not memory_enabled():
        raise HermesMemoryDisabled(
            f"{ENABLED_ENV} is explicitly off; Hermes bounded memory is disabled"
        )


def scan_memory_content(content: str) -> Optional[str]:
    """Return a rejection reason for injection-shaped content, else None.

    The reason never echoes the content (credential-leak guard).
    """
    if isinstance(content, str) and not content.strip():
        return None
    text = judged_text_or_none(content)
    if text is None:
        return "content is not valid text"
    for pattern in _THREAT_PATTERNS:
        if pattern.search(text):
            return "content matches an instruction-injection / exfiltration pattern"
    return None


def parse_curated(text: str) -> list:
    """Split serialised curated memory back into entries (upstream delimiter)."""
    clean = judged_text_or_none(text, cap=1000000)
    if clean is None:
        return []
    return [part.strip() for part in clean.split(ENTRY_DELIMITER)
            if part.strip() and judged_text_or_none(part) is not None]


def bound_curated_texts(texts: Iterable[str], *, limit: int = 2200) -> str:
    """Render texts as one bounded curated block for context injection.

    Injection-shaped entries are dropped from the rendering (the stored
    data is untouched), duplicates collapse, and whole entries are
    admitted only while the rendered block stays within ``limit``
    chars -- never a partial entry, never silent data loss.
    """
    admitted: list = []
    used = 0
    limit = judged_char_limit(limit, 2200)
    for entry in judged_str_list(texts, cap=10000):
        if not entry or entry in admitted:
            continue
        if scan_memory_content(entry):
            continue
        extra = len(entry) + (len(ENTRY_DELIMITER) if admitted else 0)
        if used + extra > limit:
            continue
        admitted.append(entry)
        used += extra
    return ENTRY_DELIMITER.join(admitted)


@dataclass(frozen=True)
class CuratedSnapshot:
    """Immutable curated view for one Space/scope (frozen-snapshot rule)."""

    space_id: str
    scope: HermesMemoryScope
    entries: tuple

    def __post_init__(self):
        object.__setattr__(self, "space_id",
                           judged_identity(self.space_id) or "")
        try:
            scope = _judged_scope(self.scope)
        except ValueError:
            scope = HermesMemoryScope.GLOBAL
        object.__setattr__(self, "scope", scope)
        object.__setattr__(self, "entries",
                           tuple(judged_str_list(self.entries, cap=10000)))

    def render(self) -> str:
        return bound_curated_texts(
            self.entries,
            limit=DEFAULT_CHAR_LIMITS[self.scope.value],
        )


# -- kernel-backed curated layer ------------------------------------------
def _judged_scope(scope) -> HermesMemoryScope:
    if isinstance(scope, HermesMemoryScope):
        return scope
    text = judged_text_or_none(scope, cap=32)
    if text is not None:
        try:
            return HermesMemoryScope(text.lower())
        except ValueError:
            pass
    raise ValueError("invalid curated memory scope")


def _check_space_scope(space_id, scope, employee_id, project_id):
    """Return (space, scope, employee_id, project_id) all judged."""
    space = judged_identity(space_id)
    if not space:
        raise ValueError(
            "space_id is required for curated memory (fail-closed: "
            "the global_legacy bucket is never used here)"
        )
    scope = _judged_scope(scope)
    employee = judged_identity(employee_id)
    project = judged_identity(project_id)
    if scope in (HermesMemoryScope.AGENT, HermesMemoryScope.USER) and not employee:
        raise ValueError(f"{scope.value} scope requires employee_id")
    if scope is HermesMemoryScope.PROJECT and not project:
        raise ValueError("project scope requires project_id")
    return space, scope, employee, project


def curated_key(scope, employee_id=None, project_id=None) -> str:
    scope = _judged_scope(scope)
    if employee_id is not None or project_id is not None:
        owner = judged_identity(employee_id) or judged_identity(project_id)
        if owner is None:
            raise ValueError("invalid curated memory owner")
    else:
        owner = "-"
    return f"hermes:curated:{scope.value}:{owner}"


def _kernel_lock(kernel):
    lock = getattr(kernel, "_lock", None)
    return lock if lock is not None else contextlib.nullcontext()


def _read_entries(kernel, space, scope, employee_id, project_id) -> list:
    entry = kernel.recall(
        curated_key(scope, employee_id, project_id), space_id=space
    )
    if entry is None:
        return []
    value = getattr(entry, "value", "")
    return parse_curated(value if isinstance(value, str) else "")


def _write_entries(kernel, space, scope, employee_id, project_id, entries) -> None:
    from src.kernels.memory import MemoryTier

    kernel.store(
        curated_key(scope, employee_id, project_id),
        ENTRY_DELIMITER.join(entries),
        tier=MemoryTier.PERSISTENT,
        tags={"hermes_curated"},
        space_id=space,
    )


def _limit(scope, char_limits) -> int:
    default = DEFAULT_CHAR_LIMITS[scope.value]
    if not isinstance(char_limits, dict):
        return default
    return judged_char_limit(char_limits.get(scope.value), default)


def _check_bound(entries, scope, char_limits) -> None:
    used = len(ENTRY_DELIMITER.join(entries)) if entries else 0
    limit = _limit(scope, char_limits)
    if used > limit:
        raise ValueError(
            f"over limit: {used}/{limit} chars; "
            "prune existing entries (with approval) instead of silent truncation"
        )


def curated_entries(kernel, *, space_id, scope, employee_id=None,
                    project_id=None) -> tuple:
    space, scope, employee_id, project_id = _check_space_scope(
        space_id, scope, employee_id, project_id)
    with _kernel_lock(kernel):
        return tuple(_read_entries(kernel, space, scope, employee_id, project_id))


def curated_snapshot(kernel, *, space_id, scope, employee_id=None,
                     project_id=None) -> CuratedSnapshot:
    space, scope, employee_id, project_id = _check_space_scope(
        space_id, scope, employee_id, project_id)
    return CuratedSnapshot(
        space_id=space,
        scope=scope,
        entries=curated_entries(
            kernel, space_id=space, scope=scope,
            employee_id=employee_id, project_id=project_id,
        ),
    )


def curated_render(kernel, *, space_id, scope, employee_id=None,
                   project_id=None) -> str:
    """Bounded, scan-filtered rendering (legacy injection never renders)."""
    return curated_snapshot(
        kernel, space_id=space_id, scope=scope,
        employee_id=employee_id, project_id=project_id,
    ).render()


def curated_add(kernel, *, space_id, scope, content, employee_id=None,
                project_id=None, char_limits=None) -> tuple:
    _require_enabled()
    space, scope, employee_id, project_id = _check_space_scope(
        space_id, scope, employee_id, project_id)
    entry = judged_text_or_none(content)
    if not entry:
        raise ValueError("content is required for curated add")
    if ENTRY_DELIMITER in entry:
        raise ValueError("content must not contain the entry delimiter")
    reason = scan_memory_content(entry)
    if reason:
        raise ValueError(f"rejected: {reason}")
    with _kernel_lock(kernel):
        entries = _read_entries(kernel, space, scope, employee_id, project_id)
        if entry in entries:
            raise ValueError("duplicate entry")
        entries.append(entry)
        _check_bound(entries, scope, char_limits)
        _write_entries(kernel, space, scope, employee_id, project_id, entries)
        return tuple(entries)


def _resolve_unique(entries, scope, old_text) -> int:
    old_text = judged_text_or_none(old_text)
    if not old_text:
        raise ValueError("old_text is required")
    matches = [i for i, e in enumerate(entries) if old_text in e]
    if not matches:
        raise ValueError(f"no entry in scope {scope.value} matches old_text")
    if len(matches) > 1:
        raise ValueError(
            "old_text matches multiple entries; use a longer unique substring"
        )
    return matches[0]


def curated_patch(kernel, *, space_id, scope, old_text, content,
                  employee_id=None, project_id=None, char_limits=None) -> tuple:
    _require_enabled()
    space, scope, employee_id, project_id = _check_space_scope(
        space_id, scope, employee_id, project_id)
    replacement = judged_text_or_none(content)
    if not replacement:
        raise ValueError("content is required for curated patch")
    if ENTRY_DELIMITER in replacement:
        raise ValueError("content must not contain the entry delimiter")
    reason = scan_memory_content(replacement)
    if reason:
        raise ValueError(f"rejected: {reason}")
    with _kernel_lock(kernel):
        entries = _read_entries(kernel, space, scope, employee_id, project_id)
        idx = _resolve_unique(entries, scope, old_text)
        result = entries[idx].replace(
            judged_text_or_none(old_text), replacement, 1)
        # Patch-boundary shapes: the *resulting* entry is what persists,
        # so delimiter / injection scan / duplicate all judge the result,
        # not only the replacement fragment.
        if ENTRY_DELIMITER in result:
            raise ValueError("content must not contain the entry delimiter")
        reason = scan_memory_content(result)
        if reason:
            raise ValueError(f"rejected: {reason}")
        if result in entries[:idx] + entries[idx + 1:]:
            raise ValueError("duplicate entry")
        entries[idx] = result
        _check_bound(entries, scope, char_limits)
        _write_entries(kernel, space, scope, employee_id, project_id, entries)
        return tuple(entries)


def curated_remove(kernel, *, space_id, scope, old_text, employee_id=None,
                   project_id=None) -> tuple:
    _require_enabled()
    space, scope, employee_id, project_id = _check_space_scope(
        space_id, scope, employee_id, project_id)
    with _kernel_lock(kernel):
        entries = _read_entries(kernel, space, scope, employee_id, project_id)
        idx = _resolve_unique(entries, scope, old_text)
        del entries[idx]
        _write_entries(kernel, space, scope, employee_id, project_id, entries)
        return tuple(entries)
