"""proof42: a2a backup retain faces migrated to formal /v1/me/backup, old deleted."""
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
OPS=[("get","/backup/status"),("get","/backup/list"),("post","/backup/restore"),("post","/backup/restore-latest"),("post","/backup/drill"),("post","/backup/run-now")]
def test_formal_me_backup_faces_exist_not_deprecated():
    allops,dep=_ops()
    for method,suffix in OPS:
        op=(method,"/v1/me"+suffix); assert op in allops and op not in dep
def test_old_a2a_backup_faces_deleted_and_callers_migrated():
    allops,_=_ops()
    for method,suffix in OPS:
        assert (method,"/v1/a2a"+suffix) not in allops
    client=(ROOT/"frontend/src/generated/api-client.ts").read_text(encoding="utf-8"); assert client.strip()
    assert "/v1/a2a/backup" not in client
    assert "/v1/me/backup" in client
    for rel in ["ui2-clean/index.html","ui2-workbench/index.html"]:
        html=(ROOT/rel).read_text(encoding="utf-8"); assert html.strip()
        assert "/v1/a2a/backup" not in html
        assert "/v1/me/backup" in html
def test_deprecated_total_is_0():
    assert len(_ops()[1])==0
