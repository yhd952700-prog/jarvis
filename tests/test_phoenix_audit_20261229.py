"""Phoenix audit guard: experiment-comparison judgement sole authority."""
from src.common.eval_value import (
    experiments_may_compare,
    judged_experiment_run,
)

RUN = {"dataset_id": "ds-1", "dataset_version": "v3",
       "evaluators": ["faithfulness", "toxicity"],
       "status": "complete", "sample_count": 120}


def test_same_dataset_version_evaluators_compare():
    judged = judged_experiment_run(RUN)
    assert judged["dataset_version"] == "v3"
    assert judged["evaluators"] == ["faithfulness", "toxicity"]
    other = {**RUN, "evaluators": ["toxicity", "faithfulness"]}
    assert experiments_may_compare(RUN, other) is True


def test_different_version_or_evaluators_never_compare():
    assert experiments_may_compare(
        RUN, {**RUN, "dataset_version": "v4"}) is False
    assert experiments_may_compare(
        RUN, {**RUN, "dataset_id": "ds-2"}) is False
    assert experiments_may_compare(
        RUN, {**RUN, "evaluators": ["faithfulness"]}) is False
    assert experiments_may_compare(
        RUN, {**RUN, "sample_count": 119}) is False


def test_incomplete_run_never_compares():
    for status in ("running", "failed", "partial", "COMPLETE"):
        run = {**RUN, "status": status}
        assert judged_experiment_run(run) is None
        assert experiments_may_compare(RUN, run) is False


def test_garbage_refused():
    for bad in (None, "run", {}, {**RUN, "sample_count": True},
                {**RUN, "sample_count": 0},
                {**RUN, "sample_count": 1.5},
                {**RUN, "evaluators": []},
                {**RUN, "evaluators": ["a", "a"]},
                {**RUN, "evaluators": "faithfulness"},
                {**RUN, "dataset_id": ""},
                {**RUN, "extra": 1}):
        assert judged_experiment_run(bad) is None
        assert experiments_may_compare(RUN, bad) is False
