from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "PROC-CHECK-20261226.md"


def test_proc_check_registered():
    text = DOC.read_text(encoding="utf-8")
    for marker in (
        "proc-check",
        "no quota probe",
        "6 genuine lines",
        "load < 4",
        "0c572e0a9",
        "processes not bottleneck",
    ):
        assert marker in text
