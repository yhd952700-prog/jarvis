"""dedup-check-p: same-name groups next batch, canonical names unique."""
import pathlib, re
ROOT = pathlib.Path(__file__).resolve().parents[1]
def defs(name):
    out = []
    for p in (ROOT / "src").rglob("*.py"):
        if re.search(rf"^class {name}\b", p.read_text(errors="ignore"), re.M):
            out.append(str(p.relative_to(ROOT)))
    return sorted(out)
def test_canonical_names_unique():
    assert defs("AllowlistEntryIn") == ["src/gateway/host_command_allowlist.py"]
    assert defs("AllowlistReplaceIn") == ["src/gateway/host_command_allowlist.py"]
    assert defs("CustomPresetPayload") == ["src/gateway/model_hub_api.py"]
    assert defs("DispatchBody") == ["src/gateway/a2a.py"]
    assert defs("EnableRequest") == ["src/gateway/workflow.py"]
    assert defs("GlobalDefaultPut") == ["src/gateway/model_hub_api.py"]
    assert defs("MigrateRequest") == ["src/gateway/tasks_api.py"]
    assert defs("OfferIn") == ["src/gateway/biz_api.py"]
    assert defs("PauseRequest") == ["src/gateway/governance_control.py"]
    assert defs("RollbackRequest") == ["src/upgrade/api.py"]
def test_domain_names_exist():
    assert defs("NetGuardAllowlistEntryIn") == ["src/gateway/net_guard_admin.py"]
    assert defs("NetGuardAllowlistReplaceIn") == ["src/gateway/net_guard_admin.py"]
    assert defs("A3mDispatchBody") == ["src/gateway/a3m.py"]
    assert defs("LanAccessEnableRequest") == ["src/gateway/lan_access.py"]
    assert defs("PermissionGlobalDefaultPut") == ["src/gateway/permission_center_api.py"]
    assert defs("WorkbenchMigrateRequest") == ["src/gateway/workbench.py"]
    assert defs("LifeOfferIn") == ["src/gateway/life_api.py"]
    assert defs("DesktopPauseRequest") == ["src/gateway/desktop_control.py"]
    assert defs("TaskMigrationRollbackRequest") == ["src/gateway/tasks_api.py"]
