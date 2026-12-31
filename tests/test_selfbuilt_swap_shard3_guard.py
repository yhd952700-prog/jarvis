"""selfbuilt-swap-shard3: unwired self-built feature store deleted.

src/mlops/feature_store.py (1104 lines) had zero production callers
(git grep src/scripts/packaging: only its own package __init__ export
and tests). A real feature-store need triggers mature Feast
(Apache-2.0) evaluation instead of reviving the hand-written copy.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_feature_store_face_deleted():
    assert not (ROOT / "src/mlops/feature_store.py").exists()


def test_no_feature_store_refs_in_src():
    hits = []
    for path in (ROOT / "src").rglob("*.py"):
        if "feature_store" in path.read_text(encoding="utf-8", errors="ignore"):
            hits.append(str(path.relative_to(ROOT)))
    assert hits == []
