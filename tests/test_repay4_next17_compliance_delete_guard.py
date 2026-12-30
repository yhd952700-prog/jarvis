"""repay4-next17: unwired src/compliance truly deleted.

Last face breach.py (101 lines) was a mixin for the deleted
gdpr/hipaa faces; zero production callers remain (git grep
src/scripts/sidecar/packaging). Mature trigger when a real
need appears: compliance-trestle (Apache-2.0, OSCAL).
"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_compliance_deleted():
    assert not (ROOT / "src/compliance").exists()


def test_no_production_import_reference():
    hits = []
    for p in (ROOT / "src").rglob("*.py"):
        t = p.read_text(errors="ignore")
        if "src.compliance." in t or "src.compliance import" in t \
                or "from .compliance import" in t \
                or "from .compliance." in t:
            hits.append(str(p.relative_to(ROOT)))
    assert hits == []
