"""repay4-next14: unwired compliance/pci_dss truly deleted.

1148-line hand-written PCI DSS controls/CDE/SAQ framework, zero
production callers (only package re-exports + tests). Mature
trigger when a real need appears: compliance-trestle
(Apache-2.0, OSCAL), not this. registry.py keeps the PCI_DSS
framework label enum; that is a name, not this module.
Note: line9 shard8 deleted iso27001 first; this batch yielded
that face and took pci_dss instead.
"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_pci_dss_deleted():
    assert not (ROOT / "src/compliance/pci_dss.py").exists()


def test_no_production_import_reference():
    hits = []
    for p in (ROOT / "src").rglob("*.py"):
        t = p.read_text(errors="ignore")
        if "compliance.pci_dss" in t or "from .pci_dss" in t:
            hits.append(str(p.relative_to(ROOT)))
    assert hits == []
