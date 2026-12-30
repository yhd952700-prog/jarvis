"""proof39: accounts retain faces migrated to formal /v1/owner/members, old deleted."""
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
def test_formal_owner_member_faces_exist_not_deprecated():
    allops,dep=_ops()
    for op in [("get","/v1/owner/members/{principal}"),("get","/v1/owner/members/{principal}/usage")]:
        assert op in allops and op not in dep
def test_old_accounts_faces_deleted():
    allops,_=_ops()
    assert ("get","/v1/accounts/{principal}") not in allops
    assert ("get","/v1/accounts/{principal}/usage") not in allops
    client=(ROOT/"frontend/src/generated/api-client.ts").read_text(encoding="utf-8"); assert client.strip()
    assert "/v1/accounts/{principal}" not in client
    assert "/v1/owner/members/{principal}" in client
def test_deprecated_total_is_11():
    assert len(_ops()[1])==11
