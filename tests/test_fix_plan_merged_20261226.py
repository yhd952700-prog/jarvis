from pathlib import Path
import re
ROOT = Path(__file__).resolve().parents[1]
def coverage(doc, tag):
    line = next(l for l in doc.splitlines() if l.startswith(tag))
    items = []
    for part in line[len(tag):].split():
        items += [int(x) for x in part.split("=",1)[1].split(",")]
    return items
def test_merged_plan_coverage_exactly_once():
    doc = (ROOT/"docs/FIX-PLAN-MERGED-20261226.md").read_text()
    assert sorted(coverage(doc,"COVERAGE-34")) == list(range(1,35))
    assert sorted(coverage(doc,"COVERAGE-CONNECTED")) == list(range(1,16))
    assert sorted(coverage(doc,"COVERAGE-THREE")) == list(range(1,17))
    assert sorted(coverage(doc,"COVERAGE-BOTCHAT")) == list(range(1,16))
    assert sorted(coverage(doc,"COVERAGE-CREATE")) == list(range(1,8))
    for needle in ["no default model","subscription login",
                   "all subscriptions","install-ready",
                   "mature open source","Batch K1","Batch U1",
                   "Pretty/ugly","single authority"]:
        assert needle.lower() in doc.lower(), needle
    plan = (ROOT/"docs/REASONABLE-FIX-PLAN-20261226.md").read_text()
    assert "no default model" in plan and "subscription login" in plan
    assert "DeepSeek tentative route" not in plan
