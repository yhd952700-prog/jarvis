"""shard43: provenance structure spec deleted, zero production callers.

src/common/provenance.py (32 lines) claimed to be the single structure
authority for tool-result provenance, yet had zero production references
in src/scripts/sidecar/packaging/installer -- only one mixed suggestion
test imported it. A structure nobody attaches is judgement layer, not a
function; live provenance shapes stay with their owning stores (intel
ProvenanceRecord, memory entry provenance, audit inclusion proof).
Deleted with its test segment; do not re-add without a production caller.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROD_DIRS = ("src", "scripts", "sidecar", "packaging", "installer")
NEEDLES = ("common.provenance", "common/provenance")


def test_provenance_module_deleted():
    assert not (ROOT / "src/common/provenance.py").exists()


def test_no_production_reference_to_common_provenance():
    offenders = []
    for name in PROD_DIRS:
        base = ROOT / name
        if not base.exists():
            continue
        for path in base.rglob("*"):
            if {"vendor", "node_modules", "__pycache__"} & set(path.parts):
                continue
            if path.is_file() and path.suffix in (".py", ".ts", ".tsx", ".js", ".html"):
                text = path.read_text(encoding="utf-8", errors="ignore")
                if any(needle in text for needle in NEEDLES):
                    offenders.append(str(path.relative_to(ROOT)))
    assert offenders == []
