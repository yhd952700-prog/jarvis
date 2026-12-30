"""selfbuilt-swap-shard6: unwired self-built mlops registry deleted.

src/mlops/model_registry_mlops.py (1043 lines, hand-written model
versioning/staging/approval/lineage) was the last file in src/mlops
and had zero production callers (git grep HEAD src/scripts/sidecar:
only the package __init__ re-export and tests). A real model-registry
need triggers mature MLflow (Apache-2.0) evaluation instead of
reviving the copy. Whole src/mlops package goes with it.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_mlops_package_deleted():
    assert not (ROOT / "src/mlops/model_registry_mlops.py").exists()
    assert not (ROOT / "src/mlops").exists()


def test_no_mlops_imports_in_src():
    hits = []
    for path in (ROOT / "src").rglob("*.py"):
        text = path.read_text(encoding="utf-8", errors="ignore")
        if "src.mlops" in text or "from .model_registry_mlops" in text:
            hits.append(str(path.relative_to(ROOT)))
    assert hits == []
