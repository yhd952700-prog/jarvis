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
  * two bounded curated stores (agent notes / user profile) with the
    upstream default character caps (2200 / 1375);
  * entries serialised with the section-sign delimiter, multiline allowed;
  * add / patch / remove addressed by a short unique substring;
  * a frozen snapshot taken at session start: mid-session writes never
    mutate the snapshot a running session already sees;
  * writes staged for approval, with the matched entry pinned at staging
    time so approval applies to exactly what the approver reviewed;
  * a lightweight scan rejecting instruction-injection / exfiltration
    shaped content before it can enter curated memory.

Jarvis adaptations (modification record):
  * Hermes profile files (MEMORY.md / USER.md under HERMES_HOME) become
    Jarvis Memory Scopes (global / user / project / agent); agent scope
    requires employee_id, project scope requires project_id. Names are
    never relationship keys; only immutable IDs are carried.
  * No file I/O and no second runtime: this is an in-memory store with
    render()/parse() serialisation helpers. Persistence, if ever enabled,
    belongs to the existing Jarvis memory kernel, not a parallel system.
  * Feature flag JARVIS_HERMES_MEMORY_ENABLED, default OFF. Constructing
    a store while the flag is off raises HermesMemoryDisabled unless the
    caller passes enabled=True explicitly (tests / approved wiring).
    The content scan (scan_memory_content) is wired (feature/f-soak)
    into the account-memory write/patch responses
    (src/gateway/account_memory.py) as advisory hermes_memory_finding,
    still flag-gated default OFF: flag off responses are byte-identical,
    rollback = unset the env var, and a port error fails open (field
    absent). The bounded store itself remains unwired (no second
    memory truth).
  * Over-limit writes are rejected with usage figures; nothing is
    silently pruned (Jarvis contract: prune only after approval).
