"""repay4-next16: unwired src/pipelines truly deleted.

7293-line hand-written ETL framework, zero production callers
(git grep src/scripts/sidecar: only package-internal references).
Mature trigger when a real need appears: Apache Airflow/Beam
(Apache-2.0) or Polars (MIT), not this hand-written framework.
"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_pipelines_deleted():
    assert not (ROOT / "src/pipelines").exists()


def test_no_production_import_reference():
    hits = []
    for p in (ROOT / "src").rglob("*.py"):
        t = p.read_text(errors="ignore")
        if "src.pipelines" in t or "from .pipelines" in t:
            hits.append(str(p.relative_to(ROOT)))
    assert hits == []
