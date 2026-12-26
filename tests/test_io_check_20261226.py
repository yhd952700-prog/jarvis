from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "IO-CHECK-20261226.md"


def test_io_check_registered():
    text = DOC.read_text(encoding="utf-8")
    for marker in (
        "io-check-b",
        "no quota probe",
        "6 genuine lines",
        "load < 4",
        "54b7d6140",
        "secondary bottleneck",
    ):
        assert marker in text
