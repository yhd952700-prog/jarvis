"""审计回放：冷启动只读审计事件流，重建一次自动化会话的执行轨迹。

设计约束：

* **不依赖进程内缓存**：重建所需的全部信息都来自 ``AUTOMATION_ACTION`` 审计
  事件；调用方可以拿一个新的 :class:`AuditStore` 指向同一个库文件来复核。
* **不伪造明文**：审计只保存目标/文本的哈希摘要，所以回放给出的是摘要而非
  原文；"对什么"以 ``target`` 作用域 + ``target_ref_sha256`` 呈现。
* **完整性不隐瞒**：哈希链校验失败时照常重建，但 ``chain_verified=False`` 并
  写明原因，绝不把"验不了"当成"没问题"。
"""

from __future__ import annotations
from src.common.replay_value import (
    clean_count_or_zero, clean_label, clean_replay_params,
    clean_timestamp, identity_or_none, judged_limit_or_none,
    judged_result, judged_reversibility, judged_sha256,
    judged_str_tuple, judged_warnings, verdict_flag,
)
from src.common.hash_chain import sha256_text as _sha256_text

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from ..kernels.audit import AuditEventType, AuditStore
from .contracts import CONSECUTIVE_FAILURE_LIMIT


def _digest_sha256(value: Any) -> Optional[str]:
    return judged_sha256(value)


def _details(event: Any) -> Dict[str, Any]:
    if not isinstance(event, dict):
        return {}
    details = event.get("details")
    return details if isinstance(details, dict) else {}


@dataclass(frozen=True)
class ReplayStep:
    """一个步骤的重建结果。"""

    step_no: int
    action: str
    target: str
    target_ref_sha256: Optional[str]
    expected_focus_sha256: Optional[str]
    action_fingerprint: str
    reversibility: Optional[str]
    params: Dict[str, Any]
    stages: Tuple[str, ...]
    outcomes: Tuple[str, ...]
    errors: Tuple[str, ...]
    result: str
    first_seen_at: float
    last_seen_at: float

    def __post_init__(self) -> None:
        # Direct construction meets the same judgement as the
        # rebuild path (replay-check 20261226).
        object.__setattr__(
            self, "step_no", clean_count_or_zero(self.step_no))
        object.__setattr__(
            self, "action", clean_label(self.action, 160))
        object.__setattr__(
            self, "target", clean_label(self.target, 64))
        object.__setattr__(
            self, "target_ref_sha256",
            judged_sha256(self.target_ref_sha256))
        object.__setattr__(
            self, "expected_focus_sha256",
            judged_sha256(self.expected_focus_sha256))
        object.__setattr__(
            self, "action_fingerprint",
            clean_label(self.action_fingerprint))
        object.__setattr__(
            self, "reversibility",
            judged_reversibility(self.reversibility))
        object.__setattr__(
            self, "params", clean_replay_params(self.params))
        object.__setattr__(
            self, "stages", judged_str_tuple(self.stages))
        object.__setattr__(
            self, "outcomes", judged_str_tuple(self.outcomes))
        object.__setattr__(
            self, "errors", tuple(
                sha for sha in (
                    judged_sha256(e) for e in (
                        self.errors if isinstance(
                            self.errors, (list, tuple)) else ()))
                if sha))
        object.__setattr__(
            self, "result", judged_result(self.result))
        object.__setattr__(
            self, "first_seen_at",
            clean_timestamp(self.first_seen_at))
        object.__setattr__(
            self, "last_seen_at",
            clean_timestamp(self.last_seen_at))

    def to_dict(self) -> Dict[str, Any]:
        # Mutated garbage cleaned on read too.
        return {
            "step_no": clean_count_or_zero(self.step_no),
            "action": clean_label(self.action, 160),
            "target": clean_label(self.target, 64),
            "target_ref_sha256": judged_sha256(
                self.target_ref_sha256),
            "expected_focus_sha256": judged_sha256(
                self.expected_focus_sha256),
            "action_fingerprint": clean_label(
                self.action_fingerprint),
            "reversibility": judged_reversibility(
                self.reversibility),
            "params": clean_replay_params(self.params),
            "stages": list(judged_str_tuple(self.stages)),
            "outcomes": list(judged_str_tuple(self.outcomes)),
            "errors": [sha for sha in (
                judged_sha256(e) for e in (
                    self.errors if isinstance(
                        self.errors, (list, tuple)) else ()))
                       if sha],
            "result": judged_result(self.result),
            "first_seen_at": clean_timestamp(self.first_seen_at),
            "last_seen_at": clean_timestamp(self.last_seen_at),
        }


