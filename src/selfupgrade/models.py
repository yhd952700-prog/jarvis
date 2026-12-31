"""自升级用到的数据结构与三态退出码。

形状判定归 ``src.common.drift_value``（drift-check 20261226）：
直构垃圾不崩不骑行，假值串不读真，裸串不逐字拆。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from src.common import drift_value as _dv

# 三态口径（沿用发布门禁）
EXIT_PASS = 0
EXIT_DIFF = 1
EXIT_ARG_IO = 2
EXIT_NOT_VERIFIED = 3


@dataclass
class FileFailure:
    target: str
    expected_sha256: str
    actual_sha256: str
    added: int = 0
    removed: int = 0
    changed_lines: list[str] = field(default_factory=list)
    diff_unavailable: bool = False

    def __post_init__(self) -> None:
        self.target = _dv.text_or_empty(self.target, 1024)
        self.expected_sha256 = _dv.judged_sha256(self.expected_sha256) or ""
        self.actual_sha256 = _dv.judged_sha256(self.actual_sha256) or ""
        self.added = _dv.judged_count(self.added) or 0
        self.removed = _dv.judged_count(self.removed) or 0
        self.changed_lines = _dv.clean_text_list(
            self.changed_lines, cap=100, item_cap=2000)
        self.diff_unavailable = _dv.judged_flag(self.diff_unavailable)

    def to_dict(self) -> dict[str, Any]:
        self.__post_init__()
        return {
            "target": self.target,
            "expected_sha256": self.expected_sha256,
            "actual_sha256": self.actual_sha256,
            "added": self.added,
            "removed": self.removed,
            "changed_lines": self.changed_lines,
            "diff_unavailable": self.diff_unavailable,
        }


@dataclass
class SelfUpgradeVerifyResult:
    ok: bool
    exit_code: int
    seq: int | None = None
    manifest_sha256: str | None = None
    problems: list[str] = field(default_factory=list)
    failures: list[FileFailure] = field(default_factory=list)
    source_drift: list[str] = field(default_factory=list)
    checked_at: str = ""

    def __post_init__(self) -> None:
        self.ok = _dv.judged_flag(self.ok)
        self.exit_code = _dv.judged_exit_code(self.exit_code)
        self.seq = _dv.judged_seq(self.seq)
        self.manifest_sha256 = _dv.judged_sha256(self.manifest_sha256)
        self.problems = _dv.clean_text_list(self.problems)
        raw = self.failures if isinstance(
            self.failures, (list, tuple)) else []
        self.failures = [f for f in raw[:500]
                         if isinstance(f, FileFailure)]
        for failure in self.failures:
            failure.__post_init__()
        self.source_drift = _dv.clean_text_list(self.source_drift)
        self.checked_at = _dv.text_or_empty(self.checked_at, 128)

    def to_dict(self) -> dict[str, Any]:
        self.__post_init__()
        return {
            "ok": self.ok,
            "exit_code": self.exit_code,
            "seq": self.seq,
            "manifest_sha256": self.manifest_sha256,
            "problems": self.problems,
            "failures": [f.to_dict() for f in self.failures],
            "source_drift": self.source_drift,
            "checked_at": self.checked_at,
        }


@dataclass
class SelfUpgradeGateResult:
    name: str
    command: list[str]
    exit_code: int | None
    status: str  # pass / fail / not_verified
    duration_seconds: float
    output_tail: str = ""

    def __post_init__(self) -> None:
        self.name = _dv.text_or_empty(self.name, 256)
        self.command = _dv.clean_text_list(
            self.command, cap=64, item_cap=1024)
        self.exit_code = _dv.judged_gate_exit(self.exit_code)
        self.status = _dv.judged_gate_status(self.status)
        self.duration_seconds = _dv.judged_duration(self.duration_seconds)
        self.output_tail = _dv.text_or_empty(self.output_tail, 8000)

    def to_dict(self) -> dict[str, Any]:
        self.__post_init__()
        return {
            "name": self.name,
            "command": " ".join(self.command),
            "exit_code": self.exit_code,
            "status": self.status,
            "duration_seconds": round(self.duration_seconds, 1),
            "output_tail": self.output_tail,
        }


@dataclass
class SmokeResult:
    ok: bool
    exit_code: int
    installed: bool
    detail: str = ""
    evidence: str = ""

    def __post_init__(self) -> None:
        self.ok = _dv.judged_flag(self.ok)
        self.exit_code = _dv.judged_exit_code(self.exit_code)
        self.installed = _dv.judged_flag(self.installed)
        self.detail = _dv.text_or_empty(self.detail)
        self.evidence = _dv.text_or_empty(self.evidence, 1024)

    def to_dict(self) -> dict[str, Any]:
        self.__post_init__()
        return {
            "ok": self.ok,
            "exit_code": self.exit_code,
            "installed": self.installed,
            "detail": self.detail,
            "evidence": self.evidence,
        }
