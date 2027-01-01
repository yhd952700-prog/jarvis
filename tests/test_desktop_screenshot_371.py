"""Wave 3 leftover 371 retest: computer screenshot after B3 whitelist data plane.

The B3 whitelist data plane is in place: the desktop-control default
service binds its whitelist checkpoint to
``src.ai.governance_control.is_tool_allowed``; ``GovernanceControl.grant_tool``
is owner-only and audited; ungranted bots get 403 ``whitelist_denied``
by fail-closed default. This retest proves the full HTTP flow against
the real gateway router:

* ungranted bot: POST /v1/desktop-control/sessions -> 403 whitelist_denied;
* granted bot: create (201) -> list -> screenshot action -> audit -> close;
* a second, ungranted bot stays denied after the first is granted.

Honest scope (Wave 3 note stands): on Linux the FakeComputerBackend
returns a sha256 + byte count for screenshots, no real-time image.
The screenshot action result carries ``kind == "screenshot"`` and
``detail.sha256`` / ``detail.bytes``, and the session audit records the
screenshot (the controller used to return ``kind == "wait"`` without
logging anything — fixed by this retest, see controller.py).
"""

from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient

from src.ai import governance_control as gov_mod
from src.ai.desktop_control import service as svc_mod
from src.ai.governance_control import GovernanceControl
from src.computer.backends.fake import FakeComputerBackend
from src.computer.lease import ComputerLeaseRegistry
from src.gateway.main import get_app
from src.security.jwt_handler import create_access_token
from tests.auth_fixture import register_response

BOT = "bot-371"
OTHER_BOT = "bot-371-other"
OWNER = "owner-371"
OWNER_PASSWORD = "owner-371-password"
_HEX64 = re.compile(r"^[0-9a-f]{64}$")


@pytest.fixture
def gov(tmp_path, monkeypatch):
    ctl = GovernanceControl(tmp_path / "gov.json", audit_fn=lambda *a, **k: None)
    monkeypatch.setattr(gov_mod, "_default", ctl)
    return ctl


@pytest.fixture
def client(tmp_path, monkeypatch):
    # 现行契约：本机桌面逐 Space 默认关，调用方必须显式传已 opt-in
    # 的 space_id；fake 后端只许测试注入，生产默认仍 fail-closed。
    registry = ComputerLeaseRegistry(str(tmp_path / "leases.db"))
    registry.set_space_desktop_enabled(
        "space-371", True, company_id="company-371")
    service = svc_mod.DesktopSessionService(
        whitelist_check=gov_mod.is_tool_allowed,
        backend_factory=lambda: (FakeComputerBackend(), FakeComputerBackend()),
        lock_root=tmp_path,
        computer_registry=registry,
    )
    monkeypatch.setattr(svc_mod, "get_default_service", lambda: service)
    svc_mod.reset_default_service()
    try:
        yield TestClient(get_app(), raise_server_exceptions=False)
    finally:
        svc_mod.reset_default_service()
        registry.close()


def _owner_auth(client) -> dict:
    """Register the root account (first registration, dev mode) and mint
    its token. The desktop-control router is owner-gated (``_require_owner``)
    before the whitelist check, so the tests must call as the real root —
    a plain human token gets 403 ``not_owner`` and never reaches the
    whitelist seam."""
    resp = register_response(principal=OWNER, password=OWNER_PASSWORD)
    assert resp.status_code in (200, 201), resp.text
    # Use the real issued token (issue_token_for via the fixture):
    # a direct create_access_token mint is not bound to the account
    # session/epoch and can read AUTH_TOKEN_INVALID at the router.
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _human_auth() -> dict:
    token, _payload = create_access_token(
        "human-371-tester",
        roles=["admin"],
        ttl=600,
        metadata={"kind": "human", "scope": "L0"},
    )
    return {"Authorization": f"Bearer {token}"}


def test_non_owner_gets_not_owner_before_whitelist(client, gov):
    resp = client.post(
        "/v1/desktop-control/sessions",
        json={"bot_key": BOT},
        headers=_human_auth(),
    )
    assert resp.status_code == 403
    assert resp.json()["code"] == "not_owner"


def test_ungranted_bot_create_session_denied(client, gov):
    resp = client.post(
        "/v1/desktop-control/sessions",
        json={"bot_key": BOT},
        headers=_owner_auth(client),
    )
    assert resp.status_code == 403
    assert resp.json()["code"] == "whitelist_denied"


def test_granted_bot_screenshot_full_flow(client, gov):
    auth = _owner_auth(client)
    gov.grant_tool(BOT, svc_mod.TOOL_NAME, actor="owner", owner=True)

    created = client.post(
        "/v1/desktop-control/sessions",
        json={"bot_key": BOT, "actor": "owner",
              "space_id": "space-371", "company_id": "company-371"},
        headers=auth,
    )
    assert created.status_code == 201, created.text
    session = created.json()["session"]
    session_id = session["session_id"]
    assert session["status"] == "active"
    assert session["space_id"] == "space-371"
    assert session["company_id"] == "company-371"

    listed = client.get("/v1/desktop-control/sessions", headers=auth)
    assert listed.status_code == 200
    assert any(s["session_id"] == session_id for s in listed.json()["sessions"])

    shot = client.post(
        f"/v1/desktop-control/sessions/{session_id}/actions",
        json={"kind": "screenshot", "params": {}},
        headers=auth,
    )
    assert shot.status_code == 200, shot.text
    result = shot.json()["result"]
    assert shot.json()["status"] == "executed"
    assert result["kind"] == "screenshot"
    assert result["ok"] is True
    assert _HEX64.match(result["detail"]["sha256"])
    assert result["detail"]["bytes"] > 0

    audit = client.get(
        f"/v1/desktop-control/sessions/{session_id}/audit", headers=auth
    )
    assert audit.status_code == 200
    events = audit.json()["audit"]
    assert len(events) >= 1
    assert any(e["kind"] == "screenshot" and e["ok"] is True for e in events)
    assert all("kind" in e and "ts" in e for e in events)

    closed = client.post(
        f"/v1/desktop-control/sessions/{session_id}/close", headers=auth
    )
    assert closed.status_code == 200
    assert closed.json()["session"]["status"] == "closed"


def test_other_bot_still_denied_after_grant(client, gov):
    auth = _owner_auth(client)
    gov.grant_tool(BOT, svc_mod.TOOL_NAME, actor="owner", owner=True)
    resp = client.post(
        "/v1/desktop-control/sessions",
        json={"bot_key": OTHER_BOT},
        headers=auth,
    )
    assert resp.status_code == 403
    assert resp.json()["code"] == "whitelist_denied"
