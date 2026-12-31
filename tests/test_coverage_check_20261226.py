"""Guard: all 87 ugly items machine-covered, create-bot included."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "docs" / "FIX-PLAN-MERGED-20261226.md"
CHECK = ROOT / "docs" / "COVERAGE-CHECK-20261226.md"

SETS = [("COVERAGE-34", 34), ("COVERAGE-CREATE", 7),
        ("COVERAGE-CONNECTED", 15), ("COVERAGE-THREE", 16),
        ("COVERAGE-BOTCHAT", 15)]


def _coverage(name):
    line = next(ln for ln in PLAN.read_text(encoding="utf-8").splitlines()
                if ln.startswith(name + " "))
    return {k: [int(x) for x in v.split(",")]
            for k, v in re.findall(r"([A-Z]\d?)=([\d,]+)", line)}


def test_all_five_sets_exactly_once_total_87():
    total = 0
    for name, n in SETS:
        items = [i for v in _coverage(name).values() for i in v]
        assert sorted(items) == list(range(1, n + 1)), name
        total += len(items)
    assert total == 87


def test_create_owned_by_a2_and_register_landed():
    assert _coverage("COVERAGE-CREATE") == {"A2": [1, 2, 3, 4, 5, 6, 7]}
    text = CHECK.read_text(encoding="utf-8")
    assert "COVERAGE-CREATE A2=1,2,3,4,5,6,7" in text
    assert "87" in text
