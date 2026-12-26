from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "SWAP-CHECK-20261226.md"


def test_swap_check_registered():
    text = DOC.read_text(encoding="utf-8")
    for marker in (
        "swap-check",
        "no quota probe",
        "6 genuine lines",
        "load < 4",
        "dbf7352fb",
        "swap not bottleneck",
        "MemAvailable",
    ):
        assert marker in text
