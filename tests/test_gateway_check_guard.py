from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "GATEWAY-CHECK-20261226.md"


def test_gateway_check_registered():
    text = DOC.read_text(encoding="utf-8")
    for marker in (
        "gateway-check",
        "no quota probe",
        "6 genuine lines",
        "load < 4",
        "92b720731",
        "19052",
        "fc32644c8",
        "mock",
        "CPU pressure binds",
    ):
        assert marker in text
