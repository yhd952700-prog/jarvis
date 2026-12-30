"""selfbuilt-swap-shard4: unwired self-built experiment tracker deleted.

src/mlops/experiment_tracker.py (1136 lines) had zero production
callers (git grep HEAD: only its own package __init__ export and
tests). A real experiment-tracking need triggers mature MLflow
(Apache-2.0) evaluation instead of reviving the hand-written copy.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_experiment_tracker_face_deleted():
    assert not (ROOT / "src/mlops/experiment_tracker.py").exists()


def test_no_experiment_tracker_refs_in_src():
    hits = []
    for path in (ROOT / "src").rglob("*.py"):
        if "experiment_tracker" in path.read_text(encoding="utf-8", errors="ignore"):
            hits.append(str(path.relative_to(ROOT)))
    assert hits == []
