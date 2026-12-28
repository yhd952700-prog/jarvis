"""mlops-check-b guards: terminal revival, stage uniqueness,
rollback target, deep lineage, tampered rows, feature type shapes.
Probe-verified defects; judged surfaces of mlops-check 20261226,
experiment-check-b, monitor/latency not redone.
"""
import pytest

from src.mlops.experiment_tracker import ExperimentTracker, RunStatus
from src.mlops.feature_store import (
    FeatureDefinition,
    FeatureStore,
    FeatureType,
    FeatureValue,
)
from src.mlops.model_registry_mlops import (
    MLOpsModelRegistry,
    MlopsApprovalStatus,
    ModelStage,
    ModelVersionMLOps,
)

SECRET = "sk-1234567890abcdef"


class Evil:
    def __eq__(self, other):
        return True

    __hash__ = object.__hash__


def test_approval_terminal_and_assigned_approver():
    reg = MLOpsModelRegistry()
    v = reg.register_version("m", "1")
    req = reg.request_approval(v.version_id, approver="alice")
    # duplicate pending request is the same request, not a second card
    assert reg.request_approval(v.version_id, approver="alice") is req
    # only the assigned approver may decide
    reg.approve_version(req.request_id, approver="mallory")
    assert req.status is MlopsApprovalStatus.PENDING
    reg.reject_version(req.request_id, approver="alice", reason="no")
    assert req.status is MlopsApprovalStatus.REJECTED
    # terminal: approve/review/reject never revive or flip it
    reg.approve_version(req.request_id, approver="alice")
    reg.review_approval(req.request_id, reviewer="alice")
    assert req.status is MlopsApprovalStatus.REJECTED
    assert req.decision == "rejected"
    assert v.approval_status is MlopsApprovalStatus.REJECTED
    assert not v.is_approved
    # a fresh request cannot reset a terminal version to pending
    assert reg.request_approval(v.version_id, approver="alice") is None
    assert v.approval_status is MlopsApprovalStatus.REJECTED


def test_stage_uniqueness_archived_terminal_and_rollback_target():
    reg = MLOpsModelRegistry()
    a = reg.register_version("m", "1")
    b = reg.register_version("m", "2")
    c = reg.register_version("m", "3")
    reg.promote_to_production(a.version_id)
    reg.promote_to_production(b.version_id)
    # exactly one production version; the superseded one demotes
    prod = [v for v in reg.list_versions("m")
            if v.stage is ModelStage.PRODUCTION]
    assert [v.version for v in prod] == ["2"]
    assert a.stage is ModelStage.STAGING
    # rollback returns to the previous production, never a newer
    # never-promoted development version
    rolled = reg.rollback("m")
    assert rolled is not None and rolled.version == "1"
    assert b.stage is ModelStage.ARCHIVED
    # archived is terminal
    with pytest.raises(ValueError):
        reg.promote_to_production(b.version_id)
    assert b.stage is ModelStage.ARCHIVED
    assert c.stage is ModelStage.NONE


def test_registry_tampered_rows_and_deep_lineage():
    v = ModelVersionMLOps(model_name="m")
    v.approval_status = Evil()
    v.stage = Evil()
    assert v.is_approved is False
    assert v.is_production is False

    reg = MLOpsModelRegistry()
    good = reg.register_version("m", "1", metrics={"acc": 0.9})
    good.version_id = {"api_key": SECRET}
    compared = reg.compare_versions("m")
    assert SECRET not in repr(compared)
    reg._versions["junk"] = object()
    reg._transitions.append(object())
    stats = reg.get_stats()
    assert stats["total_versions"] == 1
    assert reg.get_transition_history(good.version_id) == []

    reg = MLOpsModelRegistry()
    prev = None
    first = None
    for i in range(3000):
        ver = reg.register_version("m", str(i), parent_version_id=prev)
        if first is None:
            first = ver
        prev = ver.version_id
    tree = reg.get_full_lineage_tree(first.version_id)  # no RecursionError
    assert tree["version_id"] == first.version_id


