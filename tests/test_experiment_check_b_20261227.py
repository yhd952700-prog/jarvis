"""Experiment-check-b guard: residual exact/secret/unbounded shapes."""
import os
import time

import pytest

from src.ai.evolution import EvolutionEngine
from src.common import experiment_value as ev
from src.common import mlops_value as mv
from src.mlops.experiment import MlopsExperiment, TrainingJob
from src.mlops.experiment_tracker import (
    Artifact, Experiment, ExperimentRun, ExperimentTracker, MetricLog,
    RunStatus,
)
from src.mlops.trainer import Trainer

SECRET = "sk-" + "A" * 40


class EvilStr(str):
    def strip(self, *a):
        return SECRET

    def lower(self, *a):
        return "preference"


class EvilFloat(float):
    def __float__(self):
        return 999.0


class EvilInt(int):
    def __index__(self):
        return 999


class EvilList(list):
    def __iter__(self):
        return iter([SECRET, "tag"])


class EvilDict(dict):
    def items(self):
        return [("acc", 999.0)]


class EvilEq(str):
    def __eq__(self, other):
        return True

    __hash__ = str.__hash__


def test_huge_and_evil_numbers_never_crash_or_fake_metric():
    assert ev.observed_or_none(10 ** 400) is None
    assert mv.finite_or_none(10 ** 400) is None
    assert mv.finite_or_none(EvilFloat(1.0)) is None
    with pytest.raises(ValueError):
        mv.metric_or_raise(10 ** 400)
    eng = EvolutionEngine()
    with pytest.raises(ValueError):
        eng.propose("d", 10 ** 400, "c")
    exp_id = eng.propose("d", 1.0, "c", category="preference")
    with pytest.raises(ValueError):
        eng.benchmark(exp_id, 10 ** 400)
    tracker = ExperimentTracker()
    run = tracker.start_run("exp")
    with pytest.raises(ValueError):
        tracker.log_metric("acc", EvilFloat(0.5))
    tracker.log_metric("acc", 0.5)
    run.metrics["acc"][0].value = 10 ** 400
    assert run.get_latest_metric("acc") is None
    assert run.get_metric_values("acc") == []
    with pytest.raises((TypeError, ValueError)):
        mv.step_int(EvilInt(1), "step")
    assert mv.count_or(EvilInt(1), 0) == 0
    assert mv.shape_list([EvilInt(3)]) is None
    assert mv.enum_or(EvilEq("bogus"), RunStatus, None) is None


def test_secret_bidi_and_evil_text_never_rides():
    assert mv.identity(SECRET) == ""
    assert mv.identity("/tmp/" + SECRET) == ""
    assert mv.identity("a\u202eb") == ""
    assert mv.text(SECRET) == ""
    assert mv.text("note " + SECRET) == ""
    assert mv.text(EvilStr("hello")) == ""
    assert mv.text_list(EvilList()) == []
    assert mv.text_list([SECRET, "ok", "a\u202eb"]) == ["ok"]
    assert mv.params_map({"privateKey": "x", "apiKey": "y",
                          "note": SECRET, "lr": 0.1}) == {"lr": 0.1}
    with pytest.raises(TypeError):
        mv.params_map(EvilDict())
    with pytest.raises(TypeError):
        mv.metric_map(EvilDict())
    tracker = ExperimentTracker()
    run = tracker.start_run("exp")
    with pytest.raises((TypeError, ValueError)):
        tracker.log_artifact("model", "/tmp/" + SECRET)
    tracker.log_params({"note": SECRET, "privateKey": "x", "lr": 0.1})
    assert run.hyperparameters == {"lr": 0.1}
    with pytest.raises(TypeError):
        tracker.log_metrics(EvilDict())
    exp = MlopsExperiment(name=SECRET, description=SECRET,
                          version=SECRET, created_at=SECRET)
    assert SECRET not in str(vars(exp))
    exp.version = SECRET
    exp.experiment_id = SECRET
    result = TrainingJob(exp).run()
    assert SECRET not in str(result)

    class EvilExp(MlopsExperiment):
        @property
        def experiment_id(self):
            return SECRET

        @experiment_id.setter
        def experiment_id(self, value):
            pass

    with pytest.raises((TypeError, ValueError)):
        TrainingJob(EvilExp(name="n"))
    with pytest.raises((TypeError, ValueError)):
        Trainer().train(EvilExp(name="n"))


def test_shared_dag_and_unbounded_shapes_are_bounded():
    shared = {"a": 1}
    for _ in range(6):
        shared = {f"k{j}": shared for j in range(50)}
    start = time.time()
    cleaned = ev.bounded_clean(shared)
    assert time.time() - start < 5
    assert isinstance(cleaned, dict)
    start = time.time()
    assert isinstance(mv.clean_value(shared), dict)
    assert time.time() - start < 5
    assert len(mv.text_list([f"t{i}" for i in range(100000)])) <= 1000
    run = ExperimentRun(
        artifacts=[Artifact() for _ in range(2000)],
        metrics={f"m{i}": [MetricLog("m", 1.0)] for i in range(2000)},
    )
    assert len(run.artifacts) <= 1000
    assert len(run.metrics) <= 1000
    tracker = ExperimentTracker()
    live = tracker.start_run("exp")
    live.metrics["m"] = [MetricLog("m", 1.0) for _ in range(10000)]
    for _ in range(60):
        tracker.log_metric("m", 1.0)
    assert len(live.metrics["m"]) <= 10000
    live.artifacts = [Artifact() for _ in range(1000)]
    for i in range(5):
        tracker.log_artifact(f"a{i}", "/nonexistent/x.bin")
    assert len(live.artifacts) <= 1000


def test_hierarchy_deep_and_tampered_rows_fail_closed(tmp_path):
    tracker = ExperimentTracker()
    root = tracker.start_run("deep")
    prev = root
    for i in range(1200):
        child = ExperimentRun(experiment_id=root.experiment_id,
                              name=f"c{i}", parent_run_id=prev.run_id)
        tracker._runs[child.run_id] = child
        prev.child_run_ids.append(child.run_id)
        prev = child
    hier = tracker.get_run_hierarchy(root.run_id)
    assert hier["run_id"] == root.run_id
    assert len(str(hier)) < 200000
    root.name = SECRET
    root.hyperparameters = {"note": SECRET}
    root.metadata = {"note": SECRET}
    root.tags = [SECRET]
    assert SECRET not in str(tracker.compare_runs([root.run_id]))
    assert SECRET not in str(tracker.get_reproduction_config(root.run_id))
    assert SECRET not in str(tracker.get_run_hierarchy(root.run_id))
    # tracking_dir: evil PathLike / secret / symlink refused
    class EvilPath(os.PathLike):
        def __fspath__(self):
            return str(tmp_path / "evil")

    with pytest.raises((TypeError, ValueError)):
        ExperimentTracker(tracking_dir=EvilPath())
    with pytest.raises((TypeError, ValueError)):
        ExperimentTracker(tracking_dir="/tmp/" + SECRET)
    real = tmp_path / "real"
    real.mkdir()
    link = tmp_path / "link"
    link.symlink_to(real, target_is_directory=True)
    with pytest.raises((TypeError, ValueError)):
        ExperimentTracker(tracking_dir=str(link))
    # artifact size never follows a symlink
    target = tmp_path / "target.bin"
    target.write_bytes(b"x" * 123)
    alink = tmp_path / "alink.bin"
    alink.symlink_to(target)
    art = tracker.log_artifact("a", str(alink))
    assert art.size_bytes == 0
    assert Experiment(name="e", created_by=SECRET).created_by == ""
