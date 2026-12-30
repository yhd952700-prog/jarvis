"""proof38: a3m retain self faces migrated to formal /v1/me, old deleted."""
import re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
def _ops():
    txt=(ROOT/"openapi.yaml").read_text(encoding="utf-8"); assert txt.strip()
    dep=set(); allops=set()
    for path,body in re.findall(r"^  (/v1/\S+):\n(.*?)(?=^  /v1/|\Z)",txt,re.M|re.S):
        for m in re.finditer(r"^    (get|post|put|delete|patch):\n(.*?)(?=^    (?:get|post|put|delete|patch):|\Z)",body,re.M|re.S):
            allops.add((m.group(1),path))
            if "deprecated: true" in m.group(2): dep.add((m.group(1),path))
    return allops,dep
def test_formal_me_faces_exist_not_deprecated():
    allops,dep=_ops()
    for op in [("get","/v1/me/export"),("get","/v1/me/usage-policy")]:
        assert op in allops and op not in dep
def test_old_a3m_faces_deleted():
    allops,_=_ops()
    assert ("get","/v1/a3m/me/export") not in allops
    assert ("get","/v1/a3m/me/usage-policy") not in allops
    for rel in ["ui2-workbench/index.html","ui2-clean/index.html"]:
        t=(ROOT/rel).read_text(encoding="utf-8"); assert t.strip()
        assert "/v1/a3m/me/" not in t and "/v1/me/export" in t and "/v1/me/usage-policy" in t
def test_deprecated_total_is_11():
    assert len(_ops()[1])==11
