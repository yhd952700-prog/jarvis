"""shard24 guard: orphan instinct_value judgement deleted, not revived.

The ECC-audit instinct-injection judgement had zero production
callers (git grep HEAD: only its dated test and a docstring mention
outside the module itself). Learned patterns stay unreviewed context
in the real memory system, not in an uncalled Python mirror.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_instinct_value_deleted():
    assert not (ROOT / "src/common/instinct_value.py").exists()
    assert not (ROOT / "tests/test_ecc_audit_20261229.py").exists()


def test_no_production_reference():
    hits = []
    for base in ("src", "scripts", "sidecar", "packaging", "installer"):
        root = ROOT / base
        if not root.exists():
            continue
        for path in root.rglob("*"):
            if path.is_file() and path.suffix in (".py", ".ts", ".js"):
                if "instinct_value" in path.read_text(errors="ignore"):
                    hits.append(str(path.relative_to(ROOT)))
    assert hits == []
