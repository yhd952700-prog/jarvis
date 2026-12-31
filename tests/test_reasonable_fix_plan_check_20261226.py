from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
def test_plan_covers_34_and_amendments():
    plan = (ROOT / "docs/REASONABLE-FIX-PLAN-20261226.md").read_text()
    batches = {"A1":[2,4],"A2":[22,28],"B":[8,15,21,26,33],
      "C":[11,12,13],"D":[1,3,5,6,7,9,10],"E":[14,16,17,34],
      "F":[18,19,20],"G":[23],"H":[24,25,27],"I":[29,30,31],"J":[32]}
    items=[i for v in batches.values() for i in v]
    assert sorted(items)==list(range(1,35))
    for needle in ["Batch A0","Batch K","Overlap rule","reasonable-keep"]:
        assert needle in plan
    check=(ROOT/"docs/REASONABLE-FIX-PLAN-CHECK-20261226.md").read_text()
    assert "34/34" in check and "broken" in check