@dataclass
class SessionReplay:
    """一次会话的完整回放。"""

    principal: str
    session_id: str
    session_sha256: str
    chain_verified: bool
    events: int
    truncated: bool
    steps: List[ReplayStep] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    first_seen_at: Optional[float] = None
    last_seen_at: Optional[float] = None

    def __post_init__(self) -> None:
        self.principal = identity_or_none(self.principal) or ""
        self.session_id = identity_or_none(self.session_id) or ""
        self.session_sha256 = (
            judged_sha256(self.session_sha256)
            or _sha256_text(self.session_id))
        self.chain_verified = verdict_flag(self.chain_verified)
        self.events = clean_count_or_zero(self.events)
        self.truncated = verdict_flag(self.truncated)
        self.steps = [
            step for step in (
                self.steps if isinstance(
                    self.steps, (list, tuple)) else ())
            if isinstance(step, ReplayStep)]
        self.warnings = judged_warnings(self.warnings)
        self.first_seen_at = (
            clean_timestamp(self.first_seen_at)
            if self.first_seen_at is not None
            and clean_timestamp(self.first_seen_at) > 0 else None)
        self.last_seen_at = (
            clean_timestamp(self.last_seen_at)
            if self.last_seen_at is not None
            and clean_timestamp(self.last_seen_at) > 0 else None)

    def _clean_steps(self) -> List[ReplayStep]:
        return [step for step in (
            self.steps if isinstance(
                self.steps, (list, tuple)) else ())
                if isinstance(step, ReplayStep)]

    def _outcomes(self) -> List[str]:
        return [
            judged_result(step.result)
            for step in self._clean_steps()
            if judged_result(step.result) in (
                "executed", "failed", "rolled_back")
        ]

    def derive_state(self) -> Dict[str, Any]:
        """从步骤轨迹推导会话级状态（失败计数 / 是否熔断 / 回滚情况）。"""

        consecutive = 0
        max_consecutive = 0
        for result in self._outcomes():
            if result == "failed":
                consecutive += 1
                max_consecutive = max(max_consecutive, consecutive)
            elif result == "executed":
                consecutive = 0
        steps = self._clean_steps()
        results = [judged_result(step.result) for step in steps]
        return {
            "steps": len(steps),
            "executed": results.count("executed"),
            "failed": results.count("failed"),
            "rejected": results.count("rejected"),
            "pending": results.count("pending"),
            "rolled_back": results.count("rolled_back"),
            "rollback_failed": results.count("rollback_failed"),
            "max_consecutive_failures": max_consecutive,
            "frozen": max_consecutive >= CONSECUTIVE_FAILURE_LIMIT,
        }

    def to_dict(self) -> Dict[str, Any]:
        session_id = identity_or_none(self.session_id) or ""
        return {
            "principal": identity_or_none(self.principal) or "",
            "session_id": session_id,
            "session_sha256": (
                judged_sha256(self.session_sha256)
                or _sha256_text(session_id)),
            "chain_verified": verdict_flag(self.chain_verified),
            "events": clean_count_or_zero(self.events),
            "truncated": verdict_flag(self.truncated),
            "first_seen_at": (
                clean_timestamp(self.first_seen_at)
                if self.first_seen_at is not None
                and clean_timestamp(self.first_seen_at) > 0
                else None),
            "last_seen_at": (
                clean_timestamp(self.last_seen_at)
                if self.last_seen_at is not None
                and clean_timestamp(self.last_seen_at) > 0
                else None),
            "state": self.derive_state(),
            "steps": [step.to_dict()
                      for step in self._clean_steps()],
            "warnings": judged_warnings(self.warnings),
        }


