import math

import pytest

from src.mlops.model_registry_mlops import MLOpsModelRegistry, ModelStage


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


