from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "REMOTE-CHECK-20261226.md"


def test_remote_check_registered():
    text = DOC.read_text(encoding="utf-8")
    for marker in (
        "github-public",
        "github-build",
        "Repository not found",
        "origin is a local path",
        "no remote deleted",
        "never push --tags",
        "fetch.prune unset",
        "54aae08a",
    ):
        assert marker in text
