from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "UPTIME-CHECK-20261226.md"


def test_uptime_check_registered():
    text = DOC.read_text(encoding="utf-8")
    for marker in (
        "uptime-check",
        "no quota probe",
        "6 genuine lines",
        "load < 4",
        "cf26b1adc",
        "19:29:27Z",
        "CPU pressure binds",
    ):
        assert marker in text
