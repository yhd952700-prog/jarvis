"""Prompt/skill version registry with rollback — single authority.

Version ordering via packaging.version (declared mature core).
Registry is append-only; rollback moves the active pointer, never
rewrites history. Effect comparison records score per version for
golden-regression consumption.
"""
from __future__ import annotations
import time
from dataclasses import dataclass, field
from packaging.version import Version, InvalidVersion


@dataclass
class VersionEntry:
    name: str
    version: str
    content_sha256: str
    created_at: float = field(default_factory=time.time)
    score: float | None = None


class VersionRegistry:
    def __init__(self):
        self._entries: dict[str, list[VersionEntry]] = {}
        self._active: dict[str, str] = {}

    def register(self, name: str, version: str, content_sha256: str,
                 score: float | None = None) -> VersionEntry:
        try:
            Version(version)
        except InvalidVersion as e:
            raise ValueError(f"invalid version: {version}") from e
        entry = VersionEntry(name, version, content_sha256, score=score)
        lst = self._entries.setdefault(name, [])
        if any(e.version == version for e in lst):
            raise ValueError(f"duplicate version {name}@{version}")
        lst.append(entry)
        lst.sort(key=lambda e: Version(e.version))
        self._active[name] = lst[-1].version
        return entry

    def active(self, name: str) -> VersionEntry | None:
        v = self._active.get(name)
        return next((e for e in self._entries.get(name, []) if e.version == v), None)

    def rollback(self, name: str, to_version: str) -> VersionEntry:
        entry = next((e for e in self._entries.get(name, [])
                      if e.version == to_version), None)
        if entry is None:
            raise ValueError(f"unknown version {name}@{to_version}")
        self._active[name] = to_version
        return entry

    def compare(self, name: str) -> list[dict]:
        return [{"version": e.version, "score": e.score,
                 "active": e.version == self._active.get(name)}
                for e in self._entries.get(name, [])]
