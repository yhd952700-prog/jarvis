"""shard21 guard: orphan lazy_value judgement deleted, not revived.

The ponytail-audit least-code ladder judgement had zero production
callers (git grep integration: only its dated test outside docs).
Least-code discipline lives in the work method, not in an uncalled
Python mirror.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_lazy_value_deleted():
    assert not (ROOT / "src/common/lazy_value.py").exists()


def test_no_production_reference():
    hits = []
    for base in ("src", "scripts", "sidecar", "packaging", "installer"):
        root = ROOT / base
        if not root.exists():
            continue
        for path in root.rglob("*"):
            if path.is_file() and path.suffix in (".py", ".ts", ".js"):
                if "lazy_value" in path.read_text(errors="ignore"):
                    hits.append(str(path.relative_to(ROOT)))
    assert hits == []
