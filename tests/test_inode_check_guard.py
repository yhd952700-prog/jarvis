from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "INODE-CHECK-20261226.md"


def test_inode_check_registered():
    text = DOC.read_text(encoding="utf-8")
    for marker in (
        "inode-check",
        "no quota probe",
        "6 genuine lines",
        "load < 4",
        "3693fecbc",
        "inodes not bottleneck",
    ):
        assert marker in text
