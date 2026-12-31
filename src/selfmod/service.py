"""Controlled self-modification service.

The runtime never edits its own source tree directly. The closed loop is:

    propose (whole-file edits) -> show unified diff -> human confirm
      -> copy the workspace -> apply there -> run tests there -> verdict
      -> (optional, separately confirmed) promote to the real workspace
      -> rollback record

``run_on_copy`` never touches the real workspace. ``finalize`` is disabled unless
the service was constructed with ``allow_promote=True`` and requires a second
human-issued token.
"""

from __future__ import annotations

import hashlib
import json
import os
import secrets
import shutil
import sys
import tempfile
import tomllib
import uuid
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence

from src._time import utc_now_iso_aware as _utc_now
from src.common.atomic_write import atomic_write_bytes, load_json_file, read_bounded_text
from src.common.selfmod_value import (
    backup_entries_or_none, bounded_positive_int, edit_shape_ok,
    limits_ok, text_or_none, true_only)

from .commands import DEFAULT_ALLOWED_TEST_COMMANDS, TestCommandPolicy
from .errors import (
    ConfirmationRequired,
    InvalidEdit,
    PromotionDisabled,
    ProposalNotFound,
    SandboxError,
    SelfModError,
    StaleProposal,
    TestCommandMissing,
)
from .evidence import (
    build_evidence,
    content_digest,
    read_evidence,
    validate_evidence,
    write_evidence,
)
from .gates import diff_stat, is_repo_workspace, parse_test_counts, run_gates, validate_snapshot
from .ledger import SelfModLedger
from .models import FileEdit, ProposalStatus, SelfModResourceLimits, RunResult
from .patcher import apply_edits, generate_diff, hash_text, read_text, render
from .paths import PathPolicy
from .sandbox import command_from, run_isolated

_BACKUP_SCHEMA = "jarvis.selfmod-backup/1"
_COPY_IGNORE = (
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "data",
    "upgrade-backups",
    "upgrade-state",
    ".selfmod-state",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    ".mypy_cache",
    ".hypothesis",
    "dist",
    "build",
    "*.db",
    "*.db-wal",
    "*.db-shm",
    "*.log",
)


def _read_project_version(workspace: Path) -> Optional[str]:
    pyproject = workspace / "pyproject.toml"
    if not pyproject.is_file():
        return None
    try:
        data = tomllib.loads(read_bounded_text(pyproject))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
        return None
    project = data.get("project") if isinstance(data, dict) else None
    version = project.get("version") if isinstance(project, dict) else None
    return version.strip() if isinstance(version, str) and version.strip() else None


def _normalise_edits(edits: Iterable[FileEdit | Dict[str, Any]]) -> List[FileEdit]:
    if isinstance(edits, (str, bytes, dict)) or edits is None:
        raise InvalidEdit("编辑项必须是列表")
    result: List[FileEdit] = []
    for item in edits:
        if isinstance(item, FileEdit):
            if not edit_shape_ok(item.path, item.content):
                raise InvalidEdit("编辑项 path/content 形状无效")
            result.append(item)
            continue
        if not isinstance(item, dict):
            raise InvalidEdit(f"无法识别的编辑项：{item!r}")
        if not edit_shape_ok(item.get("path"), item.get("content")) or "content" not in item:
            raise InvalidEdit("编辑项 path/content 形状无效")
        result.append(FileEdit(path=item["path"], content=item["content"]))
    if not result:
        raise InvalidEdit("提案至少需要一项文件编辑")
    return result


def _run_from_gate(gate: Any, command: Sequence[str]) -> RunResult:
    """把 G2 的命令结果还原成统一的测试结果，避免整套 pytest 跑两遍。"""
    first = gate.commands[0] if gate and gate.commands else None
    if first is None:
        return RunResult(
            command=list(command),
            returncode=1,
            timed_out=False,
            limit_reason="",
            duration_seconds=0.0,
            output_tail="G2 未产出命令结果",
        )
    return RunResult(
        command=list(first.command),
        returncode=first.exit_code if first.exit_code is not None else 1,
        timed_out="超时" in first.reason,
        limit_reason="memory" if "内存" in first.reason else ("cpu" if "CPU" in first.reason else ""),
        duration_seconds=first.duration_ms / 1000.0,
        output_tail=first.output_tail,
    )


