"""device-check-b guards (2026-12-27).

Residual device surfaces: LAN-access switch/settings/snapshot/
revoke (gateway/lan_access.py) and trust read face
(gateway/trust.py). Garbage must fail closed: "false" never
auto-enables LAN or fakes trust valid/active, containers never
ride as repr, one bad device row never blocks revoke-all.
"""
from __future__ import annotations

import types

import pytest


def test_resume_false_string_never_auto_enables(monkeypatch):
    from src.gateway import lan_access as la

    rt = la._Runtime()
    calls = []
    monkeypatch.setattr(la, "_load_settings",
                        lambda: {"enabled": "false", "subnet": "x"})
    monkeypatch.setattr(la, "_default_lan_ip", lambda: "192.168.1.5")
    monkeypatch.setattr(rt, "enable", lambda p="": calls.append(p))
    rt.resume()
    assert calls == []
    # real True resumes, container principal never rides as repr
    rt2 = la._Runtime()
    monkeypatch.setattr(
        la, "_load_settings",
        lambda: {"enabled": True, "principal": {"secret": "tok"}})
    monkeypatch.setattr(rt2, "enable", lambda p="": calls.append(p))
    rt2.resume()
    assert calls == [""]


def test_status_off_garbage_port_subnet_never_crash(monkeypatch):
    from src.gateway import lan_access as la

    rt = la._Runtime()
    monkeypatch.setattr(la, "_listen_port", lambda: 8080)
    for bad in ({"secret": "x"}, True, 99999999, "8080", -1):
        monkeypatch.setattr(
            la, "_load_settings",
            lambda bad=bad: {"port": bad, "subnet": {"secret": "y"}})
        out = rt._status_locked()
        assert out["port"] == 8080 and out["subnet"] is None
    monkeypatch.setattr(
        la, "_load_settings",
        lambda: {"port": 9090, "subnet": "192.168.1.0/24"})
    out = rt._status_locked()
    assert out["port"] == 9090 and out["subnet"] == "192.168.1.0/24"


def test_status_snapshot_garbage_judged():
    from src.gateway import lan_access as la

    rt = la._Runtime()
    rt._relay = types.SimpleNamespace(
        lan_host="192.168.1.5", lan_port=8080,
        status=lambda: {
            "lan_urls": "http://x", "pair_code": {"secret": "p"},
            "pair_expires_in": {"s": 1}, "pair_urls": "http://pair",
            "devices": "dev1", "online_count": "false"})
    out = rt._status_locked()
    assert out["urls"] == [] and out["pair_url"] is None
    assert out["pair_code"] is None and out["pair_expires_in"] == 0
    assert out["devices"] == [] and out["online_count"] == 0
    assert "secret" not in repr(out)


def test_confirm_risk_strict_bool_only():
    from pydantic import ValidationError

    from src.gateway import lan_access as la

    assert la.LanAccessEnableRequest(confirm_risk=True).confirm_risk is True
    for bad in ("true", "yes", 1):
        with pytest.raises(ValidationError):
            la.LanAccessEnableRequest(confirm_risk=bad)


def test_trust_summaries_never_fake_valid_active():
    from src.gateway import trust as tr

    score = types.SimpleNamespace(
        level={"secret": "lvl"}, score=float("nan"),
        valid_until={"secret": "t"}, is_expired="false")
    out = tr._score_summary(None, score)
    assert out["is_expired"] is False and out["score"] is None
    assert out["expires_at"] is None and "secret" not in repr(out)
    link = types.SimpleNamespace(
        from_entity={"s": 1}, to_entity="b", trust_score={"s": 2},
        scope=["x"], active="false", expires_at=["t"], is_expired=1)
    lout = tr._chain_link_summary(link)
    assert lout["active"] is False and lout["is_expired"] is False
    assert lout["trust_score"] is None and "secret" not in repr(lout)
    chain = types.SimpleNamespace(
        source="a", target="a", composite_score="high", scope=None,
        valid="false", computed_at={"secret": "now"}, links="bad")
    cout = tr._chain_summary(chain)
    assert cout["valid"] is False and cout["links"] == []
    assert cout["composite_score"] is None
    assert cout["computed_at"] is None and "secret" not in repr(cout)


def test_revoke_all_bad_row_never_blocks_rest(monkeypatch):
    from src.gateway import lan_access as la

    notified = []

    class FakeDevices:
        @staticmethod
        def clear():
            return [{"id": "d1"}, "bad-row", {"id": "d2"}]

    state = types.SimpleNamespace(
        devices=FakeDevices(),
        notify_gateway_revoked=lambda i: notified.append(i),
        close_all_connections=lambda: None,
        rotate_pair_code=lambda: None,
        pair_guard=types.SimpleNamespace(reset=lambda: None))
    rt = la._Runtime()
    rt._relay = types.SimpleNamespace(relay=state)
    monkeypatch.setattr(
        la, "_load_relay",
        lambda: types.SimpleNamespace(
            _revoke_tokens=lambda s, r: None))
    out = rt.revoke_all()
    assert notified == ["d1", "d2"] and out["revoked"] == 2
