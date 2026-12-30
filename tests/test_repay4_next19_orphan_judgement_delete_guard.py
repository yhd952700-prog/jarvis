"""repay4-next19: orphan mlops/latency judgement modules truly deleted.

319+159 lines judging shapes for mlops faces already deleted
(experiment_tracker/feature_store/monitoring); git grep shows zero
import/reference in src/scripts/tests/sidecar/packaging/installer.
Mature trigger if mlops returns: MLflow (Apache-2.0) / compliance-trestle
style registry, not resurrecting handwritten judgement.
"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
DELETED = ("src/common/mlops_value.py", "src/common/latency_value.py")


def test_orphan_judgement_modules_deleted():
    for rel in DELETED:
        assert not (ROOT / rel).exists(), rel


def test_no_production_import_reference():
    hits = []
    for p in (ROOT / "src").rglob("*.py"):
        t = p.read_text(errors="ignore")
        if "mlops_value" in t or "latency_value" in t:
            hits.append(str(p.relative_to(ROOT)))
    assert hits == []
