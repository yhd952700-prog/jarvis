from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "THREAD-CHECK-20261226.md"


def test_thread_check_registered():
    text = DOC.read_text(encoding="utf-8")
    for marker in (
        "thread-check",
        "no quota probe",
        "6 genuine lines",
        "load < 4",
        "278e51a2a",
        "threads not bottleneck",
    ):
        assert marker in text
