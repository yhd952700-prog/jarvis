"""selfbuilt-swap-shard5: unwired self-built mlops monitoring deleted.

src/mlops/monitoring.py (1303 lines, hand-written drift stats/SLA)
had zero production callers (git grep HEAD src/scripts/sidecar: only
docstring mentions in src/common/*_value.py, no import). A real
drift-monitoring need triggers mature Evidently (Apache-2.0) /
scipy (BSD-3-Clause) evaluation instead of reviving the copy.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_mlops_monitoring_face_deleted():
    assert not (ROOT / "src/mlops/monitoring.py").exists()


def test_no_mlops_monitoring_imports_in_src():
    hits = []
    for path in (ROOT / "src").rglob("*.py"):
        text = path.read_text(encoding="utf-8", errors="ignore")
        if "mlops.monitoring" in text or "from .monitoring import" in text:
            hits.append(str(path.relative_to(ROOT)))
    assert hits == []
