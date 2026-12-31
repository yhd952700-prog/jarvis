"""Guard: pretty/ugly register counts add up and stay owned."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "BEAUTY-STAT-20261226.md"
PLAN = ROOT / "docs" / "FIX-PLAN-MERGED-20261226.md"


def _counts(line):
    return {k: int(v) for k, v in re.findall(r"([\w-]+)=(\d+)", line)}


def test_keep_and_ugly_totals():
    text = DOC.read_text(encoding="utf-8")
    keep = _counts(next(l for l in text.splitlines() if l.startswith("KEEP ")))
    ugly = _counts(next(l for l in text.splitlines() if l.startswith("UGLY ")))
    assert keep.pop("total") == sum(keep.values()) == 28
    assert ugly.pop("total") == sum(ugly.values()) == 87
    assert ugly == {"all-reasonable": 34, "create-bot": 7,
                    "connected": 15, "three-bot": 16, "bot-chat-right": 15}


def test_merged_plan_points_at_register():
    plan = PLAN.read_text(encoding="utf-8")
    assert "BEAUTY-STAT-20261226.md" in plan
    assert "not yet landed" not in plan
