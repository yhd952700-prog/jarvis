"""Data contracts for controlled self-modification."""

from __future__ import annotations

from dataclasses import dataclass, field

from src.common.selfmod_value import (
    clean_text, command_tokens_or_none, edit_shape_ok, finite_number,
    hashes_or_empty, proposal_edits_or_empty, proposal_status_text,
    run_passed, summary_or_empty)
from enum import Enum
from typing import Any, Dict, List, Optional, Sequence


class ProposalStatus(str, Enum):
    PENDING = "pending"          # waiting for a human to confirm
    CONFIRMED = "confirmed"      # human confirmed; may be tested on a copy
    TESTING = "testing"
    #: 门禁（尤其 G2 整套 pytest）仍在执行 / 未完成。此状态禁止 finalize：
    #: 「还没跑完」不等于「通过」，中途被中断的提案必须停在这里等待重跑。
    PENDING_GATE = "pending_gate"
    PASSED = "passed"            # copy + tests passed; real workspace untouched
    REJECTED = "rejected"        # tests failed / timed out / resource limit
    APPLIED = "applied"          # explicitly promoted to the real workspace
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"


@dataclass(frozen=True)
class FileEdit:
    path: str
    content: Optional[str]  # None = delete the file

    def to_dict(self) -> Dict[str, Any]:
        # Read face cleans (c batch): container path/content never ride.
        if not edit_shape_ok(self.path, self.content):
            return {"path": "", "content": None, "delete": True}
        return {"path": self.path, "content": self.content, "delete": self.content is None}


@dataclass
class Proposal:
    id: str
    created_at: str
    updated_at: str
    title: str
    rationale: str
    status: ProposalStatus
    diff: str
    edits: List[FileEdit]
    base_hashes: Dict[str, Optional[str]]
    test_command: Optional[List[str]]
    base_version: Optional[str] = None
    reason: str = ""
    approver: str = ""
    approved_at: Optional[str] = None
    test_summary: Dict[str, Any] = field(default_factory=dict)
    backup_dir: Optional[str] = None
    applied_at: Optional[str] = None
    rolled_back_at: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        # Read face cleans whole (c batch): a str status used to crash
        # on .value, bare-string edits iterated per character, and
        # container title/hashes/summary rode into the public dict.
        return {
            "id": clean_text(self.id, 200),
            "created_at": clean_text(self.created_at, 200),
            "updated_at": clean_text(self.updated_at, 200),
            "title": clean_text(self.title, 500),
            "rationale": clean_text(self.rationale),
            "status": proposal_status_text(self.status),
            "diff": clean_text(self.diff, 4 * 1024 * 1024),
            "edits": proposal_edits_or_empty(self.edits),
            "base_hashes": hashes_or_empty(self.base_hashes),
            "test_command": command_tokens_or_none(self.test_command),
            "base_version": clean_text(self.base_version, 200) or None,
            "reason": clean_text(self.reason),
            "approver": clean_text(self.approver, 512),
            "approved_at": clean_text(self.approved_at, 200) or None,
            "test_summary": summary_or_empty(self.test_summary),
            "backup_dir": clean_text(self.backup_dir, 4096) or None,
            "applied_at": clean_text(self.applied_at, 200) or None,
            "rolled_back_at": clean_text(self.rolled_back_at, 200) or None,
        }


@dataclass(frozen=True)
class SelfModResourceLimits:
    timeout_seconds: float = 300.0
    memory_mb: int = 2048
    cpu_seconds: float = 0.0  # 0 = disabled
    poll_interval_seconds: float = 0.1
    max_output_bytes: int = 200_000


@dataclass
class RunResult:
    command: Sequence[str]
    returncode: int
    timed_out: bool
    limit_reason: str
    duration_seconds: float
    output_tail: str

    @property
    def passed(self) -> bool:
        return run_passed(self.returncode, self.timed_out, self.limit_reason)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "command": command_tokens_or_none(self.command) or [],
            "returncode": self.returncode if (
                isinstance(self.returncode, int)
                and not isinstance(self.returncode, bool)) else -1,
            "timed_out": self.timed_out is True,
            "limit_reason": clean_text(self.limit_reason, 200),
            "duration_seconds": round(finite_number(self.duration_seconds), 3),
            "output_tail": clean_text(self.output_tail, 1024 * 1024),
            "passed": self.passed,
        }
