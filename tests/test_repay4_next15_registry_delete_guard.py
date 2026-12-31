"""repay4-next15: unwired compliance/registry truly deleted.

869-line hand-written compliance registry, zero production callers
(only package re-exports + tests). Mature trigger when a real need
appears: compliance-trestle (Apache-2.0, OSCAL), not this.
"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_registry_deleted():
    assert not (ROOT / "src/compliance/registry.py").exists()


def test_no_production_import_reference():
    hits = []
    for p in (ROOT / "src").rglob("*.py"):
        t = p.read_text(errors="ignore")
        if "compliance.registry" in t or "from .registry import" in t and "compliance" in str(p):
            hits.append(str(p.relative_to(ROOT)))
    assert hits == []
