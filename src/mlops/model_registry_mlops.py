"""MLOps Model Registry.

MLOps-focused model registry with:
- Model versioning
- Model staging (development -> staging -> production)
- Model lineage tracking
- Model metadata and documentation
- Approval workflow
- Rollback support
- Model performance monitoring
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional, Set
from uuid import uuid4

from src.common import mlops_value as mv


class ModelStage(str, Enum):
    """Model staging levels."""

    NONE = "none"
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"
    ARCHIVED = "archived"


class MlopsApprovalStatus(str, Enum):
    """Approval workflow status."""

    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    REVIEWING = "reviewing"
    REVOKED = "revoked"


@dataclass
class ModelVersionMLOps:
    """A specific version of a model in the MLOps registry.

    Attributes:
        version_id: Unique version identifier
        model_name: Model name
        version: Version string (semantic)
        stage: Current deployment stage
        description: Version description
        metrics: Performance metrics
        artifacts: List of artifact paths
        created_by: Creator identifier
        created_at: Creation timestamp
        training_data: Reference to training data
        code_commit: Code commit hash
        approved_by: Approver identifier
        approved_at: Approval timestamp
        approval_status: Approval status
        lineage: List of predecessor version IDs
        metadata: Additional metadata
    """

    version_id: str = field(default_factory=lambda: str(uuid4()))
    model_name: str = ""
    version: str = "1.0.0"
    stage: ModelStage = ModelStage.NONE
    description: str = ""
    metrics: Dict[str, float] = field(default_factory=dict)
    artifacts: List[str] = field(default_factory=list)
    created_by: str = ""
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    training_data: str = ""
    code_commit: str = ""
    approved_by: Optional[str] = None
    approved_at: Optional[str] = None
    approval_status: MlopsApprovalStatus = MlopsApprovalStatus.PENDING
    lineage: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.version_id = mv.identity(self.version_id) or str(uuid4())
        self.model_name = mv.identity(self.model_name)
        self.version = mv.identity(self.version) or "1.0.0"
        self.stage = mv.enum_or(self.stage, ModelStage, ModelStage.NONE)
        self.description = mv.text(self.description)
        self.metrics = mv.metric_map(self.metrics) \
            if type(self.metrics) is dict else {}
        self.artifacts = mv.text_list(self.artifacts)
        self.created_by = mv.text(self.created_by)
        self.created_at = mv.text(
            self.created_at, datetime.now(timezone.utc).isoformat())
        self.training_data = mv.text(self.training_data)
        self.code_commit = mv.identity(self.code_commit)
        self.approved_by = mv.text(self.approved_by) or None
        self.approved_at = mv.text(self.approved_at) or None
        self.approval_status = mv.enum_or(
            self.approval_status, MlopsApprovalStatus,
            MlopsApprovalStatus.PENDING)
        self.lineage = mv.text_list(self.lineage)
        self.metadata = mv.params_map(self.metadata) \
            if type(self.metadata) is dict else {}

    @property
    def is_approved(self) -> bool:
        """Whether this version is approved (exact enum identity)."""
        return mv.enum_or(self.approval_status, MlopsApprovalStatus,
                          None) is MlopsApprovalStatus.APPROVED

    @property
    def is_production(self) -> bool:
        """Whether this version is in production (exact identity)."""
        return mv.enum_or(self.stage, ModelStage, None) \
            is ModelStage.PRODUCTION


@dataclass
class ModelLineage:
    """Model lineage information.

    Tracks the ancestry and descendants of a model version.

    Attributes:
        version_id: Version identifier
        parents: Parent version IDs (versions this was derived from)
        children: Child version IDs (versions derived from this)
        training_datasets: Datasets used for training
        base_models: Base models used (for fine-tuning)
        transformations: List of transformations applied
    """

    version_id: str = ""
    parents: List[str] = field(default_factory=list)
    children: List[str] = field(default_factory=list)
    training_datasets: List[str] = field(default_factory=list)
    base_models: List[str] = field(default_factory=list)
    transformations: List[str] = field(default_factory=list)

    def __post_init__(self):
        self.version_id = mv.identity(self.version_id)
        self.parents = mv.text_list(self.parents)
        self.children = mv.text_list(self.children)
        self.training_datasets = mv.text_list(self.training_datasets)
        self.base_models = mv.text_list(self.base_models)
        self.transformations = mv.text_list(self.transformations)


@dataclass
class MlopsApprovalRequest:
    """An approval request for a model version.

    Attributes:
        request_id: Unique request identifier
        version_id: Version being approved
        requester: Person requesting approval
        approver: Assigned approver
        status: Current status
        comments: List of comment entries
        created_at: Creation timestamp
        resolved_at: Resolution timestamp
        decision: Final decision (approved/rejected)
    """

    request_id: str = field(default_factory=lambda: str(uuid4()))
    version_id: str = ""
    requester: str = ""
    approver: str = ""
    status: MlopsApprovalStatus = MlopsApprovalStatus.PENDING
    comments: List[Dict[str, Any]] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    resolved_at: Optional[str] = None
    decision: Optional[str] = None

    def __post_init__(self):
        self.request_id = mv.identity(self.request_id) or str(uuid4())
        self.version_id = mv.identity(self.version_id)
        self.requester = mv.text(self.requester)
        self.approver = mv.text(self.approver)
        self.status = mv.enum_or(
            self.status, MlopsApprovalStatus, MlopsApprovalStatus.PENDING)
        self.comments = [mv.params_map(c)
                         for c in self.comments[-1000:]
                         if type(c) is dict] \
            if type(self.comments) is list else []
        self.created_at = mv.text(
            self.created_at, datetime.now(timezone.utc).isoformat())
        self.resolved_at = mv.text(self.resolved_at) or None
        self.decision = mv.identity(self.decision) or None


@dataclass
class StageTransition:
    """A record of a stage transition.

    Attributes:
        transition_id: Unique transition identifier
        version_id: Version that was transitioned
        from_stage: Previous stage
        to_stage: New stage
        performed_by: Person who performed the transition
        reason: Reason for the transition
        timestamp: Transition timestamp
    """

    transition_id: str = field(default_factory=lambda: str(uuid4()))
    version_id: str = ""
    from_stage: ModelStage = ModelStage.NONE
    to_stage: ModelStage = ModelStage.NONE
    performed_by: str = ""
    reason: str = ""
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def __post_init__(self):
        self.transition_id = mv.identity(self.transition_id) or str(uuid4())
        self.version_id = mv.identity(self.version_id)
        self.from_stage = mv.enum_or(
            self.from_stage, ModelStage, ModelStage.NONE)
        self.to_stage = mv.enum_or(
            self.to_stage, ModelStage, ModelStage.NONE)
        self.performed_by = mv.text(self.performed_by)
        self.reason = mv.text(self.reason)
        self.timestamp = mv.text(
            self.timestamp, datetime.now(timezone.utc).isoformat())


class MLOpsModelRegistry:
    """MLOps-focused model registry.

    Manages model versions, staging, approval workflows, lineage,
    and performance monitoring.

    Usage:
        registry = MLOpsModelRegistry()
        version = registry.register_version("my-model", "1.0.0")
        registry.transition_stage(version.version_id, ModelStage.STAGING)
    """

    def __init__(self) -> None:
        """Initialize the MLOps model registry."""
        self._models: Dict[str, List[str]] = {}  # model_name -> list of version IDs
        self._versions: Dict[str, ModelVersionMLOps] = {}
        self._lineage: Dict[str, ModelLineage] = {}
        self._approvals: Dict[str, MlopsApprovalRequest] = {}
        self._transitions: List[StageTransition] = []
        self._production_versions: Dict[str, str] = {}  # model_name -> version_id
        self._staging_versions: Dict[str, str] = {}  # model_name -> version_id

    # ------------------------------------------------------------------
    # Model registration
    # ------------------------------------------------------------------

    def register_version(
        self,
        model_name: str,
        version: str,
        *,
        description: str = "",
        metrics: Optional[Dict[str, float]] = None,
        artifacts: Optional[List[str]] = None,
        created_by: str = "",
        training_data: str = "",
        code_commit: str = "",
        parent_version_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> ModelVersionMLOps:
        """Register a new model version.

        Args:
            model_name: Model name
            version: Version string
            description: Version description
            metrics: Performance metrics
            artifacts: List of artifact paths
            created_by: Creator identifier
            training_data: Training data reference
            code_commit: Code commit hash
            parent_version_id: Parent version (for lineage)
            metadata: Additional metadata

        Returns:
            Registered model version
        """
        model_name = mv.identity_or_raise(model_name, "model name")
        model_version = ModelVersionMLOps(
            model_name=model_name,
            version=mv.identity_or_raise(version, "model version"),
            description=mv.text(description),
            metrics=mv.metric_map(metrics),
            artifacts=mv.text_list(artifacts),
            created_by=mv.text(created_by),
            training_data=mv.text(training_data),
            code_commit=mv.identity(code_commit),
            metadata=mv.params_map(metadata),
        )
        parent_version_id = mv.lookup_key(parent_version_id)

        self._versions[model_version.version_id] = model_version

        if model_name not in self._models:
            self._models[model_name] = []
        self._models[model_name].append(model_version.version_id)

        # Set up lineage
        lineage = ModelLineage(version_id=model_version.version_id)
        if parent_version_id and parent_version_id in self._versions:
            lineage.parents.append(parent_version_id)
            model_version.lineage.append(parent_version_id)

            # Update parent's children
            if parent_version_id not in self._lineage:
                self._lineage[parent_version_id] = ModelLineage(
                    version_id=parent_version_id
                )
            self._lineage[parent_version_id].children.append(
                model_version.version_id
            )

        if model_version.training_data:
            lineage.training_datasets.append(model_version.training_data)

        self._lineage[model_version.version_id] = lineage

        return model_version

    def get_version(self, version_id: str) -> Optional[ModelVersionMLOps]:
        """Get a model version by ID.

        Args:
            version_id: Version identifier

        Returns:
            Model version if found, None otherwise
        """
        key = mv.lookup_key(version_id)
        version = self._versions.get(key) if key else None
        return version if type(version) is ModelVersionMLOps else None

    def get_latest_version(
        self, model_name: str
    ) -> Optional[ModelVersionMLOps]:
        """Get the latest version of a model.

        Args:
            model_name: Model name

        Returns:
            Latest version, or None if no versions
        """
        name = mv.identity(model_name)
        version_ids = [vid for vid in mv.text_list(
            self._models.get(name, []))
            if type(self._versions.get(vid)) is ModelVersionMLOps] \
            if name else []
        if not version_ids:
            return None
        latest = max(
            version_ids,
            key=lambda vid: mv.text(self._versions[vid].created_at),
        )
        return self._versions[latest]

    def get_production_version(
        self, model_name: str
    ) -> Optional[ModelVersionMLOps]:
        """Get the production version of a model.

        Args:
            model_name: Model name

        Returns:
            Production version, or None
        """
        name = mv.identity(model_name)
        version_id = mv.lookup_key(
            self._production_versions.get(name)) if name else None
        version = self._versions.get(version_id) if version_id else None
        if type(version) is not ModelVersionMLOps \
                or mv.enum_or(version.stage, ModelStage, None) \
                is not ModelStage.PRODUCTION:
            return None
        return version

    def list_models(self) -> List[str]:
        """List all registered model names.

        Returns:
            List of model names
        """
        return mv.text_list(list(self._models.keys()))

    def list_versions(
        self,
        model_name: str,
        *,
        stage: Optional[ModelStage] = None,
    ) -> List[ModelVersionMLOps]:
        """List versions of a model.

        Args:
            model_name: Model name
            stage: Filter by stage

        Returns:
            List of model versions
        """
        name = mv.identity(model_name)
        version_ids = mv.text_list(self._models.get(name, [])) if name else []
        versions = [self._versions[vid] for vid in version_ids
                    if type(self._versions.get(vid))
                    is ModelVersionMLOps]

        if stage is not None:
            judged_stage = mv.enum_or(stage, ModelStage, None)
            versions = [v for v in versions if judged_stage is not None
                        and mv.enum_or(v.stage, ModelStage, None)
                        is judged_stage]

        versions.sort(key=lambda v: mv.text(v.created_at), reverse=True)
        return versions

    # ------------------------------------------------------------------
    # Stage management
    # ------------------------------------------------------------------

    def _record_transition(self, version_id, from_stage, to_stage,
                             performed_by, reason):
        if type(self._transitions) is not list:
            self._transitions = []
        self._transitions.append(StageTransition(
            version_id=version_id, from_stage=from_stage,
            to_stage=to_stage, performed_by=mv.text(performed_by),
            reason=mv.text(reason)))
        if len(self._transitions) > 10000:
            del self._transitions[:-10000]

    def transition_stage(
        self,
        version_id: str,
        target_stage: ModelStage,
        *,
        performed_by: str = "",
        reason: str = "",
    ) -> Optional[ModelVersionMLOps]:
        """Transition a model version to a new stage.

        Archived is terminal (ValueError); production/staging are
        unique per model (the superseded holder demotes, recorded);
        a same-stage transition is an idempotent no-op.
        """
        target_stage = mv.enum_or_raise(
            target_stage, ModelStage, "target stage")
        key = mv.lookup_key(version_id)
        version = self._versions.get(key) if key else None
        if type(version) is not ModelVersionMLOps:
            return None
        from_stage = mv.enum_or(version.stage, ModelStage, ModelStage.NONE)
        if from_stage is ModelStage.ARCHIVED \
                and target_stage is not ModelStage.ARCHIVED:
            raise ValueError("archived model version is terminal")
        if from_stage is target_stage:
            version.stage = target_stage
            return version
        model_name = mv.identity(version.model_name)
        # Demote the current holder so production/staging stay unique.
        demote = {ModelStage.PRODUCTION: (
                      self._production_versions, ModelStage.STAGING),
                  ModelStage.STAGING: (
                      self._staging_versions, ModelStage.DEVELOPMENT)}
        if target_stage in demote and model_name:
            tracker, demoted_to = demote[target_stage]
            holder_id = mv.lookup_key(tracker.get(model_name)) \
                if type(tracker) is dict else None
            holder = self._versions.get(holder_id) if holder_id else None
            if holder_id and holder_id != key \
                    and type(holder) is ModelVersionMLOps \
                    and mv.enum_or(holder.stage, ModelStage, None) \
                    is target_stage:
                holder.stage = demoted_to
                self._record_transition(
                    holder_id, target_stage, demoted_to, performed_by,
                    f"Superseded by {key}")
                if demoted_to is ModelStage.STAGING:
                    self._staging_versions[model_name] = holder_id
        self._record_transition(key, from_stage, target_stage,
                                performed_by, reason)
        version.stage = target_stage
        if model_name:
            if self._production_versions.get(model_name) == key \
                    and target_stage is not ModelStage.PRODUCTION:
                del self._production_versions[model_name]
            if self._staging_versions.get(model_name) == key \
                    and target_stage is not ModelStage.STAGING:
                del self._staging_versions[model_name]
            if target_stage is ModelStage.PRODUCTION:
                self._production_versions[model_name] = key
            elif target_stage is ModelStage.STAGING:
                self._staging_versions[model_name] = key
        return version

    def promote_to_staging(
        self,
        version_id: str,
        *,
        performed_by: str = "",
        reason: str = "Promoted to staging",
    ) -> Optional[ModelVersionMLOps]:
        """Promote a version to staging.

        Args:
            version_id: Version identifier
            performed_by: Person performing the promotion
            reason: Reason for promotion

        Returns:
            Updated version
        """
        return self.transition_stage(
            version_id,
            ModelStage.STAGING,
            performed_by=performed_by,
            reason=reason,
        )

    def promote_to_production(
        self,
        version_id: str,
        *,
        performed_by: str = "",
        reason: str = "Promoted to production",
    ) -> Optional[ModelVersionMLOps]:
        """Promote a version to production.

        Args:
            version_id: Version identifier
            performed_by: Person performing the promotion
            reason: Reason for promotion

        Returns:
            Updated version
        """
        return self.transition_stage(
            version_id,
            ModelStage.PRODUCTION,
            performed_by=performed_by,
            reason=reason,
        )

    def rollback(
        self,
        model_name: str,
        *,
        performed_by: str = "",
        reason: str = "Rollback",
    ) -> Optional[ModelVersionMLOps]:
        """Rollback to the previous production version.

        Args:
            model_name: Model name
            performed_by: Person performing the rollback
            reason: Reason for rollback

        Returns:
            New production version, or None if rollback not possible
        """
        model_name = mv.identity(model_name)
        if not model_name:
            return None
        performed_by = mv.text(performed_by)
        reason = mv.text(reason, "Rollback")
        current_prod_id = mv.lookup_key(
            self._production_versions.get(model_name))
        if not current_prod_id:
            return None

        # Prefer the most recent previous production version (by
        # transition history); otherwise the newest version
        # registered before the current production one. A newer
        # never-promoted version is never a rollback target.
        all_versions = self.list_versions(model_name)
        by_id = {mv.identity(v.version_id): v for v in all_versions}
        candidates = [
            v for v in all_versions
            if mv.identity(v.version_id) != current_prod_id
            and mv.enum_or(v.stage, ModelStage, None)
            is not ModelStage.ARCHIVED
            and mv.enum_or(v.approval_status, MlopsApprovalStatus,
                           None) is not MlopsApprovalStatus.REJECTED
        ]
        if not candidates:
            return None
        candidate_ids = {mv.identity(v.version_id) for v in candidates}
        rollback_version = None
        transitions = self._transitions \
            if type(self._transitions) is list else []
        for transition in reversed(transitions[-10000:]):
            if type(transition) is not StageTransition:
                continue
            tid = mv.identity(transition.version_id)
            if tid in candidate_ids and mv.enum_or(
                    transition.to_stage, ModelStage, None) \
                    is ModelStage.PRODUCTION:
                rollback_version = by_id[tid]
                break
        if rollback_version is None:
            order = mv.text_list(self._models.get(model_name, []))
            current_index = order.index(current_prod_id) \
                if current_prod_id in order else len(order)
            earlier = [v for v in candidates
                       if mv.identity(v.version_id) in order
                       and order.index(mv.identity(v.version_id))
                       < current_index]
            if not earlier:
                return None
            rollback_version = max(
                earlier,
                key=lambda v: order.index(mv.identity(v.version_id)))

        # Archive current production
        self.transition_stage(
            current_prod_id,
            ModelStage.ARCHIVED,
            performed_by=performed_by,
            reason=f"Archived during rollback: {reason}",
        )

        # Promote rollback version to production
        self.transition_stage(
            mv.identity(rollback_version.version_id),
            ModelStage.PRODUCTION,
            performed_by=performed_by,
            reason=reason,
        )

        return rollback_version

    def get_transition_history(
        self, version_id: str
    ) -> List[StageTransition]:
        """Get the stage transition history for a version.

        Args:
            version_id: Version identifier

        Returns:
            List of transitions, oldest first
        """
        key = mv.lookup_key(version_id)
        transitions = self._transitions \
            if type(self._transitions) is list else []
        return [t for t in transitions[-10000:]
                if key and type(t) is StageTransition
                and mv.identity(t.version_id) == key]

    # ------------------------------------------------------------------
    # Approval workflow
    # ------------------------------------------------------------------

    _TERMINAL_APPROVAL = (
        MlopsApprovalStatus.APPROVED, MlopsApprovalStatus.REJECTED,
        MlopsApprovalStatus.REVOKED)

    def _decidable_request(self, request_id, actor):
        """Pending/reviewing request the actor may decide, else None.

        Terminal requests never revive; when an approver is
        assigned, only that approver may review/decide.
        """
        key = mv.lookup_key(request_id)
        request = self._approvals.get(key) if key else None
        if type(request) is not MlopsApprovalRequest:
            return None
        status = mv.enum_or(request.status, MlopsApprovalStatus, None)
        if status not in (MlopsApprovalStatus.PENDING,
                          MlopsApprovalStatus.REVIEWING):
            return None
        assigned = mv.text(request.approver)
        if assigned and mv.text(actor) != assigned:
            return None
        return request

    @staticmethod
    def _append_comment(request, author, text, kind, timestamp):
        if type(request.comments) is not list:
            request.comments = []
        request.comments.append({
            "author": mv.text(author), "text": mv.text(text),
            "timestamp": timestamp, "type": kind})
        if len(request.comments) > 1000:
            del request.comments[:-1000]

    def request_approval(
        self,
        version_id: str,
        *,
        requester: str = "",
        approver: str = "",
    ) -> Optional[MlopsApprovalRequest]:
        """Request approval for a model version.

        Args:
            version_id: Version identifier
            requester: Person requesting approval
            approver: Assigned approver

        Returns:
            Created approval request, or None if version not found
        """
        key = mv.lookup_key(version_id)
        version = self._versions.get(key) if key else None
        if type(version) is not ModelVersionMLOps:
            return None
        if mv.enum_or(version.approval_status, MlopsApprovalStatus,
                      None) in self._TERMINAL_APPROVAL:
            return None
        approvals = self._approvals \
            if type(self._approvals) is dict else {}
        for existing in list(approvals.values())[:10000]:
            if type(existing) is MlopsApprovalRequest \
                    and mv.identity(existing.version_id) == key \
                    and mv.enum_or(existing.status,
                                   MlopsApprovalStatus, None) in (
                        MlopsApprovalStatus.PENDING,
                        MlopsApprovalStatus.REVIEWING):
                return existing
        if len(approvals) >= 10000:
            return None

        request = MlopsApprovalRequest(
            version_id=key,
            requester=mv.text(requester),
            approver=mv.text(approver),
            status=MlopsApprovalStatus.PENDING,
        )

        self._approvals[request.request_id] = request
        version.approval_status = MlopsApprovalStatus.PENDING

        return request

    def review_approval(
        self,
        request_id: str,
        *,
        reviewer: str = "",
        comments: str = "",
    ) -> Optional[MlopsApprovalRequest]:
        """Mark an approval request as being reviewed.

        Args:
            request_id: Request identifier
            reviewer: Reviewer identifier
            comments: Review comments

        Returns:
            Updated approval request
        """
        request = self._decidable_request(request_id, reviewer)
        if request is None:
            key = mv.lookup_key(request_id)
            existing = self._approvals.get(key) if key else None
            return existing if type(existing) \
                is MlopsApprovalRequest else None
        request.status = MlopsApprovalStatus.REVIEWING
        self._append_comment(
            request, reviewer, comments, "review_start",
            datetime.now(timezone.utc).isoformat())
        version = self._versions.get(mv.lookup_key(request.version_id))
        if type(version) is ModelVersionMLOps:
            version.approval_status = MlopsApprovalStatus.REVIEWING
        return request

    def approve_version(
        self,
        request_id: str,
        *,
        approver: str = "",
        comments: str = "",
    ) -> Optional[MlopsApprovalRequest]:
        """Approve a model version.

        Args:
            request_id: Approval request ID
            approver: Approver identifier
            comments: Approval comments

        Returns:
            Updated approval request
        """
        request = self._decidable_request(request_id, approver)
        if request is None:
            key = mv.lookup_key(request_id)
            existing = self._approvals.get(key) if key else None
            return existing if type(existing) \
                is MlopsApprovalRequest else None
        request.status = MlopsApprovalStatus.APPROVED
        request.decision = "approved"
        request.resolved_at = datetime.now(timezone.utc).isoformat()
        self._append_comment(request, approver, comments, "approval",
                             request.resolved_at)
        version = self._versions.get(mv.lookup_key(request.version_id))
        if type(version) is ModelVersionMLOps:
            version.approval_status = MlopsApprovalStatus.APPROVED
            version.approved_by = mv.text(approver)
            version.approved_at = request.resolved_at

        return request

    def reject_version(
        self,
        request_id: str,
        *,
        approver: str = "",
        reason: str = "",
    ) -> Optional[MlopsApprovalRequest]:
        """Reject a model version.

        Args:
            request_id: Approval request ID
            approver: Approver identifier
            reason: Rejection reason

        Returns:
            Updated approval request
        """
        request = self._decidable_request(request_id, approver)
        if request is None:
            key = mv.lookup_key(request_id)
            existing = self._approvals.get(key) if key else None
            return existing if type(existing) \
                is MlopsApprovalRequest else None
        request.status = MlopsApprovalStatus.REJECTED
        request.decision = "rejected"
        request.resolved_at = datetime.now(timezone.utc).isoformat()
        self._append_comment(request, approver, reason, "rejection",
                             request.resolved_at)
        version = self._versions.get(mv.lookup_key(request.version_id))
        if type(version) is ModelVersionMLOps:
            version.approval_status = MlopsApprovalStatus.REJECTED
            version.approved_by = None
            version.approved_at = None
        return request

    # ------------------------------------------------------------------
    # Lineage tracking
    # ------------------------------------------------------------------

    def get_lineage(self, version_id: str) -> Optional[ModelLineage]:
        """Get lineage information for a version.

        Args:
            version_id: Version identifier

        Returns:
            Lineage information, or None if not found
        """
        key = mv.lookup_key(version_id)
        lineage = self._lineage.get(key) if key else None
        return lineage if type(lineage) is ModelLineage else None

    def get_full_lineage_tree(self, version_id: str) -> Dict[str, Any]:
        """Nested lineage tree, iterative and node-capped.

        A deep or cyclic child chain never RecursionErrors or
        expands without bound; tampered rows read not_found.
        """
        version_id = mv.lookup_key(version_id)
        version = self._versions.get(version_id) if version_id else None
        if type(version) is not ModelVersionMLOps:
            return {}

        def node_for(vid):
            v = self._versions.get(vid)
            if type(v) is not ModelVersionMLOps:
                return {"version_id": vid, "not_found": True,
                        "children": []}
            return {
                "version_id": vid,
                "model_name": mv.identity(v.model_name),
                "version": mv.identity(v.version),
                "stage": mv.enum_text(v.stage, ModelStage),
                "children": [],
            }

        root = node_for(version_id)
        budget = [1000]
        stack = [(version_id, root, frozenset({version_id}))]
        while stack and budget[0] > 0:
            vid, node, path = stack.pop()
            lineage = self._lineage.get(vid)
            if type(lineage) is not ModelLineage:
                continue
            for child_id in mv.text_list(lineage.children):
                if budget[0] <= 0:
                    break
                budget[0] -= 1
                if child_id in path:
                    node["children"].append({
                        "version_id": child_id,
                        "error": "circular_reference", "children": []})
                    continue
                child_node = node_for(child_id)
                node["children"].append(child_node)
                stack.append((child_id, child_node, path | {child_id}))
        return root

    # ------------------------------------------------------------------
    # Performance monitoring
    # ------------------------------------------------------------------

    def update_metrics(
        self,
        version_id: str,
        metrics: Dict[str, float],
    ) -> Optional[ModelVersionMLOps]:
        """Update performance metrics for a version.

        Args:
            version_id: Version identifier
            metrics: Dictionary of metric_name -> value

        Returns:
            Updated model version
        """
        judged = mv.metric_map(metrics)
        key = mv.lookup_key(version_id)
        version = self._versions.get(key) if key else None
        if type(version) is not ModelVersionMLOps:
            return None

        current = mv.metric_map(version.metrics) \
            if type(version.metrics) is dict else {}
        current.update(judged)
        version.metrics = current
        return version

    def compare_versions(
        self,
        model_name: str,
        *,
        metric: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Compare all versions of a model.

        Args:
            model_name: Model name
            metric: Specific metric to compare (None = all)

        Returns:
            Comparison data
        """
        model_name = mv.identity(model_name)
        versions = self.list_versions(model_name)
        if not versions:
            return {"model": model_name, "versions": {}}

        comparison: Dict[str, Any] = {"model": model_name, "versions": {}}

        for version in versions:
            version_data = {
                "version": mv.identity(version.version),
                "stage": mv.enum_text(version.stage, ModelStage),
                "created_at": mv.text(version.created_at),
                "metrics": mv.metric_map(version.metrics)
                if type(version.metrics) is dict else {},
            }
            judged_id = mv.identity(version.version_id)
            if judged_id:
                comparison["versions"][judged_id] = version_data

        # Find best version for each metric
        all_metrics: Set[str] = set()
        for v in versions:
            if type(v.metrics) is dict:
                all_metrics.update(mv.metric_map(v.metrics).keys())

        comparison["best_by_metric"] = {}
        for metric_name in all_metrics:
            if metric is not None and metric_name != mv.identity(metric):
                continue
            candidates = [
                (mv.metric_map(v.metrics)[metric_name], v)
                for v in versions
                if isinstance(v.metrics, dict)
                and metric_name in mv.metric_map(v.metrics)]
            if not candidates:
                continue
            best_value, best = max(candidates, key=lambda pair: pair[0])
            comparison["best_by_metric"][metric_name] = {
                "version_id": mv.identity(best.version_id),
                "version": mv.identity(best.version),
                "value": best_value,
            }

        return comparison

    # ------------------------------------------------------------------
    # Statistics
    # ------------------------------------------------------------------

    def get_stats(self) -> Dict[str, Any]:
        """Registry statistics over exact rows only."""
        versions = [v for v in list(self._versions.values())[:10000]
                    if type(v) is ModelVersionMLOps] \
            if type(self._versions) is dict else []
        stage_counts: Dict[str, int] = {}
        for v in versions:
            key = mv.enum_text(v.stage, ModelStage)
            stage_counts[key] = stage_counts.get(key, 0) + 1
        approvals = list(self._approvals.values())[:10000] \
            if type(self._approvals) is dict else []
        transitions = self._transitions \
            if type(self._transitions) is list else []
        return {
            "models": len(mv.text_list(list(self._models.keys())))
            if type(self._models) is dict else 0,
            "total_versions": len(versions),
            "versions_by_stage": stage_counts,
            "production_models": sum(
                1 for v in versions
                if mv.enum_or(v.stage, ModelStage, None)
                is ModelStage.PRODUCTION),
            "staging_models": sum(
                1 for v in versions
                if mv.enum_or(v.stage, ModelStage, None)
                is ModelStage.STAGING),
            "approvals_pending": sum(
                1 for a in approvals
                if type(a) is MlopsApprovalRequest
                and mv.enum_or(a.status, MlopsApprovalStatus, None)
                is MlopsApprovalStatus.PENDING),
            "total_transitions": sum(
                1 for t in transitions[-10000:]
                if type(t) is StageTransition),
        }

    def __repr__(self) -> str:
        return (
            f"MLOpsModelRegistry(models={len(self._models)}, "
            f"versions={len(self._versions)})"
        )
