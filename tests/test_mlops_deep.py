"""Deep tests for src.mlops.

Covers:
- MLOpsModelRegistry: versions, staging, approval workflow, rollback, lineage
"""

import pytest

from src.mlops.model_registry_mlops import (
    MlopsApprovalStatus,
    MLOpsModelRegistry,
    ModelStage,
)


# ----------------------------------------------------------------------


# ----------------------------------------------------------------------
# MLOps model registry
# ----------------------------------------------------------------------


class TestMLOpsModelRegistry:
    def test_register_and_get_version(self):
        reg = MLOpsModelRegistry()
        v = reg.register_version("model-a", "1.0.0", metrics={"acc": 0.9}, created_by="dev")
        assert v.model_name == "model-a"
        assert v.stage == ModelStage.NONE
        assert reg.get_version(v.version_id) is v

    def test_get_latest_version(self):
        import time as _time

        reg = MLOpsModelRegistry()
        reg.register_version("model-a", "1.0.0")
        _time.sleep(0.02)  # ensure distinct created_at on low-resolution clocks
        v2 = reg.register_version("model-a", "2.0.0")
        assert reg.get_latest_version("model-a").version_id == v2.version_id

    def test_list_models_and_versions(self):
        reg = MLOpsModelRegistry()
        reg.register_version("model-a", "1.0.0")
        reg.register_version("model-a", "1.1.0")
        reg.register_version("model-b", "1.0.0")
        assert set(reg.list_models()) == {"model-a", "model-b"}
        assert len(reg.list_versions("model-a")) == 2

    def test_promote_to_staging_and_production(self):
        reg = MLOpsModelRegistry()
        v = reg.register_version("model-a", "1.0.0")
        staged = reg.promote_to_staging(v.version_id, performed_by="ops")
        assert staged.stage == ModelStage.STAGING
        prod = reg.promote_to_production(v.version_id, performed_by="ops")
        assert prod.stage == ModelStage.PRODUCTION
        assert prod.is_production
        assert reg.get_production_version("model-a").version_id == v.version_id

    def test_transition_stage_records_history(self):
        reg = MLOpsModelRegistry()
        v = reg.register_version("model-a", "1.0.0")
        reg.transition_stage(v.version_id, ModelStage.STAGING, performed_by="ops", reason="ready")
        history = reg.get_transition_history(v.version_id)
        assert len(history) == 1
        assert history[0].to_stage == ModelStage.STAGING

    def test_rollback_restores_previous_production(self):
        reg = MLOpsModelRegistry()
        v1 = reg.register_version("model-a", "1.0.0")
        reg.promote_to_production(v1.version_id)
        v2 = reg.register_version("model-a", "2.0.0")
        reg.promote_to_production(v2.version_id)
        rolled_back = reg.rollback("model-a", performed_by="ops", reason="bad metrics")
        assert rolled_back is not None
        assert rolled_back.version_id == v1.version_id
        assert reg.get_version(v2.version_id).stage == ModelStage.ARCHIVED

    def test_approval_workflow(self):
        reg = MLOpsModelRegistry()
        v = reg.register_version("model-a", "1.0.0")
        req = reg.request_approval(v.version_id, requester="dev", approver="lead")
        assert req.status == MlopsApprovalStatus.PENDING
        approved = reg.approve_version(req.request_id, approver="lead", comments="lgtm")
        assert approved.status == MlopsApprovalStatus.APPROVED
        assert reg.get_version(v.version_id).is_approved

    def test_rejection_workflow(self):
        reg = MLOpsModelRegistry()
        v = reg.register_version("model-a", "1.0.0")
        req = reg.request_approval(v.version_id, requester="dev", approver="lead")
        rejected = reg.reject_version(req.request_id, approver="lead", reason="not ready")
        assert rejected.status == MlopsApprovalStatus.REJECTED
        assert not reg.get_version(v.version_id).is_approved

    def test_lineage_parent_child(self):
        reg = MLOpsModelRegistry()
        parent = reg.register_version("model-a", "1.0.0")
        child = reg.register_version("model-a", "1.1.0", parent_version_id=parent.version_id)
        lineage = reg.get_lineage(child.version_id)
        assert parent.version_id in lineage.parents
        tree = reg.get_full_lineage_tree(child.version_id)
        assert tree is not None

    def test_update_metrics(self):
        reg = MLOpsModelRegistry()
        v = reg.register_version("model-a", "1.0.0", metrics={"acc": 0.8})
        reg.update_metrics(v.version_id, {"acc": 0.85, "f1": 0.8})
        updated = reg.get_version(v.version_id)
        assert updated.metrics["acc"] == 0.85
        assert updated.metrics["f1"] == 0.8

    def test_compare_versions(self):
        reg = MLOpsModelRegistry()
        v1 = reg.register_version("model-a", "1.0.0", metrics={"acc": 0.8})
        v2 = reg.register_version("model-a", "2.0.0", metrics={"acc": 0.9})
        comparison = reg.compare_versions("model-a", metric="acc")
        assert comparison["model"] == "model-a"
        assert len(comparison["versions"]) == 2

    def test_get_stats(self):
        reg = MLOpsModelRegistry()
        reg.register_version("model-a", "1.0.0")
        stats = reg.get_stats()
        assert stats["models"] == 1
        assert stats["total_versions"] == 1


# ----------------------------------------------------------------------
# Monitoring: statistical functions
# ----------------------------------------------------------------------
