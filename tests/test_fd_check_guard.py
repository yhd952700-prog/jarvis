from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "FD-CHECK-20261226.md"


def test_fd_check_registered():
    text = DOC.read_text(encoding="utf-8")
    for marker in (
        "fd-check",
        "no quota probe",
        "6 genuine lines",
        "load < 4",
        "a44c43dd2",
        "file descriptors not bottleneck",
    ):
        assert marker in text
