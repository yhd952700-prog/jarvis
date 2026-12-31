"""Semantic versioning, per-version release record, pre-release acceptance
(12 items) and the release eight-piece set.

Hughes 2026-12-18: MAJOR/MINOR/PATCH; every version records version, commit,
changes, dependencies, Schema, API, compatibility, build time, SHA256 and
tests. Tests failing means no release. The current 2.0.0 is NOT a trusted
baseline until it is repaired and re-accepted -- records must say so via
``baseline_trusted=False`` rather than implying trust.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from src.common.release_value import (
    judged_baseline_trusted, judged_changes, judged_checklist,
    judged_record_field_empty, judged_record_text)
from src.common.semver import SemverError
from src.common.semver import parse_semver as _parse_semver


class ReleaseRecordError(ValueError):
    pass


def parse_semver(text: str) -> tuple[int, int, int]:
    """严格 semver 解析委托 src.common.semver（packaging 唯一权威）；
    旧手写正则已删，错误类型保 ReleaseRecordError 契约。"""
    try:
        return _parse_semver(str(text))
    except SemverError as exc:
        raise ReleaseRecordError(str(exc)) from exc


def _call(method: str, params: dict) -> dict:
    from src.dual_engine import release_record as contract

    return contract.default_client().call(
        method, contract.GLOBAL_SPACE, params)


def bump_kind(old: str, new: str) -> str:
    """Classify a version step; rejects non-increasing or skipped steps.

    Judgement sole authority is the TS core
    ``sidecar/src/release-record.ts`` (IPC ``release.record``,
    global_legacy bucket, forty-seventh batch A); strict semver
    parsing stays with packaging via ``parse_semver``. Core
    unavailable raises fail-closed, never a fabricated kind."""
    o, n = parse_semver(old), parse_semver(new)
    result = _call("bump_kind", {
        "old": str(old), "new": str(new),
        "old_triple": list(o), "new_triple": list(n),
    })
    if result.get("error"):
        raise ReleaseRecordError(str(result["error"]))
    return str(result["kind"])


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

    def __post_init__(self) -> None:
        # 只有真 True 算可信基线，"false"/1/容器绝不假可信。
        self.baseline_trusted = judged_baseline_trusted(
            self.baseline_trusted)

    def validate(self, *, require_acceptance: bool = True) -> None:
        """Judgement sole authority is the TS core (see bump_kind);
        this adapter passes typed facts only and refills the exact
        message locally from the core verdict. Core unavailable
        raises fail-closed, never a fabricated valid record."""
        parse_semver(self.version)
        changes = judged_changes(self.changes)
        if changes is None:
            raise ReleaseRecordError(
                "changes must be a list of non-empty strings")
        result = _call("validate", {
            "commit": judged_record_text(self.commit),
            "sha256": judged_record_text(self.sha256),
            "field_empty": {
                name: judged_record_field_empty(getattr(self, name))
                for name in ("dependencies", "schema", "api",
                             "compatibility", "build_time", "tests")
            },
            "changes_count": len(changes),
            "require_acceptance": require_acceptance is not False,
            "acceptance": judged_checklist(
                self.acceptance_12, PRE_RELEASE_ACCEPTANCE_12),
            "eight_pieces": judged_checklist(
                self.eight_pieces, RELEASE_EIGHT_PIECES),
        })
        if result.get("valid"):
            return
        field_name = str(result.get("field") or "")
        if field_name == "commit":
            raise ReleaseRecordError(
                f"commit must be a git hash: {self.commit!r}")
        if field_name == "sha256":
            raise ReleaseRecordError(
                "sha256 must be 64 lowercase hex chars")
        if field_name == "changes":
            raise ReleaseRecordError(
                "release record needs at least one change entry")
        if field_name == "acceptance_12":
            missing = int(result["missing_count"])
            first = PRE_RELEASE_ACCEPTANCE_12[int(result["first_missing"])]
            raise ReleaseRecordError(
                f"pre-release acceptance incomplete ({missing}/12): {first}")
        if field_name == "eight_pieces":
            first = RELEASE_EIGHT_PIECES[int(result["first_missing"])]
            raise ReleaseRecordError(
                f"release eight-piece set incomplete: {first}")
        raise ReleaseRecordError(
            f"release record field empty: {field_name}")
