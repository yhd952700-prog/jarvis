import math

import pytest

from src.mlops.experiment import MlopsExperiment, TrainingJob
from src.mlops.experiment_tracker import ExperimentTracker, RunStatus
from src.mlops.feature_store import (
    FeatureDefinition,
    FeatureStore,
    FeatureType,
    FeatureValue,
)
from src.mlops.model_registry import FeedbackModelRegistry
from src.mlops.model_registry_mlops import MLOpsModelRegistry, ModelStage
from src.mlops.trainer import Trainer


def test_tracker_identity_tags_and_lookups_fail_closed():
    t = ExperimentTracker()
    with pytest.raises((TypeError, ValueError)):
        t.create_experiment({"token": "x"})
    exp = t.create_experiment("exp", tags="nlp", created_by={"k": 1})
    assert exp.tags == ["nlp"] and exp.created_by == ""
    assert list(t._tag_index) == ["nlp"]
    assert [e.experiment_id for e in t.list_experiments(tags="nlp")] == [
        exp.experiment_id]
    assert t.get_experiment({"x": 1}) is None
    assert t.get_experiment_by_name({"x": 1}) is None
    assert t.delete_experiment({"x": 1}) is False
    with pytest.raises((TypeError, ValueError)):
        ExperimentTracker(tracking_dir={"x": 1})
    run = t.start_run("exp", run_name={"x": 1}, tags="tune",
                      parent_run_id={"x": 1})
    assert run.tags == ["tune"] and run.parent_run_id is None
    assert "token" not in run.name
    assert t.get_run({"x": 1}) is None
    assert t.list_runs(tags="tune") == [run]
    assert t.list_runs(status="running") == [run]
    assert t.list_runs(status={"x": 1}) == []


def test_tracker_params_metrics_artifact_and_compare_judged():
    t = ExperimentTracker()
    run = t.start_run("exp")
    with pytest.raises(TypeError):
        t.log_params([("lr", 0.1)])
    t.log_params({"lr": 0.1, "bad": float("nan"),
                  ("k",): {"token": "x"}, "cfg": {"depth": 3}})
    assert run.hyperparameters == {"lr": 0.1, "cfg": {"depth": 3}}
    for name, value in [({"t": 1}, 1.0), ("loss", float("nan")),
                        ("loss", "0.5"), ("loss", True)]:
        with pytest.raises((TypeError, ValueError)):
            t.log_metric(name, value)
    with pytest.raises((TypeError, ValueError)):
        t.log_metric("loss", 0.5, step="x")
    with pytest.raises(TypeError):
        t.log_metrics([("loss", 0.5)])
    t.log_metric("loss", 0.5, step=1)
    # bare run id is one run, tampered rows never crash compare/stats
    run.status = "completed"
    run.metrics["loss"].append(type(run.metrics["loss"][0])(
        metric_name="loss", value=float("inf")))
    cmp = t.compare_runs(run.run_id)
    assert cmp["runs"][run.run_id]["status"] == "completed"
    assert cmp["runs"][run.run_id]["metrics"]["loss"]["latest"] == 0.5
    assert cmp["best_runs"]["loss"]["value"] == 0.5
    assert t.get_stats()["runs_by_status"] == {"completed": 1}
    with pytest.raises((TypeError, ValueError)):
        t.log_artifact({"t": 1}, {"p": 1}, artifact_type="model",
                       metadata=[1])
    art = t.log_artifact("model", "/nonexistent/model.bin",
                         artifact_type="model", metadata={"token": "x"})
    assert art.artifact_type.value == "model"
    assert "token" not in str(t.get_reproduction_config(run.run_id))


def test_tracker_end_status_and_hierarchy_cycle():
    t = ExperimentTracker()
    run = t.start_run("exp")
    ended = t.end_run(run.run_id, status="completed")
    assert ended.status is RunStatus.COMPLETED and ended.is_finished
    with pytest.raises((TypeError, ValueError)):
        t.end_run(run.run_id, status="done")
    run.parent_run_id = run.run_id
    run.child_run_ids = [run.run_id, {"x": 1}]
    hier = t.get_run_hierarchy(run.run_id)
    assert hier["parent_chain"] == [run.run_id]
    assert hier["children"][0]["run_id"] == run.run_id
    assert t.get_run_hierarchy({"x": 1}) == {}


def test_feature_definition_and_validate_judged():
    with pytest.raises((TypeError, ValueError)):
        FeatureDefinition({"token": 1})
    d = FeatureDefinition("age", feature_type="numeric",
                          valid_range=(120, 0), ttl_seconds="x",
                          tags="core", owners="ops")
    assert d.feature_type is FeatureType.NUMERIC
    assert d.valid_range == (0.0, 120.0)
    assert d.ttl_seconds == 3600 and d.tags == ["core"]
    assert d.owners == ["ops"]
    ranged = FeatureDefinition("n", valid_range=(0, 1))
    for bad in [float("nan"), float("inf"), True, "0.5", {"x": 1}]:
        ok, errors = ranged.validate(bad)
        assert not ok and "token" not in str(errors)
    cat = FeatureDefinition("c", FeatureType.CATEGORICAL,
                            valid_categories=["a", {"token": 1}])
    ok, errors = cat.validate({"token": 1})
    assert not ok and "token" not in str(errors)
    assert cat.valid_categories == ["a"]


