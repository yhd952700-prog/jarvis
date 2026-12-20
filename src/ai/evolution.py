"""
Evolution engine for Jarvis AI OS (MASTER-SPEC 80).

§80 EVOLUTION ENGINE lifecycle:

    Observe -> Measure -> Detect Bottleneck -> Generate Improvement Proposal ->
    Experiment -> Benchmark -> Approve -> Deploy -> Monitor

This module implements the *controlled* half of that loop: a self-improvement
proposal is turned into an Experiment that can only reach production (APPLIED)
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
Experiment.history. history() returns the full trail.

NO FAKE AI: benchmark/monitor arithmetic is real; improvement is a real
subtraction; deploy permissions are real and enforced, never simulated.
"""

from __future__ import annotations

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


class ExperimentStatus(Enum):
    """Lifecycle state of an evolution experiment (MASTER-SPEC 80)."""

    PROPOSED = "PROPOSED"
    APPROVED = "APPROVED"
    RUNNING = "RUNNING"
    APPLIED = "APPLIED"
    ROLLED_BACK = "ROLLED_BACK"
    REJECTED = "REJECTED"


class RiskTier(Enum):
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
    "preference": RiskTier.LOW,
    "memory": RiskTier.LOW,
    "skill": RiskTier.MEDIUM,
    "workflow": RiskTier.MEDIUM,
    "core_code": RiskTier.HIGH,
    "security": RiskTier.HIGH,
    "data_delete": RiskTier.HIGH,
    "money": RiskTier.HIGH,
    "external": RiskTier.HIGH,
    "production_upgrade": RiskTier.HIGH,
}


def tier_for_category(category: str) -> RiskTier:
    """Unknown categories fail closed to HIGH (never silently low-risk)."""
    return _CATEGORY_TIER.get((category or "").strip().lower(), RiskTier.HIGH)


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
class Experiment:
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

    @property
    def tier(self) -> RiskTier:
        return tier_for_category(self.category)
    history: List[Dict[str, object]] = field(default_factory=list)
    created_at: float = field(default_factory=time.time)

    # --- derived guards --------------------------------------------------------
    def is_benchmarked(self) -> bool:
        """True once a real observed metric has been recorded."""
        return self.observed_metric is not None

    def is_improved(self) -> bool:
        """True only on real improvement.

        计数基准（judgement 在位）：只认统计判定 verdict == improved，
        样本不足/不显著一律 False。标量基准（旧路径）：严格大于基线。
        """
        if self.observed_metric is None:
            return False
        if self.judgement is not None:
            return self.judgement.get("verdict") == "improved"
        return self.observed_metric > self.baseline_metric

    def improvement(self) -> Optional[float]:
        """observed - baseline, or None if not yet benchmarked."""
        if self.observed_metric is None:
            return None
        return self.observed_metric - self.baseline_metric


