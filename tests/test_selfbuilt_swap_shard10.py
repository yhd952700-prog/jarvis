"""shard10: self-built HIPAA face deleted, mature trigger only."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_hipaa_face_deleted():
    assert not (ROOT / "src/compliance/hipaa.py").exists()


def test_compliance_package_no_hipaa_exports():
    text = (ROOT / "src/compliance/__init__.py").read_text()
    assert "hipaa" not in text.lower()
