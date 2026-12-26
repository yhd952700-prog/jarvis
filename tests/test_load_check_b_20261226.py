from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "LOAD-CHECK-B-20261226.md"


def test_load_check_b_registered():
    text = DOC.read_text(encoding="utf-8")
    for marker in (
        "load-check-b",
        "no quota probe",
        "6 genuine lines",
        "load < 4",
        "ce6346333",
    ):
        assert marker in text
