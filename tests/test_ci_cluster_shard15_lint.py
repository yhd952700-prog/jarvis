"""shard15 guard: documents job imports stay at top (CI Linting E402).

Root cause: 84 job files carried the atomic_write import after the
_sha256 helper, so flake8 E402 reddened the whole Linting job.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _late_imports(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    seen_code = False
    late = []
    for node in tree.body:
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) \
                and isinstance(node.value.value, str):
            continue
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            if seen_code:
                late.append(node.lineno)
        else:
            seen_code = True
    return late


def test_documents_job_imports_at_top():
    offenders = {}
    for path in sorted((ROOT / "src/documents").glob("*_job.py")):
        late = _late_imports(path)
        if late:
            offenders[path.name] = late
    assert offenders == {}


def test_atomic_write_import_present_once():
    for path in sorted((ROOT / "src/documents").glob("*_job.py")):
        text = path.read_text(encoding="utf-8")
        direct = text.count(
            "from src.common.atomic_write import "
            "atomic_write_bytes as _atomic_write")
        assert direct <= 1, path.name
        if "_atomic_write(" in text:
            assert direct == 1 or \
                "from src.documents.convert_job import" in text, path.name
