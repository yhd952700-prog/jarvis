"""proof43: auth retain faces migrated to formal /v1/me/session, old deleted."""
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
OPS=[("get","/idle-lock"),("put","/idle-lock/settings"),("post","/lock"),("post","/unlock"),("post","/refresh")]
def test_formal_me_session_faces_exist_not_deprecated():
    allops,dep=_ops()
    for method,suffix in OPS:
        op=(method,"/v1/me/session"+suffix); assert op in allops and op not in dep
def test_old_auth_faces_deleted_and_callers_migrated():
    allops,_=_ops()
    for method,suffix in OPS:
        assert (method,"/v1/auth"+suffix) not in allops
    client=(ROOT/"frontend/src/generated/api-client.ts").read_text(encoding="utf-8"); assert client.strip()
    for suffix in ["/idle-lock","/lock","/unlock","/refresh"]:
        assert "/v1/auth"+suffix not in client
    assert "/v1/me/session/idle-lock" in client
    for rel in ["ui2-clean/index.html","ui2-workbench/index.html"]:
        html=(ROOT/rel).read_text(encoding="utf-8"); assert html.strip()
        assert "/v1/auth/idle-lock" not in html
        assert "/v1/me/session/idle-lock" in html
def test_deprecated_total_is_0():
    assert len(_ops()[1])==0
