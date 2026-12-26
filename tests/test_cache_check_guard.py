from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "CACHE-CHECK-20261226.md"


def test_cache_check_registered():
    text = DOC.read_text(encoding="utf-8")
    for marker in (
        "cache-check",
        "no quota probe",
        "6 genuine lines",
        "load < 4",
        "2ffea54c6",
        "cache not bottleneck",
        "MemAvailable",
    ):
        assert marker in text
