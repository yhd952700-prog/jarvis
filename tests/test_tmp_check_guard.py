from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "TMP-CHECK-20261226.md"


def test_tmp_check_registered():
    text = DOC.read_text(encoding="utf-8")
    for marker in (
        "tmp-check",
        "no quota probe",
        "6 genuine lines",
        "load < 4",
        "adf27fd9e",
        "/tmp not bottleneck",
        "512M",
    ):
        assert marker in text
