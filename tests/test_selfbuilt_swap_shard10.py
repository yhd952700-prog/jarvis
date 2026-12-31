"""shard10: self-built HIPAA face deleted, mature trigger only."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_hipaa_face_deleted():
    assert not (ROOT / "src/compliance/hipaa.py").exists()


def test_compliance_package_no_hipaa_exports():
    init = ROOT / "src/compliance/__init__.py"
    # compliance package itself deleted in a later batch; absent = no exports
    assert not init.exists() or "hipaa" not in init.read_text().lower()
