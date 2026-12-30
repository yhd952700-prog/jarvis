"""repay4-next11: simulated mlops phase4 face truly deleted.

TrainingJob was self-declared simulated, MlopsEvaluator returned
hard-coded metrics, zero production callers (git grep src/scripts).
Real experiment authority stays src.mlops.experiment_tracker.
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


def test_real_mlops_authority_stays():
    assert (ROOT / "src/mlops/experiment_tracker.py").exists()
    assert (ROOT / "src/mlops/model_registry_mlops.py").exists()
