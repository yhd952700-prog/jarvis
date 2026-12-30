"""ci-watch68: cost_manager/cost_tracker deleted (repay4-next18); no test may
top-level import the deleted modules (collection guard)."""
import ast
from pathlib import Path

DELETED = {"src.cost.cost_tracker", "src.cost.cost_manager"}


def test_no_top_level_import_of_deleted_cost_modules():
    offenders = []
    for path in Path(__file__).parent.glob("test_*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8", errors="ignore"))
        for node in tree.body:
            if isinstance(node, ast.ImportFrom) and node.module in DELETED:
                offenders.append(f"{path.name}:{node.lineno}")
            if isinstance(node, ast.ImportFrom) and node.module == "src.cost":
                for alias in node.names:
                    if alias.name in ("cost_manager", "cost_tracker"):
                        offenders.append(f"{path.name}:{node.lineno}")
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name in DELETED:
                        offenders.append(f"{path.name}:{node.lineno}")
    assert offenders == []


def test_deleted_cost_modules_absent():
    root = Path(__file__).resolve().parents[1]
    assert not (root / "src/cost/cost_tracker.py").exists()
    assert not (root / "src/cost/cost_manager.py").exists()
