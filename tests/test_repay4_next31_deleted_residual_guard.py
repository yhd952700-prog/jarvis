"""repay4-next31: no test/script may import deleted modules.

src.audit / src.compliance / src.performance / src.storage.backends were
truly deleted in earlier repay4 batches, but residual imports survived in
mixed files (function-level imports dodge collection checks) and in the
CI gate script verify_p08, so CI stayed red. This guard AST-scans tests/
and scripts/ for imports of the deleted modules.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DELETED = ("src.audit", "src.compliance", "src.performance",
           "src.storage.backends", "src.pipelines", "src.datasets",
           "src.feedback", "src.errors", "src.core")


def _offenders():
    bad = []
    for base in ("tests", "scripts"):
        for path in sorted((ROOT / base).rglob("*.py")):
            if path.name == Path(__file__).name:
                continue
            try:
                tree = ast.parse(path.read_text(encoding="utf-8"))
            except SyntaxError:
                continue
            for node in ast.walk(tree):
                mods = []
                if isinstance(node, ast.Import):
                    mods = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom) and node.module:
                    mods = [node.module]
                for mod in mods:
                    if any(mod == d or mod.startswith(d + ".") for d in DELETED):
                        bad.append(f"{path.relative_to(ROOT)}:{node.lineno} {mod}")
    return bad


def test_no_deleted_module_imports_in_tests_or_scripts():
    assert _offenders() == []
