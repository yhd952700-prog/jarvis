from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "RESIDENT-CHECK-20261226.md"


def test_resident_check_registered():
    text = DOC.read_text(encoding="utf-8")
    for marker in (
        "resident-check",
        "no quota probe",
        "6 genuine lines",
        "load < 4",
        "565269b74",
        "19052",
        "fc32644c8",
        "mock",
        "CPU pressure binds",
        "death-reports",
    ):
        assert marker in text