"""

from __future__ import annotations

import os
import re
import threading
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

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
    """Raised when the Hermes bounded-memory port is used while its flag is off."""


class MemoryScope(str, Enum):
    GLOBAL = "global"
    USER = "user"
    PROJECT = "project"
    AGENT = "agent"


def memory_enabled() -> bool:
    return (os.environ.get(ENABLED_ENV) or "").strip().lower() in {"1", "true", "yes", "on"}


def scan_memory_content(content: str) -> Optional[str]:
    """Return a rejection reason for injection-shaped content, else None."""
    for pattern in _THREAT_PATTERNS:
        if pattern.search(content):
            return "content matches an instruction-injection / exfiltration pattern"
    return None


@dataclass(frozen=True)
class MemoryEntry:
    memory_id: str
    scope: MemoryScope
    content: str
    employee_id: Optional[str] = None
    project_id: Optional[str] = None
    source_session_id: Optional[str] = None
    source_request_id: Optional[str] = None


@dataclass(frozen=True)
class PendingWrite:
    pending_id: str
    action: str  # add | patch | remove
    scope: MemoryScope
    content: Optional[str]
    old_text: Optional[str]
    matched_entry: Optional[str]  # pinned at staging time
    employee_id: Optional[str] = None
    project_id: Optional[str] = None
    source_session_id: Optional[str] = None
    source_request_id: Optional[str] = None


@dataclass(frozen=True)
class FrozenSnapshot:
    """Immutable view captured at session start (upstream frozen-snapshot rule)."""

    entries: tuple

    def render(self, scope: MemoryScope) -> str:
        return ENTRY_DELIMITER.join(e.content for e in self.entries if e.scope is scope)


@dataclass
class BoundedMemoryStore:
    """One bounded curated store across Jarvis scopes. Thread-safe."""

    char_limits: dict = field(default_factory=lambda: dict(DEFAULT_CHAR_LIMITS))
    enabled: Optional[bool] = None

    def __post_init__(self) -> None:
        if self.enabled is None:
            self.enabled = memory_enabled()
        if not self.enabled:
            raise HermesMemoryDisabled(
                f"{ENABLED_ENV} is off (default); Hermes bounded memory is not enabled"
            )
        self._entries: list = []
        self._pending: dict = {}
        self._lock = threading.Lock()

    # -- identity / scope guards -------------------------------------------
    @staticmethod
    def _check_scope_ids(scope: MemoryScope, employee_id, project_id) -> None:
        if scope is MemoryScope.AGENT and not employee_id:
            raise ValueError("agent scope requires employee_id")
        if scope is MemoryScope.PROJECT and not project_id:
            raise ValueError("project scope requires project_id")

    def _visible(self, scope, employee_id, project_id):
        self._check_scope_ids(scope, employee_id, project_id)
        out = []
        for e in self._entries:
            if e.scope is not scope:
                continue
            if scope is MemoryScope.AGENT and e.employee_id != employee_id:
                continue
            if scope is MemoryScope.PROJECT and e.project_id != project_id:
                continue
            out.append(e)
        return out

    def usage(self, scope: MemoryScope, employee_id=None, project_id=None) -> dict:
        entries = self._visible(scope, employee_id, project_id)
        used = len(ENTRY_DELIMITER.join(e.content for e in entries)) if entries else 0
        return {"used": used, "limit": self.char_limits[scope.value], "entries": len(entries)}

    def entries(self, scope: MemoryScope, employee_id=None, project_id=None) -> list:
        with self._lock:
            return list(self._visible(scope, employee_id, project_id))

    def snapshot(self) -> FrozenSnapshot:
        with self._lock:
            return FrozenSnapshot(entries=tuple(self._entries))

    def render(self, scope: MemoryScope, employee_id=None, project_id=None) -> str:
        return ENTRY_DELIMITER.join(
            e.content for e in self.entries(scope, employee_id, project_id)
        )

    @staticmethod
    def parse(text: str) -> list:
        """Split serialised curated memory back into entries (upstream delimiter)."""
        if not text.strip():
            return []
        return [part.strip() for part in text.split(ENTRY_DELIMITER) if part.strip()]

    # -- staging (approval gate) -------------------------------------------
    def _resolve_unique(self, scope, old_text, employee_id, project_id) -> MemoryEntry:
        matches = [e for e in self._visible(scope, employee_id, project_id) if old_text in e.content]
        if not matches:
            raise ValueError(f"no entry in scope {scope.value} matches old_text")
        if len(matches) > 1:
            raise ValueError("old_text matches multiple entries; use a longer unique substring")
        return matches[0]

    def stage(self, action, scope, content=None, old_text=None,
              employee_id=None, project_id=None,
              source_session_id=None, source_request_id=None) -> PendingWrite:
        """Stage a write for approval. Nothing becomes active here."""
        if action not in {"add", "patch", "remove"}:
            raise ValueError(f"unknown action {action!r}")
        self._check_scope_ids(scope, employee_id, project_id)
        if action in {"add", "patch"}:
            if not content or not content.strip():
                raise ValueError(f"content is required for {action!r}")
            reason = scan_memory_content(content)
            if reason:
                raise ValueError(f"rejected: {reason}")
        with self._lock:
            matched = None
            if action in {"patch", "remove"}:
                if not old_text:
                    raise ValueError(f"old_text is required for {action!r}")
                matched = self._resolve_unique(scope, old_text, employee_id, project_id).content
            if action == "add":
                visible = self._visible(scope, employee_id, project_id)
                if any(e.content == content.strip() for e in visible):
                    raise ValueError("duplicate entry")
                projected = self.usage(scope, employee_id, project_id)["used"]
                projected += len(content.strip()) + (len(ENTRY_DELIMITER) if visible else 0)
                limit = self.char_limits[scope.value]
                if projected > limit:
                    raise ValueError(
                        f"over limit: {projected}/{limit} chars; "
                        "prune existing entries (with approval) instead of silent truncation"
                    )
            pending = PendingWrite(
                pending_id=uuid.uuid4().hex, action=action, scope=scope,
                content=content.strip() if content else None, old_text=old_text,
                matched_entry=matched, employee_id=employee_id, project_id=project_id,
                source_session_id=source_session_id, source_request_id=source_request_id,
            )
            self._pending[pending.pending_id] = pending
            return pending

    def approve(self, pending_id: str) -> Optional[MemoryEntry]:
        """Apply a staged write. Refuses if the pinned entry changed meanwhile."""
        with self._lock:
            pending = self._pending.pop(pending_id, None)
            if pending is None:
                raise ValueError("unknown or already-resolved pending_id")
            if pending.action == "add":
                entry = MemoryEntry(
                    memory_id=uuid.uuid4().hex, scope=pending.scope,
                    content=pending.content, employee_id=pending.employee_id,
                    project_id=pending.project_id,
                    source_session_id=pending.source_session_id,
                    source_request_id=pending.source_request_id,
                )
                self._entries.append(entry)
                return entry
            current = self._resolve_unique(
                pending.scope, pending.old_text, pending.employee_id, pending.project_id
            )
            if current.content != pending.matched_entry:
                raise ValueError("matched entry changed since staging; re-stage for approval")
            idx = self._entries.index(current)
            if pending.action == "remove":
                del self._entries[idx]
                return None
            patched = MemoryEntry(
                memory_id=current.memory_id, scope=current.scope,
                content=current.content.replace(pending.old_text, pending.content, 1),
                employee_id=current.employee_id, project_id=current.project_id,
                source_session_id=pending.source_session_id,
                source_request_id=pending.source_request_id,
            )
            if len(patched.content) > self.char_limits[pending.scope.value]:
                raise ValueError("patched entry would exceed the scope char limit")
            self._entries[idx] = patched
            return patched

    def reject(self, pending_id: str) -> None:
        with self._lock:
            if self._pending.pop(pending_id, None) is None:
                raise ValueError("unknown or already-resolved pending_id")

    def pending(self) -> list:
        with self._lock:
            return list(self._pending.values())
