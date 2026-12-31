"""shard33 guard: orphan design_value judgement deleted, not revived.

The stitch-skills audit design-generation judgement had zero
production callers (git grep integration: only its dated audit
test and docs outside the module itself). Real design work
stays behind approval gates and owner review, not an uncalled
judgement module.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_design_value_deleted():
    assert not (ROOT / "src/common/design_value.py").exists()


def test_no_production_reference():
    hits = []
    for base in ("src", "scripts", "sidecar", "packaging", "installer"):
        root = ROOT / base
        if not root.exists():
            continue
        for path in root.rglob("*"):
            if path.is_file() and path.suffix in (".py", ".ts", ".js"):
                if "design_value" in path.read_text(errors="ignore"):
                    hits.append(str(path.relative_to(ROOT)))
    assert hits == []
