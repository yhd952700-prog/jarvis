"""Guard: beauty-stat counts re-derive from merged-plan coverage."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "BEAUTY-STAT-20261226.md"
PLAN = ROOT / "docs" / "FIX-PLAN-MERGED-20261226.md"
CHECK = ROOT / "docs" / "STAT-CHECK-20261226.md"


def _coverage(name):
    line = next(l for l in PLAN.read_text(encoding="utf-8").splitlines()
                if l.startswith(name))
    return {k: [int(x) for x in v.split(",")]
            for k, v in re.findall(r"([A-Z]\d?)=([\d,]+)", line)}


def test_coverage_sets_exact_and_owner_total_87():
    total = 0
    for name, n in [("COVERAGE-34", 34), ("COVERAGE-CREATE", 7),
                    ("COVERAGE-CONNECTED", 15),
                    ("COVERAGE-THREE", 16), ("COVERAGE-BOTCHAT", 15)]:
        groups = _coverage(name)
        items = [i for v in groups.values() for i in v]
        assert sorted(items) == list(range(1, n + 1)), name
        total += len(items)
    assert total == 87


def test_register_owner_counts_match_coverage():
    text = DOC.read_text(encoding="utf-8")
    for name in ["COVERAGE-34", "COVERAGE-CREATE", "COVERAGE-CONNECTED",
                 "COVERAGE-THREE", "COVERAGE-BOTCHAT"]:
        for owner, items in _coverage(name).items():
            assert f"{owner}={len(items)}" in text, (name, owner)
    assert CHECK.exists()
    assert "87" in CHECK.read_text(encoding="utf-8")
