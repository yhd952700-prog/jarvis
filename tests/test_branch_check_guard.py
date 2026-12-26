from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "BRANCH-CHECK-20261226.md"


def test_branch_check_registered():
    text = DOC.read_text(encoding="utf-8")
    for marker in (
        "2544",
        "2228",
        "316",
        "2122",
        "integration/jarvis-2.0",
        "no branch deleted",
        "list first",
        "unmerged is not lost",
    ):
        assert marker in text
