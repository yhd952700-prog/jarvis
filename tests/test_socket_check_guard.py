from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "SOCKET-CHECK-20261226.md"


def test_socket_check_registered():
    text = DOC.read_text(encoding="utf-8")
    for marker in (
        "socket-check",
        "no quota probe",
        "6 genuine lines",
        "load < 4",
        "dc06ed737",
        "sockets not bottleneck",
    ):
        assert marker in text
