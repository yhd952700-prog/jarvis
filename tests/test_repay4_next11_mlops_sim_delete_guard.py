"""repay4-next11: simulated mlops phase4 face truly deleted.

TrainingJob was self-declared simulated, MlopsEvaluator returned
hard-coded metrics, zero production callers (git grep src/scripts).
Experiment tracker later deleted shard4; MLflow (Apache-2.0) is the mature trigger.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DELETED = [
    "src/mlops/experiment.py",
    "src/mlops/trainer.py",
    "src/mlops/evaluator.py",
    "src/mlops/model_registry.py",
]


def test_simulated_mlops_face_deleted():
    for rel in DELETED:
        assert not (ROOT / rel).exists(), rel


def test_mlops_package_fully_deleted():
    # shard6: the "real authority" was also zero-caller self-built;
    # MLflow (Apache-2.0) is the mature trigger, package gone whole.
    assert not (ROOT / "src/mlops").exists()
