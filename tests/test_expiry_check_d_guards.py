"""Expiry residual d guards: OAuth state TTL (connect-apps face),
desktop approval binding expiry, identity/trust validity windows,
stored token expiry read faces."""
import json
import math
import time
from datetime import timedelta
from types import SimpleNamespace

import pytest

from src.common.expiry_value import (
    expiry_moment_or_none,
    expires_at_within_or_none,
    validity_timedelta_or_none,
)


def test_expiry_value_helpers_judged():
    now = time.time()
    assert validity_timedelta_or_none(timedelta(days=1)) == timedelta(days=1)
    assert validity_timedelta_or_none(timedelta(0)) == timedelta(0)
    # negative stale windows are an existing trust-test contract,
    # bounded -- never a crash, never permanent
    assert validity_timedelta_or_none(timedelta(hours=-1)) == timedelta(hours=-1)
    for bad in ["30d", {"x": 1}, True, timedelta(days=999999999),
                timedelta(days=-999999999)]:
        assert validity_timedelta_or_none(bad) is None
    from datetime import datetime, timezone
    moment = datetime(2030, 1, 1, tzinfo=timezone.utc)
    assert expiry_moment_or_none(moment) is not None
    for bad in ["2030-01-01", {"x": 1}, 123, None, True]:
        assert expiry_moment_or_none(bad) is None
    assert expires_at_within_or_none(now + 600, now, 3600) == pytest.approx(now + 600)
    assert expires_at_within_or_none(str(int(now + 600)), now, 3600) is not None
    for bad in [math.inf, math.nan, True, {"x": 1}, "banana",
                now + 10 ** 9, 1e30, "99999999999"]:
        assert expires_at_within_or_none(bad, now, 3600) is None


def test_connect_apps_state_ttl_judged(tmp_path, monkeypatch):
    from src.integrations.connect_apps import ConnectAppsService
    from src.integrations.connection_center import (
        ConnectionCenter, InMemoryCredentialVault)
    center = ConnectionCenter(path=str(tmp_path / "cc.db"),
                              vault=InMemoryCredentialVault())
    svc = ConnectAppsService(center)
    account = svc.create_account("github", label="gh",
                                 owner_principal="hughes")
    monkeypatch.setenv("JARVIS_GITHUB_OAUTH_CLIENT_ID", "cid")
    for ttl in [math.inf, math.nan, -5, True, "600", {"x": 1}, 10 ** 9]:
        start = svc.begin_oauth(account["account_id"],
                                redirect_uri="http://127.0.0.1/cb",
                                state_ttl=ttl)
        assert start["state"]
        with svc._conn() as c:
            rows = c.execute(
                "SELECT expires_at FROM connection_oauth_pending"
            ).fetchall()
        assert rows
        for row in rows:
            assert math.isfinite(row[0])
            assert row[0] <= time.time() + 3600


def test_desktop_binding_expiry_judged(tmp_path):
    from src.ai.desktop_control.service import (
        BlockedError, DesktopSessionService)
    sess = {"session_id": "s1", "space_id": "sp", "bot_key": "bot",
            "owner_account_id": "hughes", "actor": "hughes"}
    for bad in [math.inf, math.nan, {"x": 1}, "banana", 1e30,
                time.time() + 10 ** 9, time.time() - 10]:
        store = SimpleNamespace(create_approval=lambda **kw: {
            "approval_id": "a1", "expires_at": bad})
        svc = DesktopSessionService(
            workflow_store=store, approval_binding_root=str(tmp_path),
            approval_timeout_seconds=1800)
        with pytest.raises(BlockedError):
            svc._request_approval(dict(sess), "click", {"x": 1})
    store = SimpleNamespace(create_approval=lambda **kw: {
        "approval_id": "a2", "expires_at": time.time() + 600})
    svc = DesktopSessionService(
        workflow_store=store, approval_binding_root=str(tmp_path),
        approval_timeout_seconds=1800)
    assert svc._request_approval(
        dict(sess), "click", {"x": 1})["status"] == "pending_approval"


def test_workbench_draft_prune_judged():
    import src.gateway.workbench as wb
    now = time.time()
    wb._creation_drafts.clear()
    wb._creation_drafts.update({
        "ok": {"expires_at": now + 600, "owner": "h"},
        "past": {"expires_at": now - 1, "owner": "h"},
        "inf": {"expires_at": math.inf, "owner": "h"},
        "huge": {"expires_at": now + 10 ** 9, "owner": "h"},
        "garbage": {"expires_at": {"x": 1}, "owner": "h"},
        "text": {"expires_at": "banana", "owner": "h"},
        "notdict": "junk",
        "missing": {"owner": "h"},
    })
    wb._prune_creation_drafts(now)
    assert list(wb._creation_drafts) == ["ok"]
    wb._creation_drafts.clear()


def test_trust_validity_judged():
    from src.kernels.trust import TrustManager, TrustScore
    mgr = TrustManager()
    assert mgr.assign_score(
        "e1", 0.9, valid_in=timedelta(days=1)).is_expired is False
    assert mgr.assign_score(
        "e2", 0.9, valid_in=timedelta(0)).is_expired is True
    for bad in ["30d", {"x": 1}, True, timedelta(days=999999999)]:
        with pytest.raises(ValueError):
            mgr.assign_score("e3", 0.9, valid_in=bad)
        with pytest.raises(ValueError):
            mgr.update_score("e1", 0.01, valid_in=bad)
    score = TrustScore(entity_id="x")
    score.valid_until = "2999"
    assert score.is_expired is True


def test_stored_token_expiry_read_judged(tmp_path):
    from src.integrations.connection_center import (
        ConnectionCenter, InMemoryCredentialVault, TokenRefreshError)
    center = ConnectionCenter(path=str(tmp_path / "cc.db"),
                              vault=InMemoryCredentialVault())
    center.upsert_connected("github", scopes=[],
                            credential_ref="connctr/github",
                            visible_bots=["bot-1"])
    for bad in [1e30, "99999999999", time.time() + 20 * 365 * 86400]:
        center.vault.set("connctr/github", json.dumps(
            {"access_token": "tok", "expires_at": bad}))
        with pytest.raises(TokenRefreshError):
            center.valid_access_token("github")
    center.upsert_connected("github", scopes=[],
                            credential_ref="connctr/github",
                            visible_bots=["bot-1"])
    center.vault.set("connctr/github", json.dumps(
        {"access_token": "tok", "expires_at": time.time() + 3600}))
    assert center.valid_access_token("github") == "tok"
