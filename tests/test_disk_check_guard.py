"""Guard: disk-check register keeps probe ban + honest unverified marks."""
from pathlib import Path

DOC = Path(__file__).resolve().parents[1] / "docs" / "DISK-CHECK-20261226.md"


def test_register_exists_with_measured_df():
    text = DOC.read_text(encoding="utf-8")
    assert "50G available" in text
    assert "512M" in text


def test_probe_ban_and_unverified_ceiling_recorded():
    text = DOC.read_text(encoding="utf-8")
    assert "No quota limit probe" in text
    assert "unverified" in text
