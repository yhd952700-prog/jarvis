"""repay4-next27: deleted src.performance must leave no test imports.

The package was truly deleted (cachetools/diskcache are the mature
single exits); residual top-level imports in tests broke CI collection.
Mixed files keep their live tests; only deleted-face segments go.
"""
import ast
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _performance_imports():
    hits = []
    listed = subprocess.run(
        ["grep", "-rl", "--include=*.py", "performance", str(ROOT / "tests")],
        capture_output=True, text=True).stdout.splitlines()
    for p in sorted(pathlib.Path(x) for x in listed):
        if p.name == "test_repay4_next27.py":
            continue
        text = p.read_text(encoding="utf-8", errors="ignore")
        if "performance" not in text:
            continue
        tree = ast.parse(text)
        for node in ast.walk(tree):
            mods = []
            if isinstance(node, ast.Import):
                mods = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0:
                mods = [node.module or ""]
            for m in mods:
                if m == "src.performance" or m.startswith("src.performance."):
                    hits.append(f"{p.relative_to(ROOT)}:{node.lineno}:{m}")
    return hits


def test_no_test_imports_deleted_performance():
    assert _performance_imports() == []


def test_pure_deleted_face_files_gone():
    assert not (ROOT / "tests/performance/test_multitier_cache.py").exists()
    assert not (ROOT / "tests/performance/test_lru_cachetools_equivalence.py").exists()