class SelfModService:
    def __init__(
        self,
        workspace: str | Path,
        *,
        state_dir: str | Path | None = None,
        allow_promote: bool = False,
        default_test_command: str | Sequence[str] | None = None,
        limits: Optional[SelfModResourceLimits] = None,
        max_file_bytes: int = 1024 * 1024,
        max_diff_bytes: int = 4 * 1024 * 1024,
        blocked_prefixes: Optional[Sequence[str]] = None,
        allowed_test_commands: Optional[Iterable[Sequence[str]]] = None,
    ) -> None:
        # Shape judged (c batch): container workspace/state_dir used
        # to crash TypeError with a repr of the caller's dict.
        if not isinstance(workspace, (str, Path)) or not str(workspace):
            raise ValueError("工作区形状无效")
        if state_dir is not None and (
                not isinstance(state_dir, (str, Path)) or not str(state_dir)):
            raise ValueError("状态目录形状无效")
        self.workspace = Path(workspace).resolve()
        self.state_dir = (
            Path(state_dir).resolve()
            if state_dir
            else self.workspace / ".selfmod-state"
        )
        self.state_dir.mkdir(parents=True, exist_ok=True)
        (self.state_dir / "backups").mkdir(parents=True, exist_ok=True)
        self.ledger = SelfModLedger(self.state_dir / "selfmod.db")
        self.allow_promote = true_only(allow_promote)
        if limits is not None and not isinstance(limits, SelfModResourceLimits):
            raise ValueError("limits 形状无效")
        self.limits = limits or SelfModResourceLimits()
        if not limits_ok(self.limits):
            raise ValueError("limits 形状无效")
        judged_file = bounded_positive_int(max_file_bytes)
        judged_diff = bounded_positive_int(max_diff_bytes)
        if judged_file is None or judged_diff is None:
            raise ValueError("文件/补丁上限形状无效")
        self.max_file_bytes = judged_file
        self.max_diff_bytes = judged_diff
        self.policy = PathPolicy(
            self.workspace,
            blocked_prefixes=blocked_prefixes or PathPolicy(self.workspace).blocked_prefixes,
        )
        # Explicit empty allowlist stays empty (c batch): ``or`` used
        # to widen [] back to the default commands.
        self.test_commands = TestCommandPolicy(
            DEFAULT_ALLOWED_TEST_COMMANDS
            if allowed_test_commands is None else allowed_test_commands
        )
        self.default_test_command = (
            self.test_commands.validate(default_test_command)
            if default_test_command
            else None
        )

    def close(self) -> None:
        self.ledger.close()

    # ------------------------------------------------------------------
    # Proposal / diff
    # ------------------------------------------------------------------
    def propose(
        self,
        *,
        title: str,
        rationale: str,
        edits: Iterable[FileEdit | Dict[str, Any]],
        test_command: str | Sequence[str] | None = None,
    ) -> Dict[str, Any]:
        if text_or_none(title, 500) is None or not title.strip():
            raise InvalidEdit("提案标题不能为空")
        title = title.strip()
        if text_or_none(rationale, 10000) is None:
            raise InvalidEdit("提案理由形状无效")
        normalised = _normalise_edits(edits)
        raw_command = (
            command_from(test_command)
            if test_command is not None
            else list(self.default_test_command or [])
        )
        # A patch author must not pick the ruler that measures their own patch.
        command = self.test_commands.validate(raw_command) if raw_command else []
        diff, base_hashes = generate_diff(
            normalised,
            self.policy,
            max_file_bytes=self.max_file_bytes,
            max_diff_bytes=self.max_diff_bytes,
        )
        proposal_id = uuid.uuid4().hex
        proposal = self.ledger.create(
            proposal_id=proposal_id,
            title=title,
            rationale=rationale or "",
            status=ProposalStatus.PENDING.value,
            base_version=_read_project_version(self.workspace),
            diff_text=diff,
            edits=[edit.to_dict() for edit in normalised],
            base_hashes=base_hashes,
            test_command=command or None,
        )
        self.ledger.add_event(
            proposal_id,
            "propose",
            ProposalStatus.PENDING.value,
            {"files": [edit.path for edit in normalised]},
        )
        return proposal

    def get(self, proposal_id: str) -> Dict[str, Any]:
        proposal = self.ledger.get(proposal_id)
        if not proposal:
            raise ProposalNotFound(f"提案不存在：{proposal_id}")
        return proposal

    def list(self, *, limit: int = 50) -> List[Dict[str, Any]]:
        return self.ledger.list(limit=limit)

    def show_diff(self, proposal_id: str) -> str:
        return render(self.get(proposal_id))

    def events(self, proposal_id: str) -> List[Dict[str, Any]]:
        return self.ledger.events(proposal_id)

    # ------------------------------------------------------------------
    # Human confirmation
    # ------------------------------------------------------------------
    def confirm(self, proposal_id: str, *, approver: str, stage: str = "test") -> str:
        if stage not in ("test", "promote"):
            raise ValueError("stage 只能是 test 或 promote")
        if text_or_none(approver, 512) is None:
            raise ConfirmationRequired("确认人不能为空")
        approver = approver.strip()
        if not approver:
            raise ConfirmationRequired("确认人不能为空")
        proposal = self.get(proposal_id)
        status = proposal["status"]
        if stage == "test" and status not in (
            ProposalStatus.PENDING.value,
            ProposalStatus.CONFIRMED.value,
        ):
            raise ConfirmationRequired(f"当前状态 {status} 不允许再确认测试")
        if stage == "promote" and status != ProposalStatus.PASSED.value:
            raise ConfirmationRequired(
                f"当前状态 {status} 尚未通过副本测试，不能确认应用到真实工作区"
            )
        token = secrets.token_urlsafe(32)
        fields: Dict[str, Any] = {
            "token_hash": hashlib.sha256(token.encode("utf-8")).hexdigest(),
            "token_stage": stage,
            "approver": approver,
            "approved_at": _utc_now(),
        }
        if stage == "test":
            fields["status"] = ProposalStatus.CONFIRMED.value
        self.ledger.update(proposal_id, **fields)
        self.ledger.add_event(proposal_id, "confirm", stage, {"approver": approver})
        return token

    def _consume_token(self, proposal_id: str, token: str, stage: str) -> None:
        proposal = self.get(proposal_id)
        stored = proposal.get("token_hash")
        if not stored or not isinstance(token, str) or not token:
            raise ConfirmationRequired("缺少人工确认令牌，拒绝执行")
        digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
        if proposal.get("token_stage") != stage or not secrets.compare_digest(
            digest.encode("utf-8"), str(stored).encode("utf-8")
        ):
            raise ConfirmationRequired("确认令牌无效或已过期，拒绝执行")
        self.ledger.update(
            proposal_id, token_hash=None, token_stage=None
        )

    # ------------------------------------------------------------------
    # Copy + test
    # ------------------------------------------------------------------
    def _verify_base_hashes(self, proposal: Dict[str, Any]) -> None:
        for edit in proposal["edits"]:
            rel = self.policy.normalise(str(edit["path"]))
            current = read_text(self.workspace / rel, max_bytes=self.max_file_bytes)
            expected = proposal["base_hashes"].get(rel)
            if hash_text(current) != expected:
                raise StaleProposal(
                    f"工作区文件在提案后已变更：{rel}；为防止覆盖他人修改，拒绝执行"
                )

    def _copy_workspace(self) -> tuple[Path, Path]:
        temp_root = Path(
            tempfile.mkdtemp(prefix=f"jarvis-selfmod-copy-{os.getpid()}-")
        )
        copy_root = temp_root / "workspace"
        shutil.copytree(
            self.workspace,
            copy_root,
            ignore=shutil.ignore_patterns(*_COPY_IGNORE),
            symlinks=False,
        )
        return temp_root, copy_root

    def run_on_copy(self, proposal_id: str, token: str) -> Dict[str, Any]:
        proposal = self.get(proposal_id)
        if proposal["status"] != ProposalStatus.CONFIRMED.value:
            raise ConfirmationRequired(
                f"当前状态 {proposal['status']} 不允许执行副本测试"
            )
        self._consume_token(proposal_id, token, "test")
        command = proposal.get("test_command")
        if not command:
            reason = "未配置测试命令，无法判定结果；拒绝应用"
            self.ledger.update(
                proposal_id,
                status=ProposalStatus.REJECTED.value,
                reason=reason,
            )
            self.ledger.add_event(proposal_id, "run", "rejected", {"reason": reason})
            raise TestCommandMissing(reason)

        # Re-validated here, not only in ``propose``: a ledger row may predate the
        # allowlist (or be edited by hand), and this is the code path that actually
        # starts a process.
        try:
            command = self.test_commands.validate(command)
        except SelfModError as exc:
            self._reject(proposal_id, f"测试命令被拒绝：{exc}")
            raise

        try:
            self._verify_base_hashes(proposal)
            temp_root, copy_root = self._copy_workspace()
        except (OSError, SelfModError) as exc:
            reason = f"副本准备失败：{exc}"
            self.ledger.update(
                proposal_id,
                status=ProposalStatus.REJECTED.value,
                reason=reason,
            )
            raise

        try:
            # 仓库模式下，门禁（尤其 G2 整套 pytest）会跑很久。先把状态钉成
            # pending_gate：进程若在中途被中断，提案就停在这里，finalize 会拒绝，
            # 不会出现"没跑完却被当成通过"。
            repo_mode = is_repo_workspace(copy_root)
            self.ledger.update(
                proposal_id,
                status=(
                    ProposalStatus.PENDING_GATE.value
                    if repo_mode
                    else ProposalStatus.TESTING.value
                ),
            )
            edits = [FileEdit(path=edit["path"], content=edit["content"]) for edit in proposal["edits"]]
            try:
                apply_edits(copy_root, edits, self.policy)
                # G2 的命令就是整套 pytest；仅在仓库模式下门禁真的会执行它时才复用，
                # 演练工作区（SE-Gate 不适用）仍然单独跑一次提案测试命令。
                if command == [sys.executable, "-m", "pytest"] and repo_mode:
                    gate_report = run_gates(
                        copy_root,
                        edits=edits,
                        diff=proposal["diff"],
                        policy=self.policy,
                        limits=self.limits,
                        stage="copy",
                    )
                    run = _run_from_gate(gate_report.gate("G2"), command)
                else:
                    run = run_isolated(command, cwd=copy_root, limits=self.limits)
                    gate_report = run_gates(
                        copy_root,
                        edits=edits,
                        diff=proposal["diff"],
                        policy=self.policy,
                        limits=self.limits,
                        stage="copy",
                    )
            except SandboxError as exc:
                self._reject(proposal_id, f"测试命令执行失败：{exc}")
                raise
            except Exception as exc:
                self._reject(proposal_id, f"副本应用或测试执行异常：{exc}")
                raise

            failures = gate_report.failures()
            if run.timed_out:
                reason = f"测试超时（>{self.limits.timeout_seconds}秒），进程树已终止"
            elif run.limit_reason == "memory":
                reason = f"测试内存超过上限（{self.limits.memory_mb}MB），进程树已终止"
            elif run.limit_reason == "cpu":
                reason = f"测试 CPU 时间超过上限（{self.limits.cpu_seconds}秒），进程树已终止"
            elif run.returncode != 0:
                reason = f"测试失败（退出码 {run.returncode}）"
            elif gate_report.gate_mode != "repo":
                reason = "副本测试通过；SE-Gate 不适用于该工作区（逐门状态如实记为 skip）"
            elif failures:
                reason = "门禁未通过：" + "、".join(f"{g.id} {g.reason}" for g in failures)
            else:
                reason = "副本测试与 G0–G14 门禁全部通过"

            passed = bool(run.passed) and gate_report.result == "PASS"
            status = ProposalStatus.PASSED.value if passed else ProposalStatus.REJECTED.value
            evidence_doc = build_evidence(
                proposal_id=proposal_id,
                tier="T1",
                stage="copy",
                result="PASS" if passed else "FAIL",
                base_version=proposal.get("base_version"),
                base_hashes=proposal.get("base_hashes"),
                edits=proposal["edits"],
                diff=proposal["diff"],
                diff_stat=diff_stat(proposal["diff"]),
                gate_report=gate_report.to_dict(),
                test={
                    "command": " ".join(run.command),
                    "exit_code": run.returncode,
                    "passed": bool(run.passed),
                    "timed_out": run.timed_out,
                    "duration_seconds": run.duration_seconds,
                    "counts": parse_test_counts(run.output_tail),
                    "output_tail_sha256": hashlib.sha256(
                        (run.output_tail or "").encode("utf-8", "replace")
                    ).hexdigest(),
                },
                approvals={
                    "test": {
                        "approver": proposal.get("approver", ""),
                        "at": proposal.get("approved_at"),
                    }
                },
                approver=proposal.get("approver", ""),
                extra={"verdict": {"passed": passed, "reason": reason}},
            )
            evidence_file = write_evidence(self.state_dir, evidence_doc)

            updated = self.ledger.update(
                proposal_id,
                status=status,
                reason=reason,
                test_summary_json=run.to_dict(),
            )
            self.ledger.add_event(
                proposal_id,
                "run",
                status,
                {"test": run.to_dict(), "gates": gate_report.summary(), "evidence": str(evidence_file)},
            )
            return {
                "proposal": updated,
                "test": run.to_dict(),
                "gates": gate_report.to_dict(),
                "evidence": str(evidence_file),
                "status": status,
                "reason": reason,
                "real_workspace_modified": False,
            }
        finally:
            shutil.rmtree(temp_root, ignore_errors=True)

    def _reject(self, proposal_id: str, reason: str) -> None:
        self.ledger.update(
            proposal_id,
            status=ProposalStatus.REJECTED.value,
            reason=reason,
        )
        self.ledger.add_event(proposal_id, "run", "rejected", {"reason": reason})

    def _approvals(self, proposal_id: str) -> Dict[str, Any]:
        record: Dict[str, Any] = {}
        for event in self.events(proposal_id):
            if event.get("kind") != "confirm":
                continue
            stage = str(event.get("status") or "")
            approver = str((event.get("detail") or {}).get("approver") or "")
            if stage in ("test", "promote") and approver:
                record.setdefault(stage, {"approver": approver, "at": event.get("created_at")})
        return record

    # ------------------------------------------------------------------
    # Promote / rollback (real workspace)
    # ------------------------------------------------------------------
    def finalize(self, proposal_id: str, token: str) -> Dict[str, Any]:
        if not self.allow_promote:
            raise PromotionDisabled(
                "当前为副本验证模式（allow_promote=False），不会修改真实工作区"
            )
        proposal = self.get(proposal_id)
        if proposal["status"] != ProposalStatus.PASSED.value:
            raise ConfirmationRequired(
                f"当前状态 {proposal['status']} 未通过副本测试，拒绝应用真实工作区"
            )
        # 证据件是合入的准入条件：没有证据、字段缺失、哈希不符、或结果不是 PASS，
        # 都拒绝执行（G10 的判定与这里共用同一个校验函数）。
        evidence_doc = read_evidence(self.state_dir, proposal_id)
        check = validate_evidence(evidence_doc)
        if not check["ok"]:
            raise ConfirmationRequired(
                "证据件缺失或不完整，拒绝应用：" + "；".join(check["problems"])
            )
        if evidence_doc.get("result") != "PASS":
            raise ConfirmationRequired("证据件结果为 FAIL（门禁未通过），拒绝应用")
        self._consume_token(proposal_id, token, "promote")
        self._verify_base_hashes(proposal)
        edits = [
            FileEdit(path=edit["path"], content=edit["content"])
            for edit in proposal["edits"]
        ]
        backup_dir = self._backup_for_promotion(proposal_id, edits)
        snapshot_problems = validate_snapshot(backup_dir, edits)
        if snapshot_problems:
            raise SelfModError("回滚点不合格，拒绝应用：" + "；".join(snapshot_problems))
        try:
            apply_edits(self.workspace, edits, self.policy)
        except Exception as exc:
            try:
                self._restore_backup(backup_dir)
            except Exception as restore_exc:
                self.ledger.update(
                    proposal_id,
                    status=ProposalStatus.FAILED.value,
                    reason=f"应用失败：{exc}；回滚也失败：{restore_exc}",
                )
                raise SelfModError(
                    f"应用到真实工作区失败且回滚失败：{exc} / {restore_exc}"
                ) from exc
            self.ledger.update(
                proposal_id,
                status=ProposalStatus.REJECTED.value,
                reason=f"应用失败，已恢复原状：{exc}",
            )
            self.ledger.add_event(proposal_id, "finalize", "rejected", {"reason": str(exc)})
            raise SelfModError(f"应用到真实工作区失败，已恢复原状：{exc}") from exc

        # G12：应用后在真实工作区复跑静态与导入校验；失败立刻回滚。
        post = run_gates(
            self.workspace,
            edits=edits,
            diff=proposal["diff"],
            policy=self.policy,
            limits=self.limits,
            stage="post-apply",
        )
        if post.result != "PASS":
            self._restore_backup(backup_dir)
            reason = "G12 应用后校验未通过，已自动回滚：" + "；".join(
                g.reason for g in post.failures()
            )
            self.ledger.update(
                proposal_id,
                status=ProposalStatus.REJECTED.value,
                reason=reason,
            )
            self.ledger.add_event(proposal_id, "finalize", "rejected", {"reason": reason})
            raise SelfModError(reason)

        final_doc = build_evidence(
            proposal_id=proposal_id,
            tier=(evidence_doc.get("tier")
                  if isinstance(evidence_doc.get("tier"), str)
                  and evidence_doc["tier"].strip()
                  and len(evidence_doc["tier"]) <= 50 else "T1"),
            stage="finalize",
            result="PASS",
            base_version=evidence_doc.get("base_version"),
            base_hashes=evidence_doc.get("base_hashes"),
            edits=proposal["edits"],
            diff=proposal["diff"],
            diff_stat=evidence_doc.get("diff_stat") or diff_stat(proposal["diff"]),
            gate_report={
                "gates": evidence_doc.get("gates", []),
                "summary": evidence_doc.get("gate_summary", {}),
                "gate_mode": evidence_doc.get("gate_mode", "repo"),
            },
            test=evidence_doc.get("test", {}),
            approvals=self._approvals(proposal_id),
            approver=proposal.get("approver", ""),
            snapshot={
                "backup_dir": str(backup_dir),
                "entries": [e["path"] for e in proposal["edits"]],
            },
            extra={
                "verdict": {"passed": True, "reason": "已应用并在真实工作区通过 G12"},
                "post_apply": post.to_dict(),
                "applied_at": _utc_now(),
            },
        )
        write_evidence(self.state_dir, final_doc)

        updated = self.ledger.update(
            proposal_id,
            status=ProposalStatus.APPLIED.value,
            applied_at=_utc_now(),
            backup_dir=str(backup_dir),
            reason="已应用到真实工作区（带可回滚备份）",
        )
        self.ledger.add_event(
            proposal_id, "finalize", ProposalStatus.APPLIED.value, {"backup_dir": str(backup_dir)}
        )
        return updated

    def rollback(self, proposal_id: str) -> Dict[str, Any]:
        proposal = self.get(proposal_id)
        if proposal["status"] != ProposalStatus.APPLIED.value:
            raise SelfModError(f"当前状态 {proposal['status']} 没有可回滚的应用")
        backup_dir = proposal.get("backup_dir")
        if not isinstance(backup_dir, str) or not backup_dir:
            raise SelfModError("提案没有备份记录，无法回滚")
        self._restore_backup(Path(backup_dir), proposal_id=proposal_id)
        doc = read_evidence(self.state_dir, proposal_id)
        if doc is not None:
            doc.pop("content_sha256", None)
            doc["result"] = "FAIL"
            doc["rollback"] = {
                "at": _utc_now(),
                "backup_dir": backup_dir,
                "command": doc.get("rollback_command"),
            }
            doc["content_sha256"] = content_digest(doc)
            write_evidence(self.state_dir, doc)
        updated = self.ledger.update(
            proposal_id,
            status=ProposalStatus.ROLLED_BACK.value,
            rolled_back_at=_utc_now(),
            reason="已回滚到应用前状态",
        )
        self.ledger.add_event(proposal_id, "rollback", ProposalStatus.ROLLED_BACK.value)
        return updated

    def _backup_for_promotion(self, proposal_id: str, edits: Sequence[FileEdit]) -> Path:
        backup_dir = self.state_dir / "backups" / f"{proposal_id}-{uuid.uuid4().hex[:8]}"
        backup_dir.mkdir(parents=True, exist_ok=False)
        entries: List[Dict[str, Any]] = []
        for edit in edits:
            rel = self.policy.normalise(edit.path)
            source = self.workspace / rel
            if source.is_symlink():
                raise SelfModError(f"目标是符号链接，拒绝备份：{rel}")
            existed = source.is_file()
            if existed:
                if source.stat().st_size > self.max_file_bytes:
                    raise SelfModError(f"目标过大，拒绝备份：{rel}")
                with source.open("rb") as handle:
                    payload = handle.read(self.max_file_bytes + 1)
                if len(payload) > self.max_file_bytes:
                    raise SelfModError(f"目标过大，拒绝备份：{rel}")
                target = backup_dir / "files" / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                atomic_write_bytes(target, payload)
                digest = hashlib.sha256(payload).hexdigest()
            else:
                digest = None
            entries.append(
                {"path": rel, "existed": existed, "sha256": digest}
            )
        manifest = {
            "schema": _BACKUP_SCHEMA,
            "proposal_id": proposal_id,
            "created_at": _utc_now(),
            "entries": entries,
        }
        atomic_write_bytes(
            backup_dir / "backup.json",
            json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"),
        )
        return backup_dir

    def _restore_backup(self, backup_dir: Path,
                        proposal_id: Optional[str] = None) -> None:
        # Containment (c batch): a stored backup_dir pointing outside
        # <state_dir>/backups let a crafted manifest write/delete
        # workspace files on rollback. Backups are only ever created
        # under state_dir/backups, so anything else refuses.
        if not isinstance(backup_dir, (str, Path)) or not str(backup_dir):
            raise SelfModError("自改备份目录形状无效")
        backup_dir = Path(backup_dir).resolve()
        backups_root = (self.state_dir / "backups").resolve()
        if backup_dir != backups_root and backups_root not in backup_dir.parents:
            raise SelfModError("自改备份目录不在状态目录内，拒绝恢复")
        manifest_path = backup_dir / "backup.json"
        try:
            manifest = load_json_file(manifest_path)
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise SelfModError(f"自改备份无法读取：{exc}") from exc
        if not isinstance(manifest, dict) or manifest.get("schema") != _BACKUP_SCHEMA:
            raise SelfModError("自改备份 schema 不匹配")
        if proposal_id is not None and manifest.get("proposal_id") != proposal_id:
            raise SelfModError("自改备份与提案不匹配，拒绝恢复")
        entries = backup_entries_or_none(manifest)
        if entries is None:
            raise SelfModError("自改备份 entries 形状无效")
        for entry in entries:
            rel = self.policy.normalise(entry["path"])
            target = self.workspace / rel
            if target.is_symlink():
                raise SelfModError(f"目标是符号链接，拒绝恢复：{rel}")
            if entry.get("existed"):
                source = backup_dir / "files" / rel
                files_root = (backup_dir / "files").resolve()
                if source.is_symlink() or not source.is_file() or (
                        files_root not in source.resolve().parents
                        and source.resolve() != files_root):
                    raise SelfModError(f"自改备份缺少文件：{rel}")
                if source.stat().st_size > self.max_file_bytes:
                    raise SelfModError(f"自改备份文件过大：{rel}")
                with source.open("rb") as handle:
                    payload = handle.read(self.max_file_bytes + 1)
                if len(payload) > self.max_file_bytes:
                    raise SelfModError(f"自改备份文件过大：{rel}")
                expected = entry.get("sha256")
                if expected and hashlib.sha256(payload).hexdigest() != expected:
                    raise SelfModError(f"自改备份哈希不符：{rel}")
                target.parent.mkdir(parents=True, exist_ok=True)
                atomic_write_bytes(target, payload)
            else:
                target.unlink(missing_ok=True)
