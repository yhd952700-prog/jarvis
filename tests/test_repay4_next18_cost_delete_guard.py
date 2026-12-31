"""repay4-next18: unwired cost_manager/cost_tracker truly deleted.

1434 lines of handwritten cost tracking with zero imports anywhere
(git grep src/scripts/tests/packaging/sidecar); live metering face
src/cost/metering.py stays. Mature trigger when a real need
appears: LiteLLM cost tracking / OpenMeter (Apache-2.0).
"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_cost_faces_deleted_metering_kept():
    assert not (ROOT / "src/cost/cost_manager.py").exists()
    assert not (ROOT / "src/cost/cost_tracker.py").exists()
    assert (ROOT / "src/cost/metering.py").exists()


def test_no_production_import_reference():
    hits = []
    for p in (ROOT / "src").rglob("*.py"):
        t = p.read_text(errors="ignore")
        if "cost.cost_manager" in t or "cost.cost_tracker" in t \
                or "from .cost_manager" in t \
                or "from .cost_tracker" in t:
            # docstring history mentions in common/ are not imports
            if "import" in t and ("cost_manager import" in t
                                  or "cost_tracker import" in t):
                hits.append(str(p.relative_to(ROOT)))
    assert hits == []
