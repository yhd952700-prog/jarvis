"""shard35 guard: orphan permit_value judgement deleted, not revived.

The PansaLegrand audit single-use permit judgement had zero
production callers (git grep integration: only its dated audit
test and audit doc outside the module itself). Real desktop
action approval stays with its live authorities, not an uncalled
judgement module.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_permit_value_deleted():
    assert not (ROOT / "src/common/permit_value.py").exists()


def test_no_production_reference():
    hits = []
    for base in ("src", "scripts", "sidecar", "packaging", "installer"):
        root = ROOT / base
        if not root.exists():
            continue
        for path in root.rglob("*"):
            if path.is_file() and path.suffix in (".py", ".ts", ".js"):
                if "permit_value" in path.read_text(errors="ignore"):
                    hits.append(str(path.relative_to(ROOT)))
    assert hits == []
