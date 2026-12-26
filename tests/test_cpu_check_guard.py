"""Guard: cpu-check register keeps measured figures + honest limits."""
from pathlib import Path

DOC = Path(__file__).resolve().parents[1] / "docs" / "CPU-CHECK-20261226.md"


def test_register_exists_with_measured_cpu():
    text = DOC.read_text(encoding="utf-8")
    assert "AMD EPYC" in text
    assert "pressure" in text.lower()
    assert "load average" in text.lower()


def test_no_probe_and_unverified_recorded():
    text = DOC.read_text(encoding="utf-8")
    assert "no quota probe" in text.lower()
    assert "unverified" in text.lower()
    assert "not pushed" in text.lower()
