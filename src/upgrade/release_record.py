"""Semantic versioning, per-version release record, pre-release acceptance
(12 items) and the release eight-piece set.

Hughes 2026-12-18: MAJOR/MINOR/PATCH; every version records version, commit,
changes, dependencies, Schema, API, compatibility, build time, SHA256 and
tests. Tests failing means no release. The current 2.0.0 is NOT a trusted
baseline until it is repaired and re-accepted -- records must say so via
``baseline_trusted=False`` rather than implying trust.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from src.common.semver import SemverError
from src.common.semver import parse_semver as _parse_semver

_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_COMMIT = re.compile(r"^[0-9a-f]{7,40}$")


class ReleaseRecordError(ValueError):
    pass


def parse_semver(text: str) -> tuple[int, int, int]:
    """严格 semver 解析委托 src.common.semver（packaging 唯一权威）；
    旧手写正则已删，错误类型保 ReleaseRecordError 契约。"""
    try:
        return _parse_semver(str(text))
    except SemverError as exc:
        raise ReleaseRecordError(str(exc)) from exc


def bump_kind(old: str, new: str) -> str:
    """Classify a version step; rejects non-increasing or skipped steps."""
    o, n = parse_semver(old), parse_semver(new)
    if n <= o:
        raise ReleaseRecordError(f"version must increase: {old} -> {new}")
    if n[0] != o[0]:
        if n[1:] != (0, 0) or n[0] != o[0] + 1:
            raise ReleaseRecordError(f"MAJOR step must be {o[0]+1}.0.0, got {new}")
        return "MAJOR"
    if n[1] != o[1]:
        if n[2] != 0 or n[1] != o[1] + 1:
            raise ReleaseRecordError(f"MINOR step must be {o[0]}.{o[1]+1}.0, got {new}")
        return "MINOR"
    if n[2] != o[2] + 1:
        raise ReleaseRecordError(f"PATCH step must be {o[0]}.{o[1]}.{o[2]+1}, got {new}")
    return "PATCH"


#: 发布前 12 项验收 (all must pass; any failure blocks the release).
PRE_RELEASE_ACCEPTANCE_12: tuple[str, ...] = (
    "clean tree on the single mainline branch; version == commit == tag",
    "full test suite green (deterministic failures = 0)",
    "backup + verify + restore drill passes on a copy of real-shaped data",
    "migration registry: every shipped migration registered, destructive "
    "ones carry Hughes authorization",
    "compat matrix updated for plugin/Connector/Provider/DB/API/config/"
    "credential/signing with evidence",
    "program/data separation: installer never overwrites user data dir",
    "upgrade path from previous release tested end-to-end (not just fresh install)",
    "failure recovery tested: interrupted upgrade restores or forward-fixes",
    "package SHA256 recorded; signature verified or unsigned stated plainly",
    "no plaintext credentials in package, logs, or release record",
    "desktop + mobile click-through acceptance in the user's real state",
    "release record complete (this module) and eight-piece set present",
)

#: 发布八件套 (eight artifacts every formal release ships together).
RELEASE_EIGHT_PIECES: tuple[str, ...] = (
    "installer/package artifact",
    "SHA256SUMS for every artifact",
    "release record (RECORD.json: version/commit/changes/deps/schema/api/"
    "compat/build time/sha256/tests)",
    "changelog / release notes",
    "compat matrix snapshot",
    "migration list for this version (from migration_registry)",
    "backup-restore drill report",
    "acceptance checklist result (12 items, each pass/fail with evidence)",
)


@dataclass
class ReleaseRecord:
    version: str
    commit: str
    changes: list[str]
    dependencies: str
    schema: str
    api: str
    compatibility: str
    build_time: str
    sha256: str
    tests: str
    baseline_trusted: bool = False
    acceptance_12: dict[str, bool] = field(default_factory=dict)
    eight_pieces: dict[str, bool] = field(default_factory=dict)

    def validate(self, *, require_acceptance: bool = True) -> None:
        parse_semver(self.version)
        if not _COMMIT.match(self.commit):
            raise ReleaseRecordError(f"commit must be a git hash: {self.commit!r}")
        if not _SHA256.match(self.sha256):
            raise ReleaseRecordError("sha256 must be 64 lowercase hex chars")
        for name in ("dependencies", "schema", "api", "compatibility",
                     "build_time", "tests"):
            if not getattr(self, name).strip():
                raise ReleaseRecordError(f"release record field empty: {name}")
        if not self.changes:
            raise ReleaseRecordError("release record needs at least one change entry")
        if require_acceptance:
            missing = [i for i in PRE_RELEASE_ACCEPTANCE_12
                       if not self.acceptance_12.get(i)]
            if missing:
                raise ReleaseRecordError(
                    f"pre-release acceptance incomplete ({len(missing)}/12): {missing[0]}")
            missing8 = [p for p in RELEASE_EIGHT_PIECES if not self.eight_pieces.get(p)]
            if missing8:
                raise ReleaseRecordError(
                    f"release eight-piece set incomplete: {missing8[0]}")
