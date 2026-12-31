"""
Evolution engine for Jarvis AI OS (MASTER-SPEC 80).

§80 EVOLUTION ENGINE lifecycle:

    Observe -> Measure -> Detect Bottleneck -> Generate Improvement Proposal ->
    EvolutionExperiment -> Benchmark -> Approve -> Deploy -> Monitor

This module implements the *controlled* half of that loop: a self-improvement
proposal is turned into an EvolutionExperiment that can only reach production (APPLIED)
through a guarded, audited pipeline.

HARD GUARD (MASTER-SPEC 80): NO "Production Self-modification Without
Evaluation". A change may only be deployed when ALL of the following hold:

    1. it has been benchmarked against a real baseline metric, AND
    2. the observed metric shows a real improvement (observed > baseline), AND
    3. a human/authority has explicitly approved it.

If any one of those three is missing, deploy() returns False and the production
state is untouched. This is the core safeguard - the engine can never modify
itself in production purely on its own initiative.

State machine:

    PROPOSED --benchmark()--> RUNNING --approve()--> APPROVED
                                                  |
                                              deploy()--> APPLIED --monitor()--> APPLIED
                                                                   |
                                                              rollback()--> ROLLED_BACK

    Any non-terminal state (PROPOSED / RUNNING / APPROVED) may be reject()'ed
    to REJECTED. rollback() is only valid from APPLIED.

Every transition is recorded as an immutable audit event in
EvolutionExperiment.history. history() returns the full trail.

NO FAKE AI: benchmark/monitor arithmetic is real; improvement is a real
subtraction; deploy permissions are real and enforced, never simulated.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional

from .observability import observe
from .audit import audited
from ..common.rate_judgement import judge_rate
from src.common.replay_value import (
    identity_or_none, judged_history, judged_metric_or_none,
)
from src.common import evolution_value as xv
from src.common import experiment_value as ev


class ExperimentStatus(Enum):
    """Lifecycle state of an evolution experiment (MASTER-SPEC 80)."""

    PROPOSED = "PROPOSED"
    APPROVED = "APPROVED"
    RUNNING = "RUNNING"
    APPLIED = "APPLIED"
    ROLLED_BACK = "ROLLED_BACK"
    REJECTED = "REJECTED"


class EvolutionRiskTier(Enum):
    """Hughes approval tiers for self-modification (2026-12-19).

    LOW: preference/memory adaptation - may auto-approve once benchmarked
    and improved. MEDIUM: skill/workflow changes - need a named approver
    distinct from the proposer, after a passing benchmark. HIGH: core code,
    security/permissions, data deletion, money, external operations and
    production upgrades - need explicit owner approval on top of benchmark.
    """

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


_CATEGORY_TIER = {
    "preference": EvolutionRiskTier.LOW,
    "memory": EvolutionRiskTier.LOW,
    "skill": EvolutionRiskTier.MEDIUM,
    "workflow": EvolutionRiskTier.MEDIUM,
    "core_code": EvolutionRiskTier.HIGH,
    "security": EvolutionRiskTier.HIGH,
    "data_delete": EvolutionRiskTier.HIGH,
    "money": EvolutionRiskTier.HIGH,
    "external": EvolutionRiskTier.HIGH,
    "production_upgrade": EvolutionRiskTier.HIGH,
}


def tier_for_category(category: str) -> EvolutionRiskTier:
    """Unknown categories fail closed to HIGH (never silently low-risk)."""
    label = ev.category_text(category)
    return _CATEGORY_TIER.get(label, EvolutionRiskTier.HIGH)


# States from which an experiment can still be terminated by rejection.
_REJECTABLE = {
    ExperimentStatus.PROPOSED,
    ExperimentStatus.RUNNING,
    ExperimentStatus.APPROVED,
}
# Terminal states that cannot be re-entered or further transitioned.
_TERMINAL = {
    ExperimentStatus.APPLIED,
    ExperimentStatus.ROLLED_BACK,
    ExperimentStatus.REJECTED,
}


@dataclass
class EvolutionExperiment:
    """A single self-improvement proposal tracked by the EvolutionEngine.

    Attributes:
        id: unique experiment id (exp-<hex>).
        description: human-readable description of the proposed improvement.
        status: current lifecycle state.
        baseline_metric: the measured baseline before the change.
        observed_metric: the measured metric after benchmark runs (None until then).
        proposed_change: the concrete change that is proposed.
        history: append-only audit trail of events.
        created_at: unix timestamp of creation.
        approver: who approved (None until approved).
    """

    id: str
    description: str
    status: ExperimentStatus
    baseline_metric: float
    proposed_change: str
    observed_metric: Optional[float] = None
    approver: Optional[str] = None
    #: 计数基准的统计判定（rate_judgement 唯一权威）；有判定只认判定，
    #: 裸 observed>baseline 不再单独放行（小样本噪声不算改进）。
    judgement: Optional[Dict[str, object]] = None
    category: str = "skill"
    proposer: Optional[str] = None
    owner_approved: bool = False
    #: 高风险 deploy 发布门待办（workflow_approvals kind=evolution_deploy）：
    #: pending 时绝不应用，owner 在审批面批准后才真应用（分片 B）。
    deploy_gate_approval_id: Optional[str] = None
    deploy_gate_status: str = ""  # "" | pending | approved | rejected
    #: 沙盒演练结果（selfmod.sandbox.run_isolated 唯一隔离面）；
    #: medium/high deploy 须演练通过，low 偏好类豁免（分级不变）。
    rehearsal: Optional[Dict[str, object]] = None

    @property
    def tier(self) -> EvolutionRiskTier:
        return tier_for_category(self.category)
    history: List[Dict[str, object]] = field(default_factory=list)
    created_at: float = field(default_factory=time.time)

    def __post_init__(self):
        self.id = ev.identity_or_raise(self.id, "experiment id")
        self.description = ev.text(self.description)
        self.status = ev.status_or_raise(self.status, ExperimentStatus)
        self.baseline_metric = ev.metric_or_raise(
            self.baseline_metric, "baseline_metric")
        self.proposed_change = ev.text(self.proposed_change)
        self.observed_metric = ev.observed_or_none(self.observed_metric)
        self.approver = ev.identity_or_none(self.approver)
        self.judgement = ev.judgement_or_none(self.judgement)
        self.category = ev.category_text(self.category)
        self.proposer = ev.identity_or_none(self.proposer)
        self.owner_approved = ev.true_only(self.owner_approved)
        self.deploy_gate_approval_id = ev.identity_or_none(
            self.deploy_gate_approval_id)
        self.deploy_gate_status = ev.gate_status(self.deploy_gate_status)
        self.rehearsal = ev.rehearsal_or_none(self.rehearsal)
        self.history = ev.history_rows(self.history)
        self.created_at = ev.timestamp_or_now(self.created_at)

    # --- derived guards --------------------------------------------------------
    def is_benchmarked(self) -> bool:
        """True once a real observed metric has been recorded."""
        return ev.observed_or_none(self.observed_metric) is not None

    def is_improved(self) -> bool:
        """True only on real improvement.

        计数基准（judgement 在位）：只认统计判定 verdict == improved，
        样本不足/不显著一律 False。标量基准（旧路径）：严格大于基线。
        """
        observed = ev.observed_or_none(self.observed_metric)
        baseline = ev.observed_or_none(self.baseline_metric)
        if observed is None or baseline is None:
            return False
        judgement = ev.judgement_or_none(self.judgement)
        if judgement is not None:
            return judgement.get("verdict") == "improved"
        return observed > baseline

    def improvement(self) -> Optional[float]:
        """observed - baseline, or None if not yet benchmarked."""
        observed = ev.observed_or_none(self.observed_metric)
        baseline = ev.observed_or_none(self.baseline_metric)
        if observed is None or baseline is None:
            return None
        return observed - baseline


class EvolutionEngine:
    """§80 Evolution Engine - guarded, audited self-improvement pipeline."""

    def __init__(self, store_path: Optional[str] = None,
                 deploy_gate_creator=None,
                 golden_status_provider=None) -> None:
        self._experiments: Dict[str, EvolutionExperiment] = {}
        self._store_path = xv.store_path_or_none(store_path)
        #: 高风险 deploy 待办建单口（gateway 注入 workflow_approvals
        #: 建卡）；未注入时高风险 deploy fail-closed，绝不直改生产。
        self._deploy_gate_creator = deploy_gate_creator
        # 黄金回归门状态注入点（测试用）；生产 None=走 golden_gate 适配层
        # 调分片 A 的 golden_regression 契约函数，判定不另造。
        self._golden_status_provider = golden_status_provider
        if self._store_path:
            self._load()

    # --- persistence (sole store; atomic write via common面) -------------
    def _load(self) -> None:
        try:
            fd = os.open(self._store_path,
                         os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
            with os.fdopen(fd, "rb") as fh:
                raw = fh.read(16 * 1024 * 1024 + 1)
        except OSError:
            return
        if len(raw) > 16 * 1024 * 1024:
            return
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            return
        # Duplicate keys never last-wins a fake APPLIED row;
        # legacy NaN/Infinity values are judged per row.
        rows = xv.store_rows(text)
        for row in rows[:10000]:
            if type(row) is not dict:
                continue
            try:
                exp = EvolutionExperiment(
                    id=row["id"], description=row["description"],
                    status=row["status"],
                    baseline_metric=row["baseline_metric"],
                    proposed_change=row["proposed_change"],
                    observed_metric=row.get("observed_metric"),
                    approver=row.get("approver"),
                    category=row.get("category", "skill"),
                    proposer=row.get("proposer"),
                    owner_approved=row.get("owner_approved"),
                    deploy_gate_approval_id=row.get("deploy_gate_approval_id"),
                    deploy_gate_status=row.get("deploy_gate_status"),
                    rehearsal=row.get("rehearsal"),
                    judgement=row.get("judgement"),
                    history=row.get("history"),
                    created_at=row.get("created_at"),
                )
            except (KeyError, ValueError, TypeError):
                continue
            # Duplicate stored ids never overwrite the original row
            # (a later fake APPLIED row must not replace PROPOSED).
            self._experiments.setdefault(exp.id, exp)

    def _save(self) -> None:
        if not self._store_path:
            return
        from ..common.atomic_write import atomic_write_text

        rows = [{
            "id": ev.identity_or_none(e.id) or "",
            "description": ev.text(e.description),
            "status": xv.status_text(e.status, ExperimentStatus),
            "baseline_metric": ev.observed_or_none(e.baseline_metric) or 0.0,
            "proposed_change": ev.text(e.proposed_change),
            "observed_metric": ev.observed_or_none(e.observed_metric),
            "approver": ev.identity_or_none(e.approver),
            "category": ev.category_text(e.category),
            "proposer": ev.identity_or_none(e.proposer),
            "owner_approved": ev.true_only(e.owner_approved),
            "judgement": ev.judgement_or_none(e.judgement),
            "deploy_gate_approval_id": ev.identity_or_none(e.deploy_gate_approval_id),
            "deploy_gate_status": ev.gate_status(e.deploy_gate_status),
            "rehearsal": ev.rehearsal_or_none(e.rehearsal),
            "history": ev.history_rows(e.history),
            "created_at": ev.timestamp_or_now(e.created_at),
        } for e in self._experiments.values()
            if type(e) is EvolutionExperiment]
        parent = os.path.dirname(self._store_path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        atomic_write_text(self._store_path, json.dumps(rows, ensure_ascii=False))

    def list_experiments(self) -> List[Dict[str, object]]:
        """Count/summary surface for API + frontend (no proposed_change body)."""
        return [{
            "id": ev.identity_or_none(e.id) or "",
            "description": ev.text(e.description),
            "status": xv.status_text(e.status, ExperimentStatus),
            "category": ev.category_text(e.category),
            "tier": e.tier.value,
            "baseline_metric": ev.observed_or_none(e.baseline_metric),
            "observed_metric": ev.observed_or_none(e.observed_metric),
            "improvement": e.improvement(),
            "approver": ev.identity_or_none(e.approver),
            "owner_approved": ev.true_only(e.owner_approved),
            "created_at": ev.timestamp_or_now(e.created_at),
            "deploy_gate_approval_id": ev.identity_or_none(
                e.deploy_gate_approval_id),
            "deploy_gate_status": ev.gate_status(e.deploy_gate_status),
            "rehearsed": ev.rehearsal_passed(e.rehearsal),
            "replay_ok": self.replay(e.id)["ok"],
        } for e in sorted(
            (e for e in self._experiments.values()
             if type(e) is EvolutionExperiment),
            key=lambda x: ev.timestamp_or_now(x.created_at))]

    # --- audit helper ---------------------------------------------------------
    @staticmethod
    def _event(event: str, **details: object) -> Dict[str, object]:
        rec: Dict[str, object] = {"ts": time.time(), "event": event}
        rec.update(details)
        return rec

    @staticmethod
    def _chain_hash(prev_hash: str, rec: Dict[str, object]) -> str:
        from ..common.json_codec import dumps_json

        body = {k: v for k, v in rec.items() if k != "hash"}
        return hashlib.sha256(
            (prev_hash + dumps_json(body)).encode("utf-8")).hexdigest()

    def _record(self, exp: EvolutionExperiment, event: str, **details: object) -> None:
        if type(exp.history) is not list:
            exp.history = ev.history_rows(exp.history)
        rec = self._event(ev.text(event) or "event",
                          **xv.record_details(details))
        rec["seq"] = len(exp.history)
        prev = exp.history[-1].get("hash", "") if exp.history \
            and type(exp.history[-1]) is dict else ""
        rec["prev_hash"] = prev if type(prev) is str else ""
        rec["hash"] = self._chain_hash(str(rec["prev_hash"]), rec)
        exp.history.append(rec)
        self._save()

    def replay(self, experiment_id: str) -> Dict[str, object]:
        """决策回放：验哈希链并折叠事件重建状态，与账本比对。

        任一事件被篡改/删除/重排，链断裂 ok=False。旧账本无链
        事件（hash 缺失）如实标 legacy，不冒充已验证。
        """
        exp = self._get(experiment_id)
        state: Dict[str, object] = {"status": None, "approver": None,
                                    "owner_approved": False,
                                    "observed_metric": None,
                                    "rehearsed": False}
        prev = ""
        history = judged_history(exp.history)
        for i, rec in enumerate(history):
            if not isinstance(rec, dict) or "hash" not in rec:
                return {"id": exp.id, "ok": False, "legacy": True,
                        "events": len(history), "state": state}
            if rec.get("seq") != i or rec.get("prev_hash") != prev:
                return {"id": exp.id, "ok": False, "legacy": False,
                        "broken_at": i, "events": len(history),
                        "state": state}
            if self._chain_hash(prev, rec) != rec["hash"]:
                return {"id": exp.id, "ok": False, "legacy": False,
                        "broken_at": i, "events": len(history),
                        "state": state}
            prev = str(rec["hash"])
            event_name = rec.get("event")
            if event_name == "proposed":
                state["status"] = "PROPOSED"
            elif event_name in ("benchmarked", "benchmarked_counts"):
                state["status"] = "RUNNING"
                if "observed_metric" in rec:
                    state["observed_metric"] = judged_metric_or_none(
                        rec["observed_metric"])
            elif event_name == "rehearsed":
                state["rehearsed"] = rec.get("passed") is True
            elif event_name == "approved":
                state["status"] = "APPROVED"
                state["approver"] = identity_or_none(
                    rec.get("approver"))
            elif event_name == "deployed":
                state["status"] = "APPLIED"
            elif event_name == "rolled_back":
                state["status"] = "ROLLED_BACK"
            elif event_name == "rejected":
                state["status"] = "REJECTED"
        ok = (state["status"] == xv.status_text(exp.status, ExperimentStatus)
              and state["approver"] == identity_or_none(exp.approver)
              and (state["status"] not in ("APPROVED", "APPLIED")
                   or state["approver"] is not None)
              and state["rehearsed"] == ev.rehearsal_passed(exp.rehearsal))
        return {"id": exp.id, "ok": ok, "legacy": False,
                "events": len(history), "state": state,
                "head_hash": prev}

    def rehearse(self, experiment_id: str, command, cwd: str,
                 timeout_seconds: float = 120.0) -> Dict[str, object]:
        """沙盒演练：委托 selfmod.sandbox.run_isolated 唯一隔离面。

        改自己前先在隔离进程试；结果入账本，medium/high deploy
        须最近一次演练通过。命令不经 shell（command_from）。
        """
        from ..selfmod.models import SelfModResourceLimits
        from ..selfmod.sandbox import command_from, run_isolated

        exp = self._get(experiment_id)
        if xv.status_or_none(exp.status, ExperimentStatus) in _TERMINAL \
                or xv.status_or_none(exp.status, ExperimentStatus) is None:
            raise ValueError("cannot rehearse a terminal experiment")
        cwd_text = ev.text_or_raise(cwd, "cwd")
        timeout = xv.timeout_body(timeout_seconds)
        argv = command_from(command)
        result = run_isolated(
            argv, cwd=cwd_text,
            limits=SelfModResourceLimits(timeout_seconds=timeout))
        passed = result.passed is True
        exp.rehearsal = {
            "passed": passed, "returncode": result.returncode,
            "timed_out": result.timed_out,
            "limit_reason": result.limit_reason,
            "duration_seconds": result.duration_seconds,
            "command": argv, "ts": time.time(),
        }
        self._record(exp, "rehearsed", passed=passed,
                     returncode=result.returncode,
                     timed_out=result.timed_out, command=argv)
        return {"experiment_id": exp.id, "passed": passed,
                "returncode": result.returncode,
                "timed_out": result.timed_out,
                "duration_seconds": result.duration_seconds}

    # --- lifecycle ------------------------------------------------------------
    @observe("evolution.propose")
    @audited("p19.evolution.propose", module="src.ai.evolution")
    def propose(
        self, description: str, baseline_metric: float, proposed_change: str,
        category: str = "skill", proposer: Optional[str] = None,
    ) -> str:
        """Register a new improvement proposal. Status -> PROPOSED.

        Returns the new experiment id.
        """
        description = ev.text_or_raise(description, "description")
        proposed_change = ev.text_or_raise(
            proposed_change, "proposed_change")
        baseline = ev.metric_or_raise(baseline_metric, "baseline_metric")
        if category is None or (isinstance(category, str)
                                and not category.strip()):
            category = "skill"
        category = ev.category_text(category)
        if proposer is not None and ev.identity_or_none(proposer) is None:
            raise ValueError("proposer must be real text")
        proposer = ev.identity_or_none(proposer)
        exp_id = f"exp-{uuid.uuid4().hex[:12]}"
        exp = EvolutionExperiment(
            id=exp_id, description=description,
            status=ExperimentStatus.PROPOSED, baseline_metric=baseline,
            proposed_change=proposed_change, category=category,
            proposer=proposer,
        )
        self._experiments[exp_id] = exp
        self._record(
            exp, "proposed", description=description,
            baseline_metric=baseline, proposed_change=proposed_change,
            category=category, proposer=proposer,
        )
        return exp_id

    @observe("evolution.benchmark")
    def benchmark(self, experiment_id: str, observed_metric: float) -> Dict[str, object]:
        """Record the observed metric from running the experiment.

        Computes improvement = observed - baseline and improved = observed > baseline.
        Status -> RUNNING. Returns a dict with baseline/observed/improvement/improved.
        """
        exp = self._get(experiment_id)
        if xv.status_or_none(exp.status, ExperimentStatus) in (
                ExperimentStatus.APPLIED, ExperimentStatus.ROLLED_BACK,
                ExperimentStatus.REJECTED, None):
            raise ValueError("cannot benchmark a terminal experiment")
        observed = ev.metric_or_raise(observed_metric, "observed_metric")
        exp.observed_metric = observed
        exp.judgement = None
        exp.status = ExperimentStatus.RUNNING
        self._record(
            exp, "benchmarked", observed_metric=observed,
            baseline_metric=exp.baseline_metric,
            improvement=exp.improvement(), improved=exp.is_improved(),
        )
        return {
            "experiment_id": exp.id,
            "baseline": exp.baseline_metric,
            "observed": observed,
            "improvement": exp.improvement(),
            "improved": exp.is_improved(),
        }

    @observe("evolution.benchmark_counts")
    def benchmark_counts(
        self, experiment_id: str, successes: int, trials: int
    ) -> Dict[str, object]:
        """计数基准：成功/试验计数经 rate_judgement 统计判定。

        baseline_metric 须为 [0,1] 基线率。判定 insufficient/
        inconclusive/regressed 时 is_improved() 为 False，approve/
        deploy 守卫自动拒绝——小样本噪声不能把改动送上生产。
        """
        exp = self._get(experiment_id)
        if xv.status_or_none(exp.status, ExperimentStatus) in (
                ExperimentStatus.APPLIED, ExperimentStatus.ROLLED_BACK,
                ExperimentStatus.REJECTED, None):
            raise ValueError("cannot benchmark a terminal experiment")
        if type(successes) is not int or type(trials) is not int \
                or successes < 0 or trials < 0 \
                or successes > 10 ** 9 or trials > 10 ** 9:
            raise ValueError("successes/trials must be bounded real ints")
        judgement = judge_rate(
            successes, trials,
            ev.metric_or_raise(exp.baseline_metric, "baseline_metric"))
        exp.judgement = judgement
        exp.observed_metric = judgement["rate"] if judgement["rate"] is not None else 0.0
        exp.status = ExperimentStatus.RUNNING
        self._record(
            exp, "benchmarked_counts",
            successes=successes, trials=trials,
            verdict=judgement["verdict"],
            prob_above_baseline=judgement["prob_above_baseline"],
        )
        return {
            "experiment_id": exp.id,
            "baseline": exp.baseline_metric,
            "observed": exp.observed_metric,
            "improvement": exp.improvement(),
            "improved": exp.is_improved(),
            "judgement": judgement,
        }

    @audited("p19.evolution.approve", module="src.ai.evolution")
    def approve(self, experiment_id: str, approver: str,
                owner_approved: bool = False) -> bool:
        """Approve a benchmarked, improved experiment. Status -> APPROVED.

        Returns False (and does NOT approve) unless the experiment has been
        benchmarked AND shows a real improvement. This is half of the guard
        against un-evaluated production changes.
        """
        exp = self._get(experiment_id)
        if not exp.is_benchmarked():
            self._record(exp, "approve_rejected", reason="not_benchmarked")
            return False
        if not exp.is_improved():
            self._record(
                exp,
                "approve_rejected",
                reason="not_improved",
                improvement=exp.improvement(),
            )
            return False
        if xv.status_or_none(exp.status, ExperimentStatus) in _TERMINAL \
                or xv.status_or_none(exp.status, ExperimentStatus) is None:
            self._record(exp, "approve_rejected", reason="terminal_state",
                         state=xv.status_text(
                             exp.status, ExperimentStatus))
            return False
        tier = exp.tier
        owner_approved = ev.true_only(owner_approved)
        if tier is EvolutionRiskTier.HIGH and not owner_approved:
            self._record(exp, "approve_rejected",
                         reason="high_tier_needs_owner_approval",
                         category=exp.category)
            return False
        approver = ev.identity_or_none(approver)
        proposer = ev.identity_or_none(exp.proposer)
        if tier is EvolutionRiskTier.MEDIUM and proposer and approver == proposer:
            self._record(exp, "approve_rejected",
                         reason="medium_tier_needs_distinct_approver")
            return False
        if not approver:
            self._record(exp, "approve_rejected", reason="no_approver")
            return False
        exp.approver = approver
        exp.owner_approved = owner_approved
        exp.status = ExperimentStatus.APPROVED
        self._record(
            exp,
            "approved",
            approver=approver,
            baseline_metric=exp.baseline_metric,
            observed_metric=exp.observed_metric,
            improvement=exp.improvement(),
        )
        return True

    @observe("evolution.deploy")
    @audited("p19.evolution.deploy", module="src.ai.evolution")
    def deploy(self, experiment_id: str) -> bool:
        """Deploy an approved, benchmarked, improved experiment. Status -> APPLIED.

        Returns False (and does NOT touch production state) unless ALL of:
          - status == APPROVED, AND
          - the experiment has been benchmarked, AND
          - the observed metric is improved vs baseline.

        This is the core "no production self-modification without evaluation"
        safeguard: the engine can only modify itself in production with a real,
        measured improvement that a human/authority explicitly approved.
        """
        exp = self._get(experiment_id)
        # Three independent conditions - all required.
        if xv.status_or_none(exp.status, ExperimentStatus) \
                != ExperimentStatus.APPROVED:
            self._record(
                exp, "deploy_rejected", reason="not_approved",
                state=xv.status_text(exp.status, ExperimentStatus)
            )
            return False
        if not exp.is_benchmarked():
            self._record(exp, "deploy_rejected", reason="not_benchmarked")
            return False
        if not exp.is_improved():
            self._record(
                exp, "deploy_rejected", reason="not_improved", improvement=exp.improvement()
            )
            return False
        if exp.tier is EvolutionRiskTier.HIGH \
                and not ev.true_only(exp.owner_approved):
            self._record(exp, "deploy_rejected",
                         reason="high_tier_needs_owner_approval")
            return False
        if exp.tier is not EvolutionRiskTier.LOW \
                and not ev.rehearsal_passed(exp.rehearsal):
            self._record(exp, "deploy_rejected",
                         reason="sandbox_rehearsal_not_passed")
            return False
        # 黄金任务回归门（Hughes 2026-12-19）：基线已设且最近运行
        # blocked/无最近通过 -> fail-closed 拒绝 deploy；无基线放行
        # 但 deployed 事件如实登记 golden_gate=no_baseline（未验）。
        # 顺序：沙盒演练门（上）-> 黄金门 -> 高风险发布门，任一未过
        # 不应用；黄金未过不建发布门单。
        golden_allowed, golden_dict = self._golden_decision()
        if not golden_allowed:
            self._record(exp, "deploy_rejected",
                         reason="golden_regression_blocked",
                         golden_gate=golden_dict)
            return False
        exp.deploy_gate_status = ev.gate_status(exp.deploy_gate_status)
        exp.deploy_gate_approval_id = ev.identity_or_none(
            exp.deploy_gate_approval_id)
        if exp.tier is EvolutionRiskTier.HIGH and exp.deploy_gate_status != "approved":
            # 高风险/核心类 deploy 不再只改状态：生成 selfupgrade/
            # 发布门待办单（workflow_approvals），owner 批准后经
            # apply_deploy_gate_decision 才真应用；未批准绝不应用，
            # 绝不绕发布门直改生产代码。低风险自动，中风险过演练门。
            if exp.deploy_gate_status == "pending" and exp.deploy_gate_approval_id:
                self._record(exp, "deploy_gate_pending",
                             approval_id=exp.deploy_gate_approval_id)
                return False
            if not callable(self._deploy_gate_creator):
                self._record(exp, "deploy_gate_unavailable",
                             reason="no_deploy_gate_creator")
                return False
            try:
                created = self._deploy_gate_creator(exp)
            except Exception as exc:
                self._record(exp, "deploy_gate_unavailable",
                             reason="gate_creator_failed",
                             error_type=type(exc).__name__)
                return False
            approval_id = ev.identity_or_none(
                created.get("approval_id") if type(created) is dict
                else created) or ""
            if not approval_id:
                self._record(exp, "deploy_gate_unavailable",
                             reason="gate_creator_returned_no_approval")
                return False
            exp.deploy_gate_approval_id = approval_id
            exp.deploy_gate_status = "pending"
            self._record(exp, "deploy_gate_requested",
                         approval_id=approval_id, category=exp.category)
            return False
        exp.status = ExperimentStatus.APPLIED
        self._record(
            exp,
            "deployed",
            approver=exp.approver,
            baseline_metric=exp.baseline_metric,
            observed_metric=exp.observed_metric,
            improvement=exp.improvement(),
            deploy_gate_approval_id=exp.deploy_gate_approval_id,
            golden_gate=golden_dict,
        )
        return True

    def _golden_decision(self):
        """Golden gate boundary: garbage/raising provider blocks."""
        from ..evaluation.golden_gate import check_golden_gate

        try:
            decision = check_golden_gate(
                "evolution deploy",
                status_provider=self._golden_status_provider)
        except Exception as exc:
            return False, {"allowed": False, "state": "unknown",
                           "error_type": type(exc).__name__}
        return xv.golden_decision(decision)

    def apply_deploy_gate_decision(
        self, experiment_id: str, *, decision: str,
        decided_by: str = "", approval_id: str = "", comment: str = "",
    ) -> Dict[str, object]:
        """发布门裁决回落（workflow_approvals 决定漏斗调用）。

        批准才真应用（APPLIED + 账本落痕，rollback 可回滚）；
        拒绝不应用（保持 APPROVED，gate=rejected，可重新请求）。
        approval_id 与待办不符/非 pending/非 APPROVED 一律不应用。
        """
        exp = self._get(experiment_id)
        decision_value = xv.decision_or_raise(decision)
        decided_by = ev.identity_or_none(decided_by) or ""
        approval_id = ev.identity_or_none(approval_id) or ""
        comment = ev.text(comment)
        exp.deploy_gate_status = ev.gate_status(exp.deploy_gate_status)
        exp.deploy_gate_approval_id = ev.identity_or_none(
            exp.deploy_gate_approval_id)
        if exp.deploy_gate_status != "pending" or not approval_id \
                or approval_id != exp.deploy_gate_approval_id:
            self._record(exp, "deploy_gate_decision_rejected",
                         reason="gate_not_pending_or_mismatch",
                         approval_id=approval_id)
            return {"id": exp.id, "applied": False,
                    "status": xv.status_text(exp.status, ExperimentStatus),
                    "deploy_gate_status": exp.deploy_gate_status}
        if decision_value == "rejected":
            exp.deploy_gate_status = "rejected"
            self._record(exp, "deploy_gate_rejected",
                         approval_id=approval_id, decided_by=decided_by,
                         comment=comment)
            return {"id": exp.id, "applied": False,
                    "status": xv.status_text(exp.status, ExperimentStatus),
                    "deploy_gate_status": exp.deploy_gate_status}
        if xv.status_or_none(exp.status, ExperimentStatus) \
                != ExperimentStatus.APPROVED or not exp.is_improved():
            self._record(exp, "deploy_gate_decision_rejected",
                         reason="not_approved_or_not_improved",
                         approval_id=approval_id)
            return {"id": exp.id, "applied": False,
                    "status": xv.status_text(exp.status, ExperimentStatus),
                    "deploy_gate_status": exp.deploy_gate_status}
        if not ev.rehearsal_passed(exp.rehearsal):
            self._record(exp, "deploy_gate_decision_rejected",
                         reason="sandbox_rehearsal_not_passed",
                         approval_id=approval_id)
            return {"id": exp.id, "applied": False,
                    "status": xv.status_text(exp.status, ExperimentStatus),
                    "deploy_gate_status": exp.deploy_gate_status}
        # 批准复核黄金门：建单后回归转 blocked 时批准也不应用，
        # 防绕过（与演练复核同法）；gate 保持 pending 可重试。
        golden_allowed, golden_dict = self._golden_decision()
        if not golden_allowed:
            self._record(exp, "deploy_gate_decision_rejected",
                         reason="golden_regression_blocked",
                         approval_id=approval_id,
                         golden_gate=golden_dict)
            return {"id": exp.id, "applied": False,
                    "status": xv.status_text(exp.status, ExperimentStatus),
                    "deploy_gate_status": exp.deploy_gate_status}
        exp.owner_approved = True
        exp.deploy_gate_status = "approved"
        exp.status = ExperimentStatus.APPLIED
        self._record(exp, "deployed", approver=decided_by or exp.approver,
                     baseline_metric=exp.baseline_metric,
                     observed_metric=exp.observed_metric,
                     improvement=exp.improvement(),
                     deploy_gate_approval_id=approval_id,
                     golden_gate=golden_dict,
                     via="selfupgrade_release_gate")
        return {"id": exp.id, "applied": True,
                "status": xv.status_text(exp.status, ExperimentStatus),
                "deploy_gate_status": exp.deploy_gate_status}

    def monitor(self, experiment_id: str, metric: float) -> Dict[str, object]:
        """Observe the production metric after deployment. Records history.

        Only valid for a deployed (APPLIED) experiment; otherwise raises.
        Returns a dict with baseline/observed/deployed_metric/delta.
        """
        exp = self._get(experiment_id)
        if xv.status_or_none(exp.status, ExperimentStatus) \
                != ExperimentStatus.APPLIED:
            raise ValueError("can only monitor an APPLIED experiment")
        deployed_metric = ev.metric_or_raise(metric, "metric")
        self._record(
            exp,
            "monitored",
            metric=deployed_metric,
            baseline_metric=exp.baseline_metric,
            benchmark_observed=exp.observed_metric,
        )
        return {
            "experiment_id": exp.id,
            "baseline": exp.baseline_metric,
            "benchmark_observed": exp.observed_metric,
            "deployed_metric": deployed_metric,
            "delta_vs_baseline": deployed_metric - ev.metric_or_raise(exp.baseline_metric),
        }

    def rollback(self, experiment_id: str) -> bool:
        """Roll a deployed change back. Status -> ROLLED_BACK.

        Only valid from APPLIED; returns False otherwise (nothing to roll back).
        """
        exp = self._get(experiment_id)
        if xv.status_or_none(exp.status, ExperimentStatus) \
                != ExperimentStatus.APPLIED:
            self._record(
                exp, "rollback_rejected", reason="not_applied",
                state=xv.status_text(exp.status, ExperimentStatus)
            )
            return False
        exp.status = ExperimentStatus.ROLLED_BACK
        self._record(
            exp,
            "rolled_back",
            baseline_metric=exp.baseline_metric,
            observed_metric=exp.observed_metric,
            deploy_gate_approval_id=exp.deploy_gate_approval_id,
        )
        return True

    def reject(self, experiment_id: str) -> bool:
        """Reject a non-terminal experiment. Status -> REJECTED.

        Returns False for already-terminal experiments (nothing to reject).
        """
        exp = self._get(experiment_id)
        if xv.status_or_none(exp.status, ExperimentStatus) not in _REJECTABLE:
            self._record(
                exp, "reject_rejected", reason="terminal_state",
                state=xv.status_text(exp.status, ExperimentStatus)
            )
            return False
        exp.status = ExperimentStatus.REJECTED
        self._record(
            exp,
            "rejected",
            baseline_metric=exp.baseline_metric,
            observed_metric=exp.observed_metric,
        )
        return True

    def history(self, experiment_id: str) -> List[Dict[str, object]]:
        """Return the full append-only audit trail for an experiment."""
        return ev.history_rows(self._get(experiment_id).history)

    # --- internal -------------------------------------------------------------
    def _get(self, experiment_id: str) -> EvolutionExperiment:
        key = ev.identity_or_none(experiment_id)
        store = self._experiments if type(self._experiments) is dict else {}
        exp = store.get(key) if key else None
        if type(exp) is not EvolutionExperiment:
            raise KeyError("unknown experiment id")
        return exp

    def get(self, experiment_id: str) -> EvolutionExperiment:
        """Public accessor returning the EvolutionExperiment (or raising KeyError)."""
        return self._get(experiment_id)