def test_feature_store_shapes_fail_closed():
    store = FeatureStore(cache_max_entries="x")
    with pytest.raises(TypeError):
        store.register_feature("nope")
    store.register_feature(FeatureDefinition("age", default_value=3))
    with pytest.raises(TypeError):
        store.register_feature(FeatureDefinition("z"), computer=123)
    assert store.get_feature({"x": 1}, "u") is None
    assert store.get_feature("age", {"x": 1}) is None
    assert list(store.get_features("age", "u")) == ["age"]
    assert store.get_offline_features("age", "u1") == {"u1": {"age": None}}
    with pytest.raises(TypeError):
        store.write_offline_features([1], ["age"])
    assert store.write_offline_features(
        {"u": {"age": float("nan")}, ("x",): {"age": 1}}, "age") == 0
    view = store.create_view("v", "age", tags="core")
    assert view.feature_names == ["age"] and view.tags == ["core"]
    with pytest.raises(TypeError):
        store.validate_features([("age", 1)])
    assert store.validate_features({("k",): 1}) == {}
    store._online_store["u:age"] = FeatureValue(
        "age", "u", 1, expires_at={"x": 1})
    got = store.get_feature("age", "u")
    assert got is not None and got.value == 3  # garbage cache dropped, recomputed
    assert store.invalidate_feature({"x": 1}) == 0
    assert store.get_lineage_graph({"x": 1}) == {}


def test_registry_shapes_stage_metrics_approval_judged():
    reg = MLOpsModelRegistry()
    with pytest.raises((TypeError, ValueError)):
        reg.register_version({"token": 1}, "1")
    v = reg.register_version(
        "mod", "1", metrics={"acc": 0.9, "bad": float("nan"),
                             "s": "x"}, artifacts="model.bin",
        created_by={"t": 1}, metadata={"token": "x"})
    assert v.metrics == {"acc": 0.9} and v.artifacts == ["model.bin"]
    assert v.created_by == "" and "token" not in str(v.metadata)
    assert reg.get_version({"x": 1}) is None
    assert reg.get_latest_version({"x": 1}) is None
    moved = reg.transition_stage(v.version_id, "staging",
                                 performed_by={"t": 1}, reason=["x"])
    assert moved.stage is ModelStage.STAGING
    assert reg._transitions[-1].performed_by == ""
    with pytest.raises((TypeError, ValueError)):
        reg.transition_stage(v.version_id, "outer-space")
    with pytest.raises(TypeError):
        reg.update_metrics(v.version_id, [("acc", 1)])
    reg.update_metrics(v.version_id, {"acc": float("inf"), "f1": 0.8})
    assert v.metrics == {"acc": 0.9, "f1": 0.8}
    cmp = reg.compare_versions("mod")
    assert cmp["best_by_metric"]["acc"]["value"] == 0.9
    assert math.isfinite(cmp["best_by_metric"]["f1"]["value"])
    req = reg.request_approval(v.version_id, requester={"t": 1},
                               approver=["a"])
    assert req.requester == "" and req.approver == ""
    reg.approve_version(req.request_id, approver={"t": 1},
                        comments={"token": "x"})
    assert v.approved_by == "" and "token" not in str(req.comments)
    v.stage = "staging"  # tampered stored stage reads, never crashes
    assert reg.get_stats()["versions_by_stage"] == {"staging": 1}
    assert reg.compare_versions("mod")["versions"][v.version_id][
        "stage"] == "staging"
    reg._lineage[v.version_id].children = [v.version_id, {"x": 1}]
    tree = reg.get_full_lineage_tree(v.version_id)
    assert tree["children"][0].get("error") == "circular_reference"


def test_lightweight_experiment_trainer_feedback_judged():
    with pytest.raises((TypeError, ValueError)):
        MlopsExperiment(experiment_id={"token": 1})
    exp = MlopsExperiment(name=["a"], version={"v": 1})
    assert exp.name == "" and exp.version == "v1"
    result = TrainingJob(exp).run()
    assert result["model_version"] == "vv1"
    with pytest.raises(TypeError):
        TrainingJob("nope")
    with pytest.raises(TypeError):
        Trainer().train(None)
    trained = Trainer().train(exp)
    assert trained["experiment_id"] == exp.experiment_id
    reg = FeedbackModelRegistry()
    with pytest.raises((TypeError, ValueError)):
        reg.register({"token": 1}, {"acc": 0.9})
    model = reg.register("v1", {"acc": 0.9, "bad": float("nan")})
    assert model.metrics == {"acc": 0.9}
    assert reg.get({"x": 1}) is None
    assert reg.list_versions() == ["v1"]
    assert "nan" not in repr(model)
