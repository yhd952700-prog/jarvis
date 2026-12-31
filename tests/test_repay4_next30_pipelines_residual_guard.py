"""repay4-next30: residual tests of deleted src.pipelines must go with face.

src.pipelines whole package was truly deleted (next16/next24), but mixed
test files still import it inside test bodies, so those tests die at run
time and CI shards stay red. No test may import src.pipelines any more;
live faces in the same files stay.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SELF = Path(__file__).name


def _offenders():
    bad = []
    for base in ("tests", "scripts"):
        for path in sorted((ROOT / base).rglob("*.py")):
            if path.name == SELF:
                continue
            try:
                tree = ast.parse(path.read_text(encoding="utf-8", errors="ignore"))
            except SyntaxError:
                continue
            for node in ast.walk(tree):
                names = []
                if isinstance(node, ast.Import):
                    names = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom) and node.module:
                    names = [node.module]
                for name in names:
                    if name == "src.pipelines" or name.startswith("src.pipelines."):
                        bad.append(f"{path.relative_to(ROOT)}:{node.lineno}:{name}")
    return bad


def test_no_test_imports_deleted_pipelines():
    assert _offenders() == []


def test_pipelines_package_stays_deleted():
    assert not (ROOT / "src/pipelines").exists()
