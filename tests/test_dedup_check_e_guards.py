"""dedup-check-e: AuditStore/IdentityManager/TeamStore/ModelRegistry each one canonical name."""
import pathlib,re
ROOT=pathlib.Path(__file__).resolve().parents[1]
def defs(name):
 out=[]
 for p in (ROOT/"src").rglob("*.py"):
  if re.search(rf"^class {name}\b",p.read_text(errors="ignore"),re.M): out.append(str(p.relative_to(ROOT)))
 return sorted(out)
def test_canonical_names_unique():
 assert defs("AuditStore")==["src/kernels/audit/__init__.py"]
 assert defs("IdentityManager")==["src/kernels/identity/__init__.py"]
 assert defs("TeamStore")==["src/ai/team_store.py"]
 assert defs("ModelRegistry")==["src/models/registry.py"]
def test_domain_names_exist():
 assert defs("LegacyJsonAuditStore")==[]  # repay4-next57: src/audit deleted
 assert defs("AuditTrailStore")==["src/security/audit_trail.py"]
 assert defs("ArchivedIdentityManager")==[]  # repay4-next57: src/identity deleted
 assert defs("SquadTaskStore")==["src/team/store.py"]
 assert defs("GatewayModelRegistry")==["src/model_gateway/model_registry.py"]
 assert defs("GatewayRegisteredModel")==["src/model_gateway/model_registry.py"]
