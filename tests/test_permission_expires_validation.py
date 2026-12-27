"""临时授权 expires_at 校验：畸形/过去/无时区不得 fail-open。"""
from __future__ import annotations
from datetime import datetime, timedelta, timezone
import pytest
from src.permission_center.service import PermissionCenterService, PermissionValidationError, empty_grants
from src.permission_center.store import PermissionCenterStore
from src.workbench.agent_registry import WorkbenchAgentRegistry
from src.workbench.store import WorkbenchStore

@pytest.fixture()
def svc(tmp_path):
    db = str(tmp_path / "workbench.db")
    registry = WorkbenchAgentRegistry(db)
    WorkbenchStore(db).create_bot("alice", {"id": "agent-1", "name": "agent-1"})
    return PermissionCenterService(store=PermissionCenterStore(str(tmp_path / "perm.db")), agent_exists=registry.exists)

def _grants():
    g = empty_grants(); g["filesystem"]["read"] = "granted"; return g

@pytest.mark.parametrize("bad", ["9999", "not-a-date", "2999-13-99T99:99:99+00:00", "2999-01-01", "2999-01-01T00:00:00", ""])
def test_malformed_expires_rejected(svc, bad):
    with pytest.raises(PermissionValidationError):
        svc.set_agent_permission("agent-1", "custom", grants=_grants(), expires_at=bad)
    assert svc.evaluate("agent-1", "filesystem", "read")["allowed"] is False

def test_past_expires_rejected(svc):
    past = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
    with pytest.raises(PermissionValidationError):
        svc.grant_all("agent-1", confirm=True, expires_at=past)

def test_offset_expires_normalized_to_utc(svc):
    future = datetime.now(timezone.utc) + timedelta(hours=2)
    offset = future.astimezone(timezone(timedelta(hours=8))).isoformat()
    view = svc.set_agent_permission("agent-1", "custom", grants=_grants(), expires_at=offset)
    assert view["expires_at"].endswith("+00:00")
    assert svc.evaluate("agent-1", "filesystem", "read")["allowed"] is True

def test_z_suffix_accepted(svc):
    future = (datetime.now(timezone.utc) + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    view = svc.set_agent_permission("agent-1", "custom", grants=_grants(), expires_at=future)
    assert view["expired"] is False

def test_legacy_malformed_row_fail_closed(svc):
    svc.set_agent_permission("agent-1", "custom", grants=_grants())
    row = svc.store.get_agent_permission("agent-1"); row["expires_at"] = "9999"
    svc.store.upsert_agent_permission(row)
    r = svc.evaluate("agent-1", "filesystem", "read")
    assert r["allowed"] is False and r["capability_state"] == "denied"
    assert svc.get_agent_permission("agent-1")["expired"] is True