def test_run_terminal_log_and_delete_cascade():
    tracker = ExperimentTracker()
    exp = tracker.create_experiment("exp")
    run = tracker.start_run("exp")
    tracker.end_run(run.run_id, status=RunStatus.COMPLETED)
    # terminal run: no re-end flip, no late logging
    tracker.end_run(run.run_id, status=RunStatus.FAILED)
    assert run.status is RunStatus.COMPLETED
    tracker.log_metric("acc", 0.5, run_id=run.run_id)
    tracker.log_param("lr", 0.1, run_id=run.run_id)
    with pytest.raises(ValueError):
        tracker.log_artifact("a", "/tmp/a", run_id=run.run_id)
    assert run.metrics == {} and run.hyperparameters == {}
    assert run.artifacts == []
    with pytest.raises(ValueError):
        tracker.end_run(run.run_id, status=RunStatus.RUNNING)
    run.status = Evil()
    assert run.is_running is False
    assert run.is_finished is False

    tracker = ExperimentTracker()
    exp = tracker.create_experiment("x")
    run = tracker.start_run("x")
    assert tracker.delete_experiment(exp.experiment_id) is True
    assert tracker.get_run(run.run_id) is None
    assert tracker.get_stats()["total_runs"] == 0
    assert tracker.get_stats()["active_run"] is None


def test_feature_type_validation_shapes():
    cases = [
        (FeatureType.TEXT, {"api_key": SECRET}, False),
        (FeatureType.TEXT, SECRET, False),
        (FeatureType.TEXT, "hello", True),
        (FeatureType.EMBEDDING, [0.1, float("nan")], False),
        (FeatureType.EMBEDDING, [0.1, 0.2], True),
        (FeatureType.EMBEDDING, "abc", False),
        (FeatureType.LIST, {"api_key": SECRET}, False),
        (FeatureType.LIST, [1, SECRET], False),
        (FeatureType.LIST, [1, "ok"], True),
        (FeatureType.MAP, {"api_key": SECRET}, False),
        (FeatureType.MAP, {"k": 1}, True),
        (FeatureType.DATETIME, "not-a-date", False),
        (FeatureType.DATETIME, "2026-12-27T00:00:00+00:00", True),
        (FeatureType.BOOLEAN, "false", False),
    ]
    for ftype, value, expected in cases:
        definition = FeatureDefinition(feature_name="g", feature_type=ftype)
        valid, _errors = definition.validate(value)
        assert valid is expected, (ftype, value)


def test_feature_store_tampered_and_offline_bounds():
    store = FeatureStore(cache_max_entries=2)
    store.register_feature(
        FeatureDefinition(feature_name="f1",
                          feature_type=FeatureType.NUMERIC))
    # duplicate registration never silently retypes the feature
    store.register_feature(
        FeatureDefinition(feature_name="f1", feature_type=FeatureType.TEXT))
    assert store.get_feature_definition("f1").feature_type \
        is FeatureType.NUMERIC
    # subclass definition with property hooks is not a definition
    class EvilDef(FeatureDefinition):
        @property
        def feature_name(self):  # type: ignore[override]
            return SECRET

    with pytest.raises(TypeError):
        store.register_feature(object.__new__(EvilDef))
    # tampered rows never list/count
    store._features["junk"] = object()
    assert [f.feature_name for f in store.list_features()] == ["f1"]
    assert store.get_stats()["features_defined"] == 1
    # offline write respects the cache bound and exact shapes
    written = store.write_offline_features(
        {f"e{i}": {"f1": float(i)} for i in range(10)}, ["f1"])
    assert written == 10
    assert len(store._online_store) <= 2
    # tampered cached secret value never serves offline
    store._online_store["e0:f1"] = FeatureValue(
        feature_name="f1", entity_key="e0", value=SECRET)
    store._online_store["e0:f1"].value = {"api_key": SECRET}
    offline = store.get_offline_features(["f1"], ["e0"])
    assert SECRET not in repr(offline)
    # deep lineage graph does not recurse
    prev = None
    for i in range(3000):
        name = f"chain{i}"
        store.register_feature(
            FeatureDefinition(feature_name=name),
            input_features=[prev] if prev else None)
        prev = name
    graph = store.get_lineage_graph(prev)
    assert graph["feature_name"] == prev