class AuditReplay:
    """从审计库重建会话；默认自己开一个只读用途的 store 实例。"""

    def __init__(self, store: Optional[AuditStore] = None, *, db_path: Optional[str] = None):
        if store is None and db_path is None:
            raise ValueError("AuditReplay requires either store or db_path")
        self._store = store or AuditStore(db_path=str(db_path))
        self._owns_store = store is None
        if self._owns_store:
            self._store.initialize()

    def rebuild(
        self,
        *,
        principal: str,
        session_id: str,
        limit: Optional[int] = None,
    ) -> SessionReplay:
        session_id = identity_or_none(session_id) or ""
        principal = identity_or_none(principal) or ""
        session_sha = _sha256_text(session_id)
        verified, _total = self._store.verify_integrity()

        events = self._store.query_events(
            principal_id=principal,
            event_type=AuditEventType.AUTOMATION_ACTION,
            limit=judged_limit_or_none(limit),
        )
        events = events if isinstance(events, list) else []
        matching = [
            event
            for event in events
            if isinstance(_details(event).get("session"), dict)
            and _details(event)["session"].get("sha256") == session_sha
        ]
        total_matching = self._store.count_events(
            principal_id=principal,
            event_type=AuditEventType.AUTOMATION_ACTION,
        )
        truncated = clean_count_or_zero(total_matching) > len(events)

        replay = SessionReplay(
            principal=principal,
            session_id=session_id,
            session_sha256=session_sha,
            chain_verified=verdict_flag(verified),
            events=len(matching),
            truncated=truncated,
        )
        if not verdict_flag(verified):
            replay.warnings.append("audit_hash_chain_verification_failed")
        if truncated:
            replay.warnings.append("audit_query_truncated")

        step_events: Dict[int, List[Dict[str, Any]]] = {}
        for event in matching:
            details = _details(event)
            step_no = clean_count_or_zero(details.get("step_no"))
            step_events.setdefault(step_no, []).append(event)
            timestamp = clean_timestamp(event.get("timestamp"))
            replay.first_seen_at = (
                timestamp
                if replay.first_seen_at is None
                else min(replay.first_seen_at, timestamp)
            )
            replay.last_seen_at = (
                timestamp
                if replay.last_seen_at is None
                else max(replay.last_seen_at, timestamp)
            )

        for step_no in sorted(step_events):
            replay.steps.append(_build_step(step_no, step_events[step_no]))
        return replay


def _build_step(step_no: int, events: List[Dict[str, Any]]) -> ReplayStep:
    details = _details(events[0])
    stages: List[str] = []
    outcomes: List[str] = []
    errors: List[str] = []
    for event in events:
        stage = clean_label(_details(event).get("stage"), 64)
        stages.append(stage)
        outcomes.append(clean_label(event.get("outcome"), 64) if isinstance(event, dict) else "")
        error = _digest_sha256(_details(event).get("error"))
        if error:
            errors.append(error)

    result = "pending"
    if any(stage == "intent" and outcome == "deny" for stage, outcome in zip(stages, outcomes)):
        result = "rejected"
    elif "result" in stages:
        result_index = stages.index("result")
        result = "executed" if outcomes[result_index] == "allow" else "failed"
    if "rollback_result" in stages:
        rollback_index = stages.index("rollback_result")
        result = (
            "rolled_back"
            if outcomes[rollback_index] == "allow"
            else "rollback_failed"
        )

    timestamps = [clean_timestamp(event.get("timestamp")) if isinstance(event, dict) else 0.0 for event in events]
    return ReplayStep(
        step_no=step_no,
        action=clean_label(details.get("action"), 160),
        target=clean_label(details.get("target"), 64),
        target_ref_sha256=_digest_sha256(details.get("target_ref")),
        expected_focus_sha256=_digest_sha256(details.get("expected_focus")),
        action_fingerprint=clean_label(details.get("action_fingerprint")),
        reversibility=(details.get("reversibility") if details.get("reversibility") in ("reversible", "irreversible") else None),
        params=clean_replay_params(details.get("params")),
        stages=tuple(stages),
        outcomes=tuple(outcomes),
        errors=tuple(errors),
        result=result,
        first_seen_at=min(timestamps),
        last_seen_at=max(timestamps),
    )
