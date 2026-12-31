from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "TAG-CHECK-20261226.md"


def test_tag_check_registered():
    text = DOC.read_text(encoding="utf-8")
    for marker in (
        "workbench-visual-baseline-20261219",
        "pre-zeroaccount-retire-20261217",
        "v0.4.6-recovered",
        "annotated",
        "lightweight",
        "no tag deleted",
        "never push --tags",
        "no v2.0.2 tag",
    ):
        assert marker in text
