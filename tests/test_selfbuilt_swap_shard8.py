"""selfbuilt-swap-shard8: unwired hand-written ISO27001 module deleted.

src/compliance/iso27001.py (1416 lines) had zero production callers
(git grep HEAD src/scripts/sidecar/packaging: only package __init__
re-export + tests; compliance package itself zero production refs).
Mature trigger when ISO27001 ISMS is truly needed:
compliance-trestle (Apache-2.0, OSCAL) evaluation, never revive
the hand-written copy.
"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_iso27001_module_deleted():
    assert not (ROOT / "src/compliance/iso27001.py").exists()


def test_no_production_reference_to_iso27001_module():
    hits = []
    for base in ("src", "scripts", "sidecar", "packaging"):
        d = ROOT / base
        if not d.exists():
            continue
        for p in d.rglob("*"):
            if p.is_file() and p.suffix in (".py", ".ts", ".toml", ".json"):
                t = p.read_text(errors="ignore")
                if "compliance.iso27001" in t or "compliance/iso27001" in t or "from .iso27001" in t:
                    hits.append(str(p.relative_to(ROOT)))
    assert hits == []
