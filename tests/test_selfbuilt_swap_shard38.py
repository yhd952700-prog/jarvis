"""shard38 guard: orphan situation_value judgement deleted, not revived.

The World Monitor audit situation-brief judgement had zero
production callers (git grep integration src/scripts/sidecar/
packaging/installer/tests: only its dated audit test). Real
situation reporting stays with its live authorities, not an
uncalled judgement module.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_situation_value_deleted():
    assert not (ROOT / "src/common/situation_value.py").exists()


def test_no_production_reference():
    hits = []
    for base in ("src", "scripts", "sidecar", "packaging", "installer"):
        root = ROOT / base
        if not root.exists():
            continue
        for path in root.rglob("*"):
            if path.is_file() and path.suffix in (".py", ".ts", ".js"):
                if "situation_value" in path.read_text(errors="ignore"):
                    hits.append(str(path.relative_to(ROOT)))
    assert hits == []
