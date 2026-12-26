from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "TRACKING-CHECK-20261226.md"


def test_tracking_check_registered():
    text = DOC.read_text(encoding="utf-8")
    for marker in (
        "68 remote-tracking refs",
        "github-public 16",
        "github-build 2",
        "origin 49",
        "origin/HEAD",
        "gone 0",
        "5 branches with upstream",
        "behind 277-301",
        "no tracking ref deleted",
        "fetch.prune unset",
        "54aae08a7",
    ):
        assert marker in text
