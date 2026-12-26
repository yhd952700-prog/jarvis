from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "NET-CHECK-20261226.md"


def test_net_check_registered():
    text = DOC.read_text(encoding="utf-8")
    for marker in (
        "net-check-b",
        "no quota probe",
        "6 genuine lines",
        "load < 4",
        "a3337ca5c",
        "network not bottleneck",
    ):
        assert marker in text
