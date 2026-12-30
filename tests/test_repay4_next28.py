"""repay4-next28: deleted src.cost.cost_tracker/cost_manager leave no test imports.

Both modules were truly deleted (src.cost.metering is the live cost
authority); residual imports in tests broke CI collection. Mixed files
keep their live tests; only deleted-face segments go.
"""
import ast
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]
DEAD = ("src.cost.cost_tracker", "src.cost.cost_manager",
        "cost.cost_tracker", "cost.cost_manager")


def _dead_imports():
    hits = []
    listed = set()
    for needle in ("cost_tracker", "cost_manager"):
        listed.update(subprocess.run(
            ["grep", "-rl", "--include=*.py", needle, str(ROOT / "tests")],
            capture_output=True, text=True).stdout.splitlines())
    for p in sorted(pathlib.Path(x) for x in listed):
        if p.name == "test_repay4_next28.py":
            continue
        text = p.read_text(encoding="utf-8", errors="ignore")
        tree = ast.parse(text)
        for node in ast.walk(tree):
            mods = []
            if isinstance(node, ast.Import):
                mods = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0:
                mods = [node.module or ""]
            for m in mods:
                if m in DEAD or m.startswith(tuple(d + "." for d in DEAD)):
                    hits.append(f"{p.relative_to(ROOT)}:{node.lineno}:{m}")
    return hits


def test_no_test_imports_deleted_cost_modules():
    assert _dead_imports() == []


def test_pure_deleted_face_files_gone():
    for rel in (
        "tests/test_cost_comprehensive.py",
        "tests/test_sre_cost_manager_pricing.py",
        "tests/test_cost_check_20261226.py",
        "tests/test_cost_check_c_20261227.py",
        "tests/load/test_load_baseline.py",
    ):
        assert not (ROOT / rel).exists(), rel
