"""confirm-check: ticket expiry tamper + confirm switch fail-closed."""
import sqlite3

import pytest

from src.automation.confirm import SqliteConfirmationBroker
from src.automation.contracts import AutomationError


def _broker(tmp_path, now):
    return SqliteConfirmationBroker(
        str(tmp_path / "t.db"), clock=lambda: now[0])


def _issue(b):
    return b.issue(principal="alice", principal_kind="human",
                   session_id="s1", step_no=1,
                   action_fingerprint="fp1", preview="x",
                   ttl_seconds=10)


def _consume(b, t):
    return b.consume(ticket=t.ticket, principal="alice",
                     session_id="s1", step_no=1,
                     action_fingerprint="fp1")


def test_tampered_expiry_never_consumes(tmp_path):
    now = [1000.0]
    b = _broker(tmp_path, now)
    for val in ("garbage", "9999999999", float("inf"), 9999999999.0):
        t = _issue(b)
        now[0] = 2000.0
        conn = sqlite3.connect(str(tmp_path / "t.db"))
        conn.execute(
            "UPDATE automation_confirmation_tickets SET expires_at=? "
            "WHERE status='pending'", (val,))
        conn.commit(); conn.close()
        result = _consume(b, t)
        assert result.ok is False, val
        now[0] = 1000.0


def test_issue_bounds_and_db_path(tmp_path):
    now = [1000.0]
    b = _broker(tmp_path, now)
    with pytest.raises(AutomationError):
        b.issue(principal="a" * 100000, principal_kind="human",
                session_id="s1", step_no=1,
                action_fingerprint="fp1", preview="x")
    with pytest.raises((ValueError, AutomationError)):
        SqliteConfirmationBroker("")
    with pytest.raises((ValueError, AutomationError)):
        SqliteConfirmationBroker({"k": "SECRET"})
    # legit still works
    assert _consume(b, _issue(b)).ok is True


def test_host_switch_stored_only_real_bool(tmp_path, monkeypatch):
    f = tmp_path / "c.json"
    monkeypatch.setenv("JARVIS_HOST_COMMAND_CONFIRM_FILE", str(f))
    monkeypatch.delenv("JARVIS_HOST_COMMAND_CONFIRM", raising=False)
    from src.ai.host_command import confirm as C
    for payload in ('{"confirmation_enabled":"false"}',
                    '{"confirmation_enabled":0}',
                    '{"confirmation_enabled":false,"pad":"'
                    + "x" * 200000 + '"}'):
        f.write_text(payload)
        C.reload()
        assert C.stored_enabled() is True, payload[:40]
    f.write_text('{"confirmation_enabled":false}')
    C.reload()
    assert C.stored_enabled() is False


def test_host_switch_set_whitelist_and_bounds(tmp_path, monkeypatch):
    f = tmp_path / "c.json"
    monkeypatch.setenv("JARVIS_HOST_COMMAND_CONFIRM_FILE", str(f))
    monkeypatch.setenv("JARVIS_HOST_COMMAND_CONFIRM", "SECRETVAL")
    from src.ai.host_command import confirm as C
    f.write_text('{"api_key":"SECRET","confirmation_enabled":true}')
    with pytest.raises(ValueError):
        C.set_confirmation_enabled(False, updated_by="x" * 100000)
    with pytest.raises(ValueError):
        C.set_confirmation_enabled(False, updated_by="a\nb")
    C.set_confirmation_enabled(False, updated_by="alice")
    assert "SECRET" not in f.read_text()
    assert C.describe()["env_value"] == ""
