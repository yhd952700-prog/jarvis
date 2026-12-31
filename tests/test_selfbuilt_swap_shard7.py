"""selfbuilt-swap-shard7: unwired hand-written SOC2 module deleted.

src/compliance/soc2.py (1436 lines) had zero production callers
(git grep HEAD src/scripts/sidecar/packaging: only package __init__
re-export + tests). Mature trigger when SOC2 is truly needed:
compliance-trestle (Apache-2.0, OSCAL) evaluation, never revive
the hand-written copy.
"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_soc2_module_deleted():
    assert not (ROOT / "src/compliance/soc2.py").exists()


def test_no_production_reference_to_soc2_module():
    hits = []
    for base in ("src", "scripts", "sidecar", "packaging"):
        d = ROOT / base
        if not d.exists():
            continue
        for p in d.rglob("*"):
            if p.is_file() and p.suffix in (".py", ".ts", ".toml", ".json"):
                t = p.read_text(errors="ignore")
                if "compliance.soc2" in t or "compliance/soc2" in t or "from .soc2" in t:
                    hits.append(str(p.relative_to(ROOT)))
    assert hits == []
