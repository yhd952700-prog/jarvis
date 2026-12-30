"""shard40 guard: orphan transform_value judgement deleted, not revived.

The transform shape judgement (489 lines) had zero production callers
(git grep integration: only docs + its dated test; pipelines package
already deleted). Real transforms stay with live authorities, not an
uncalled judgement module.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_transform_value_deleted():
    assert not (ROOT / "src/common/transform_value.py").exists()


def test_no_production_reference():
    hits = []
    for base in ("src", "scripts", "sidecar", "packaging", "installer"):
        root = ROOT / base
        if not root.exists():
            continue
        for path in root.rglob("*"):
            if path.is_file() and path.suffix in (".py", ".ts", ".js"):
                if "transform_value" in path.read_text(errors="ignore"):
                    hits.append(str(path.relative_to(ROOT)))
    assert hits == []
