"""Prompt/skill version registry with rollback — single authority.

Version ordering via packaging.version (declared mature core).
Registry is append-only; rollback moves the active pointer, never
rewrites history. Registering a non-highest version (backfill) never
steals the active pointer, so a rollback is not silently undone.
Effect comparison records score per version for golden-regression
consumption. Entry shapes are judged by
:mod:`src.common.registry_value` (registry-check-b): garbage names /
versions / hashes / scores are refused, semantic duplicates
(``1.0`` vs ``1.0.0``) are duplicates, and mutated garbage rows are
skipped on read faces instead of crashing them.
"""
from __future__ import annotations
import time
from dataclasses import dataclass, field
from packaging.version import Version

from src.common.registry_value import (
    registry_name_or_none, registry_text_or_none, score_or_none,
    timestamp_or_none, version_or_none, version_text_or_none,
)


@dataclass
class VersionEntry:
    name: str
    version: str
    content_sha256: str
    created_at: float = field(default_factory=time.time)
    score: float | None = None

    def __post_init__(self):
        name = registry_name_or_none(self.name)
        version = version_text_or_none(self.version)
        sha = registry_text_or_none(self.content_sha256)
        created = timestamp_or_none(self.created_at)
        score = None if self.score is None else score_or_none(self.score)
        if name is None or version is None or sha is None or created is None \
                or (self.score is not None and score is None):
            raise ValueError("invalid version entry shape")
        self.name, self.version = name, version
        self.content_sha256, self.created_at, self.score = sha, created, score


def _judged_entry(entry) -> VersionEntry | None:
    """Re-judge a possibly mutated row; garbage rows read as absent."""
    if not isinstance(entry, VersionEntry):
        return None
    try:
        return VersionEntry(entry.name, entry.version,
                            entry.content_sha256, entry.created_at,
                            entry.score)
    except (ValueError, TypeError, AttributeError):
        return None


class VersionRegistry:
    def __init__(self):
        self._entries: dict[str, list[VersionEntry]] = {}
        self._active: dict[str, str] = {}

    def _rows(self, name) -> list[VersionEntry]:
        judged = registry_name_or_none(name)
        if judged is None:
            return []
        rows = [r for r in (_judged_entry(e)
                            for e in self._entries.get(judged, []))
                if r is not None and r.name == judged]
        rows.sort(key=lambda e: Version(e.version))
        return rows

    def register(self, name: str, version: str, content_sha256: str,
                 score: float | None = None) -> VersionEntry:
        entry = VersionEntry(name, version, content_sha256, score=score)
        rows = self._rows(entry.name)
        if any(Version(e.version) == Version(entry.version) for e in rows):
            raise ValueError(
                f"duplicate version {entry.name}@{entry.version}")
        highest_before = Version(rows[-1].version) if rows else None
        lst = self._entries.setdefault(entry.name, [])
        lst.append(entry)
        if highest_before is None or Version(entry.version) > highest_before:
            self._active[entry.name] = entry.version
        return entry

    def active(self, name: str) -> VersionEntry | None:
        judged = registry_name_or_none(name)
        if judged is None:
            return None
        v = self._active.get(judged)
        if version_or_none(v) is None:
            return None
        return next((e for e in self._rows(judged)
                     if Version(e.version) == Version(v)), None)

    def rollback(self, name: str, to_version: str) -> VersionEntry:
        judged = registry_name_or_none(name)
        target = version_or_none(to_version)
        entry = None
        if judged is not None and target is not None:
            entry = next((e for e in self._rows(judged)
                          if Version(e.version) == target), None)
        if entry is None:
            # Never echo caller shapes: a container name/version
            # repr (secret included) must not ride the error.
            raise ValueError("unknown version")
        self._active[judged] = entry.version
        return entry

    def compare(self, name: str) -> list[dict]:
        judged = registry_name_or_none(name)
        active = self.active(judged) if judged is not None else None
        return [{"version": e.version, "score": e.score,
                 "active": active is not None
                 and Version(e.version) == Version(active.version)}
                for e in self._rows(name)]
