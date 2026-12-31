"""Grant check B 2026-12-27 guards (docs/GRANT-CHECK-20261226.md B节).

Residual grant faces: error/audit echo of garbage grant inputs,
identity grant/revoke reason shape, etcd lease grant TTL/ID shape,
desktop whitelist denial echo.  Garbage must never ride an error
message or audit record, and a garbage lease grant must fail
closed as CoordinationUnavailableError, never crash raw or
coerce into a live lease.
"""
import pytest

SECRET = {"token": "SECRET123"}


def test_export_grant_scope_error_never_echoes_garbage(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_EXPORT_AUTH_DB", str(tmp_path / "g.db"))
    from src.gateway.export_authorization import create_grant
    with pytest.raises(ValueError) as exc:
        create_grant(owner="a", grantee="b", scope_type=SECRET)
    assert "SECRET123" not in str(exc.value)


def test_sovereignty_grant_errors_never_echo_garbage():
    from src.kernels._sovereignty import revoke_grant
    with pytest.raises(KeyError) as exc:
        revoke_grant(SECRET)
    assert "SECRET123" not in str(exc.value)


def test_governance_grant_denied_audit_never_carries_garbage(tmp_path):
    from src.ai.governance_control import GovernanceControl, GovernanceError
    audits = []
    gc = GovernanceControl(
        state_path=tmp_path / "gov.json",
        audit_fn=lambda *a, **k: audits.append((a, k)))
    with pytest.raises(GovernanceError):
        gc.grant_tool(SECRET, SECRET, actor="x", owner=False)
    assert audits and "SECRET123" not in repr(audits)


def test_identity_grant_revoke_reason_shape(tmp_path, monkeypatch):
    monkeypatch.setenv("AUDIT_DB_PATH", str(tmp_path / "audit.db"))
    from src.kernels.identity import IdentityManager, IdentityScope
    im = IdentityManager()
    assert im.grant_permission(
        "system", "perm.x", scope=IdentityScope.L0, reason=SECRET) is False
    assert all("SECRET123" not in repr(e.reason) for e in im._audit_log)
    assert im.grant_permission(
        "system", "perm.x", scope=IdentityScope.L0, reason="ok") is True
    assert im.revoke_permission("system", "perm.x", reason=SECRET) is False
    assert all("SECRET123" not in repr(e.reason) for e in im._audit_log)
    # garbage-reason revoke must not have revoked
    assert im.revoke_permission("system", "perm.x", reason="done") is True


def _kv(response):
    from src.distribution.coordination import _EtcdHttpAdapter
    kv = object.__new__(_EtcdHttpAdapter)
    kv._leases = {}
    kv._post = lambda path, payload: response
    return kv


def test_etcd_grant_ttl_garbage_fails_closed():
    from src.distribution.coordination import CoordinationUnavailableError
    for ttl in (SECRET, float("nan"), float("inf"), True, "30", -5, 0,
                10 ** 30):
        with pytest.raises(CoordinationUnavailableError):
            _kv({"ID": "42"}).grant_ttl(ttl)
    assert _kv({"ID": "42"}).grant_ttl(30) == 42
    assert _kv({"ID": 42}).grant_ttl(30.0) == 42


def test_etcd_grant_id_garbage_fails_closed():
    from src.distribution.coordination import CoordinationUnavailableError
    for lease_id in (SECRET, "-3", "0", "abc", 3.5, True, None, ""):
        kv = _kv({"ID": lease_id})
        with pytest.raises(CoordinationUnavailableError) as exc:
            kv.grant_ttl(30)
        assert "SECRET123" not in str(exc.value)
        assert kv._leases == {}


def test_desktop_whitelist_denial_never_echoes_garbage():
    from src.ai.desktop_control.service import (
        DesktopSessionService, WhitelistDeniedError)
    svc = object.__new__(DesktopSessionService)
    svc._whitelist_check = lambda bot, tool: False
    with pytest.raises(WhitelistDeniedError) as exc:
        svc._check_whitelist(SECRET)
    assert "SECRET123" not in str(exc.value)