class EvolutionEngine:
    """§80 Evolution Engine - guarded, audited self-improvement pipeline."""

    def __init__(self, store_path: Optional[str] = None,
                 deploy_gate_creator=None) -> None:
        self._experiments: Dict[str, Experiment] = {}
        self._store_path = store_path
        #: 高风险 deploy 待办建单口（gateway 注入 workflow_approvals
        #: 建卡）；未注入时高风险 deploy fail-closed，绝不直改生产。
        self._deploy_gate_creator = deploy_gate_creator
        if store_path:
            self._load()

    # --- persistence (sole store; atomic write via common面) -------------
    def _load(self) -> None:
        try:
            with open(self._store_path, encoding="utf-8") as fh:
                rows = json.load(fh)
        except (OSError, ValueError):
            return
        for row in rows if isinstance(rows, list) else []:
            try:
                exp = Experiment(
                    id=row["id"], description=row["description"],
                    status=ExperimentStatus(row["status"]),
                    baseline_metric=float(row["baseline_metric"]),
                    proposed_change=row["proposed_change"],
                    observed_metric=row.get("observed_metric"),
                    approver=row.get("approver"),
                    category=row.get("category", "skill"),
                    proposer=row.get("proposer"),
                    owner_approved=bool(row.get("owner_approved")),
                    deploy_gate_approval_id=row.get("deploy_gate_approval_id"),
                    deploy_gate_status=str(row.get("deploy_gate_status") or ""),
                    judgement=row.get("judgement"),
                    history=list(row.get("history") or []),
                    created_at=float(row.get("created_at") or time.time()),
                )
            except (KeyError, ValueError, TypeError):
                continue
            self._experiments[exp.id] = exp

    def _save(self) -> None:
        if not self._store_path:
            return
        from ..common.atomic_write import atomic_write_text

        rows = [{
            "id": e.id, "description": e.description,
            "status": e.status.value, "baseline_metric": e.baseline_metric,
            "proposed_change": e.proposed_change,
            "observed_metric": e.observed_metric, "approver": e.approver,
            "category": e.category, "proposer": e.proposer,
            "owner_approved": e.owner_approved, "judgement": e.judgement,
            "deploy_gate_approval_id": e.deploy_gate_approval_id,
            "deploy_gate_status": e.deploy_gate_status,
            "history": e.history,
            "created_at": e.created_at,
        } for e in self._experiments.values()]
        parent = os.path.dirname(self._store_path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        atomic_write_text(self._store_path, json.dumps(rows, ensure_ascii=False))

    def list_experiments(self) -> List[Dict[str, object]]:
        """Count/summary surface for API + frontend (no proposed_change body)."""
        return [{
            "id": e.id, "description": e.description,
            "status": e.status.value, "category": e.category,
            "tier": e.tier.value, "baseline_metric": e.baseline_metric,
            "observed_metric": e.observed_metric,
            "improvement": e.improvement(), "approver": e.approver,
            "owner_approved": e.owner_approved, "created_at": e.created_at,
            "deploy_gate_approval_id": e.deploy_gate_approval_id,
            "deploy_gate_status": e.deploy_gate_status,
        } for e in sorted(self._experiments.values(),
                           key=lambda x: x.created_at)]

    # --- audit helper ---------------------------------------------------------
    @staticmethod
    def _event(event: str, **details: object) -> Dict[str, object]:
        rec: Dict[str, object] = {"ts": time.time(), "event": event}
        rec.update(details)
        return rec

    def _record(self, exp: Experiment, event: str, **details: object) -> None:
        exp.history.append(self._event(event, **details))
        self._save()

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
        if not description or not proposed_change:
            raise ValueError("description and proposed_change must be non-empty")
        exp_id = f"exp-{uuid.uuid4().hex[:12]}"
        exp = Experiment(
            id=exp_id,
            description=description,
            status=ExperimentStatus.PROPOSED,
            baseline_metric=float(baseline_metric),
            proposed_change=proposed_change,
            category=(category or "skill").strip().lower(),
            proposer=proposer,
        )
        self._experiments[exp_id] = exp
        self._record(
            exp,
            "proposed",
            description=description,
            baseline_metric=float(baseline_metric),
            proposed_change=proposed_change,
            category=(category or "skill").strip().lower(),
            proposer=proposer,
        )
        return exp_id

    @observe("evolution.benchmark")
    def benchmark(self, experiment_id: str, observed_metric: float) -> Dict[str, object]:
        """Record the observed metric from running the experiment.

        Computes improvement = observed - baseline and improved = observed > baseline.
        Status -> RUNNING. Returns a dict with baseline/observed/improvement/improved.
        """
        exp = self._get(experiment_id)
        if exp.status in (ExperimentStatus.APPLIED, ExperimentStatus.ROLLED_BACK,
                          ExperimentStatus.REJECTED):
            raise ValueError(f"cannot benchmark a {exp.status.value} experiment")
        exp.observed_metric = float(observed_metric)
        exp.status = ExperimentStatus.RUNNING
        self._record(
            exp,
            "benchmarked",
            observed_metric=float(observed_metric),
            baseline_metric=exp.baseline_metric,
            improvement=exp.improvement(),
            improved=exp.is_improved(),
        )
        return {
            "experiment_id": exp.id,
            "baseline": exp.baseline_metric,
            "observed": float(observed_metric),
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
        if exp.status in (ExperimentStatus.APPLIED, ExperimentStatus.ROLLED_BACK,
                          ExperimentStatus.REJECTED):
            raise ValueError(f"cannot benchmark a {exp.status.value} experiment")
        judgement = judge_rate(successes, trials, exp.baseline_metric)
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
        if exp.status in _TERMINAL:
            self._record(exp, "approve_rejected", reason="terminal_state",
                         state=exp.status.value)
            return False
        tier = exp.tier
        if tier is RiskTier.HIGH and not owner_approved:
            self._record(exp, "approve_rejected",
                         reason="high_tier_needs_owner_approval",
                         category=exp.category)
            return False
        if tier is RiskTier.MEDIUM and exp.proposer and approver == exp.proposer:
            self._record(exp, "approve_rejected",
                         reason="medium_tier_needs_distinct_approver")
            return False
        if not approver:
            self._record(exp, "approve_rejected", reason="no_approver")
            return False
        exp.approver = approver
        exp.owner_approved = bool(owner_approved)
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
        if exp.status != ExperimentStatus.APPROVED:
            self._record(
                exp, "deploy_rejected", reason="not_approved", state=exp.status.value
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
        if exp.tier is RiskTier.HIGH and not exp.owner_approved:
            self._record(exp, "deploy_rejected",
                         reason="high_tier_needs_owner_approval")
            return False
        if exp.tier is RiskTier.HIGH and exp.deploy_gate_status != "approved":
            # 高风险/核心类 deploy 不再只改状态：生成 selfupgrade/
            # 发布门待办单（workflow_approvals），owner 批准后经
            # apply_deploy_gate_decision 才真应用；未批准绝不应用，
            # 绝不绕发布门直改生产代码。低/中风险维持既有自动路径。
            if exp.deploy_gate_status == "pending" and exp.deploy_gate_approval_id:
                self._record(exp, "deploy_gate_pending",
                             approval_id=exp.deploy_gate_approval_id)
                return False
            if self._deploy_gate_creator is None:
                self._record(exp, "deploy_gate_unavailable",
                             reason="no_deploy_gate_creator")
                return False
            created = self._deploy_gate_creator(exp)
            approval_id = str(
                created.get("approval_id") if isinstance(created, dict)
                else created or "")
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
        )
        return True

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
        decision_value = str(decision or "").strip().lower()
        if decision_value not in ("approved", "rejected"):
            raise ValueError(f"unknown decision: {decision_value}")
        if exp.deploy_gate_status != "pending" or (
                approval_id and approval_id != exp.deploy_gate_approval_id):
            self._record(exp, "deploy_gate_decision_rejected",
                         reason="gate_not_pending_or_mismatch",
                         approval_id=approval_id)
            return {"id": exp.id, "applied": False,
                    "status": exp.status.value,
                    "deploy_gate_status": exp.deploy_gate_status}
        if decision_value == "rejected":
            exp.deploy_gate_status = "rejected"
            self._record(exp, "deploy_gate_rejected",
                         approval_id=approval_id, decided_by=decided_by,
                         comment=comment)
            return {"id": exp.id, "applied": False,
                    "status": exp.status.value,
                    "deploy_gate_status": exp.deploy_gate_status}
        if exp.status != ExperimentStatus.APPROVED or not exp.is_improved():
            self._record(exp, "deploy_gate_decision_rejected",
                         reason="not_approved_or_not_improved",
                         approval_id=approval_id)
            return {"id": exp.id, "applied": False,
                    "status": exp.status.value,
                    "deploy_gate_status": exp.deploy_gate_status}
        exp.owner_approved = True
        exp.deploy_gate_status = "approved"
        exp.status = ExperimentStatus.APPLIED
        self._record(exp, "deployed", approver=decided_by or exp.approver,
                     baseline_metric=exp.baseline_metric,
                     observed_metric=exp.observed_metric,
                     improvement=exp.improvement(),
                     deploy_gate_approval_id=approval_id,
                     via="selfupgrade_release_gate")
        return {"id": exp.id, "applied": True,
                "status": exp.status.value,
                "deploy_gate_status": exp.deploy_gate_status}

    def monitor(self, experiment_id: str, metric: float) -> Dict[str, object]:
        """Observe the production metric after deployment. Records history.

        Only valid for a deployed (APPLIED) experiment; otherwise raises.
        Returns a dict with baseline/observed/deployed_metric/delta.
        """
        exp = self._get(experiment_id)
        if exp.status != ExperimentStatus.APPLIED:
            raise ValueError(f"can only monitor an APPLIED experiment, got {exp.status.value}")
        deployed_metric = float(metric)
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
            "delta_vs_baseline": deployed_metric - exp.baseline_metric,
        }

    def rollback(self, experiment_id: str) -> bool:
        """Roll a deployed change back. Status -> ROLLED_BACK.

        Only valid from APPLIED; returns False otherwise (nothing to roll back).
        """
        exp = self._get(experiment_id)
        if exp.status != ExperimentStatus.APPLIED:
            self._record(
                exp, "rollback_rejected", reason="not_applied", state=exp.status.value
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
        if exp.status not in _REJECTABLE:
            self._record(
                exp, "reject_rejected", reason="terminal_state", state=exp.status.value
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
        return list(self._get(experiment_id).history)

    # --- internal -------------------------------------------------------------
    def _get(self, experiment_id: str) -> Experiment:
        exp = self._experiments.get(experiment_id)
        if exp is None:
            raise KeyError(f"unknown experiment id: {experiment_id}")
        return exp

    def get(self, experiment_id: str) -> Experiment:
        """Public accessor returning the Experiment (or raising KeyError)."""
        return self._get(experiment_id)
