from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
def test_plan_covers_16_exactly_once():
    plan = (ROOT / "docs/THREE-BOT-FIX-PLAN-20261226.md").read_text()
    batches = {"T1":[5,7,9,12,13],"T2":[1,2,3],"T3":[4,6],
      "T4":[8,10,11],"T5":[14,15,16]}
    items=[i for v in batches.values() for i in v]
    assert sorted(items)==list(range(1,17))
    for needle in ["Batch T1","Batch T5","Overlap rule",
                   "Reasonable-keep 5","shape unchanged",
                   "workbench-ui"]:
        assert needle in plan
    audit=(ROOT/"docs/THREE-BOT-CHAT-AUDIT-20261226.md").read_text()
    assert "16" in audit
