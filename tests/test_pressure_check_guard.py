from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "PRESSURE-CHECK-20261226.md"


def test_pressure_check_registered():
    text = DOC.read_text(encoding="utf-8")
    for marker in (
        "pressure-check",
        "no quota probe",
        "6 genuine lines",
        "load < 4",
        "3d117230b",
        "CPU pressure binds",
        "MemAvailable",
    ):
        assert marker in text
