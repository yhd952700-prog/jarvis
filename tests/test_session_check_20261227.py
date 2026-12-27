"""Session residual check 2026-12-27: auth + desktop sessions."""

import pytest

from src.ai.desktop_control.service import (
    DesktopSessionService, SessionNotFoundError)
from src.security.authentication import Session, SessionManager


def test_auth_ttl_idle_judged():
    for bad in ("86400", True, float("nan"), float("inf"), ["x"]):
        with pytest.raises(ValueError):
            SessionManager(session_ttl=bad)
        with pytest.raises(ValueError):
            SessionManager(idle_timeout=bad)
    m = SessionManager(session_ttl=10 ** 12, idle_timeout=10 ** 12)
    s = m.create_session("alice")
    assert s.expires_at - s.created_at <= 30 * 86400


def test_auth_create_identity_metadata_judged():
    m = SessionManager()
    for bad_user in (["alice"], "  ", "role:admin", None, 123):
        with pytest.raises(ValueError):
            m.create_session(bad_user)
    with pytest.raises(ValueError):
        m.create_session("alice", metadata=[("k", 1)])
    with pytest.raises(ValueError):
        m.create_session("alice", metadata={"x": object()})
    with pytest.raises(ValueError):
        m.create_session("alice", ip_address=["1.2.3.4"])
    with pytest.raises(ValueError):
        m.create_session("alice", user_agent="x\r\nInjected: 1")
    s = m.create_session(" human:alice ", metadata={"k": 1})
    assert s.user_id == "alice" and s.metadata == {"k": 1}


def test_auth_lookup_and_tampered_rows_fail_closed():
    m = SessionManager()
    s = m.create_session("alice")
    assert m.get_session(["x"]) is None
    assert m.end_session(["x"]) is False
    assert m.list_user_sessions(["alice"]) == []
    assert m.end_all_user_sessions(["alice"]) == 0
    s.is_active = "false"
    assert m.get_session(s.session_id) is None
    s.is_active = True
    s.last_activity_at = float("inf")
    assert m.get_session(s.session_id) is None
    m._sessions["bad"] = {"secret": "x"}
    assert m.get_session("bad") is None
    assert m.list_user_sessions("alice") == [s]
    assert m.cleanup_expired() >= 1
    assert "bad" not in m._sessions


def test_auth_session_direct_construct_judged():
    with pytest.raises(ValueError):
        Session(session_id=["x"], user_id="alice", created_at=1.0,
                expires_at=2.0, last_activity_at=1.0)
    with pytest.raises(ValueError):
        Session(session_id="abc", user_id=["alice"], created_at=1.0,
                expires_at=float("nan"), last_activity_at=1.0)
    with pytest.raises(ValueError):
        Session(session_id="abc", user_id="alice", created_at=1.0,
                expires_at=2.0, last_activity_at=1.0, is_active="false")


def test_desktop_session_residual_judged(tmp_path):
    for bad in ("1800", True, float("nan"), ["x"]):
        with pytest.raises(ValueError):
            DesktopSessionService(
                approval_timeout_seconds=bad, lock_root=tmp_path)
    with pytest.raises(ValueError):
        DesktopSessionService(lock_root=["/tmp"])
    d = DesktopSessionService(lock_root=tmp_path)
    with pytest.raises(SessionNotFoundError) as exc:
        d.session_status(["dcs_secret"])
    assert "dcs_secret" not in str(exc.value)
    assert d.list_sessions(["sp1"]) == []
    assert d._teach_record_hook(["alice"]) is None
    assert d._teach_record_hook("role:admin") is None
