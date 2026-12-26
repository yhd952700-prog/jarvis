from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "ANCESTOR-CHECK-20261226.md"


def test_ancestor_check_registered():
    text = DOC.read_text(encoding="utf-8")
    for marker in (
        "092c82e08",
        "88ca74fba",
        "0844914ed",
        "02cc30363",
        "731ce95d0",
        "140b5a8d2",
        "0b335218b",
        "803aa3fde",
        "content not lost",
        "ancestor of the new head",
    ):
        assert marker in text
    iss = (ROOT / "installer" / "jarvis.iss").read_text(
        encoding="utf-8", errors="ignore"
    )
    assert "+ #13#10 +" in iss
    assert not any(
        line.lstrip().startswith("#13") for line in iss.splitlines()
    )
