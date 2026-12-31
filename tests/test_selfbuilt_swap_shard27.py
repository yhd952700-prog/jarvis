"""shard27 guard: orphan fleet_value judgement deleted, not revived.

The Orca-audit fleet/worktree admission judgement had zero
production callers (git grep HEAD: only its dated test outside
the module itself). Real fleet admission is the dispatch guard
claim system, not an uncalled Python mirror.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_fleet_value_deleted():
    assert not (ROOT / "src/common/fleet_value.py").exists()
    assert not (ROOT / "tests/test_orca_audit_20261229.py").exists()


def test_no_production_reference():
    hits = []
    for base in ("src", "scripts", "sidecar", "packaging", "installer"):
        root = ROOT / base
        if not root.exists():
            continue
        for path in root.rglob("*"):
            if path.is_file() and path.suffix in (".py", ".ts", ".js"):
                if "fleet_value" in path.read_text(errors="ignore"):
                    hits.append(str(path.relative_to(ROOT)))
    assert hits == []
