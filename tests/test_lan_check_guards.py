"""lan-check guards (2026-12-27).

LAN residual surfaces: gateway lan_access private-IP/subnet/
notice/enable-error and scripts/ops/lan_relay host judgement,
address enumeration, connections, pair snapshot and guards.
Garbage fails closed: 0.0.0.0/public/hostname never bind or ride
urls, containers never echo as repr, tampered state never crashes.
"""
from __future__ import annotations

import importlib.util
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
RELAY_PATH = ROOT / "scripts" / "ops" / "lan_relay.py"


def _load_relay():
    spec = importlib.util.spec_from_file_location(
        "lan_relay_lan_check", RELAY_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _state(mod, tmp_path, lan_host="192.168.1.5"):
    return mod.RelayState(
        backend_host="127.0.0.1", backend_port=8080,
        lan_host=lan_host, lan_port=8090, admin_port=8091,
        devices=mod.DeviceStore(tmp_path / "devices.json"),
        admin_token="t" * 32)


def test_private_ipv4_and_subnet_judged():
    from src.gateway import lan_access as la
    from src.common.device_value import subnet_or_none

    for bad in ("0.0.0.0", "255.255.255.255", "240.0.0.1",
                "192.0.2.1", "198.51.100.1", "8.8.8.8",
                "127.0.0.1", "169.254.1.5", "224.0.0.1",
                {"secret": "x"}, 123, None, ""):
        assert la._private_ipv4(bad) is None, bad
        assert la._subnet_of(bad) is None, bad
    assert la._private_ipv4("192.168.1.5") == "192.168.1.5"
    assert la._private_ipv4("10.0.0.5") == "10.0.0.5"
    assert la._private_ipv4("172.16.0.5") == "172.16.0.5"
    # CGNAT (Tailscale-style) is a real LAN-ish bind, relay already took it
    assert la._private_ipv4("100.64.1.5") == "100.64.1.5"
    assert la._subnet_of("192.168.1.5") == "192.168.1.0/24"
    for bad in ("0.0.0.0/0", "8.8.8.0/24", "192.0.2.0/24",
                {"secret": "x"}, "garbage"):
        assert subnet_or_none(bad) is None, bad
    assert subnet_or_none("192.168.1.0/24") == "192.168.1.0/24"
    assert subnet_or_none("100.64.0.0/24") == "100.64.0.0/24"


def test_notice_container_never_echoes(monkeypatch):
    from src.gateway import lan_access as la

    monkeypatch.setattr(la, "_load_settings", lambda: {})
    monkeypatch.setattr(la, "_listen_port", lambda: 8080)
    rt = la._Runtime()
    rt.disable(notice={"secret": "TOPSECRET"}, persist=False)
    out = rt._status_locked()
    assert out["notice"] is None
    rt.disable(notice="已关闭。", persist=False)
    assert rt._status_locked()["notice"] == "已关闭。"
    rt._notice = "x" * 100000
    notice = rt._status_locked()["notice"]
    assert notice is None or len(notice) <= 512


def test_enable_oserror_never_echoes_raw(monkeypatch):
    from fastapi import HTTPException

    from src.gateway import lan_access as la

    monkeypatch.setattr(la, "_default_lan_ip", lambda: "192.168.1.5")
    monkeypatch.setattr(la, "_listen_port", lambda: 8080)

    def boom(**kwargs):
        raise OSError("TOPSECRET bind failed")

    monkeypatch.setattr(
        la, "_load_relay",
        lambda: types.SimpleNamespace(start_inline=boom))
    rt = la._Runtime()
    with pytest.raises(HTTPException) as caught:
        rt.enable("owner")
    assert "TOPSECRET" not in str(caught.value.detail)


def test_relay_host_judged(tmp_path):
    mod = _load_relay()
    for bad in ("8.8.8.8", "evil.example.com", {"secret": "x"},
                "240.0.0.1", "192.0.2.1", "garbage", 123):
        with pytest.raises(ValueError):
            _state(mod, tmp_path, lan_host=bad)
    # explicit CLI wildcard / loopback test bind stay possible
    for ok in ("0.0.0.0", "::", "", "127.0.0.1",
               "192.168.1.5", "100.64.1.5"):
        state = _state(mod, tmp_path, lan_host=ok)
        assert "evil" not in str(state.lan_urls())
    # inline (gateway switch) must bind one private address only
    for bad in ("0.0.0.0", "::", "", "127.0.0.1", "8.8.8.8"):
        with pytest.raises(ValueError):
            mod.start_inline(lan_host=bad, lan_port=8090)


def test_lan_addresses_garbage_items(monkeypatch):
    mod = _load_relay()
    monkeypatch.setattr(
        mod.socket, "gethostbyname_ex",
        lambda host: (host, [], [
            "0.0.0.0", "8.8.8.8", "192.168.1.5", "100.64.1.5",
            "240.0.0.1", "192.0.2.1", {"x": 1}, None, "",
            "192.168.1.5"]))
    assert mod._lan_ipv4_addresses() == ["192.168.1.5", "100.64.1.5"]


def test_connections_and_pair_and_guards_tampered(tmp_path):
    mod = _load_relay()
    state = _state(mod, tmp_path)
    for bad in ({"secret": "x"}, ["a"], 123, "", None):
        state.register_connection(bad, object())
        state.unregister_connection(bad, object())
        assert state.close_device_connections(bad) == 0
    assert state.connections == {}
    state.register_connection("dev1", object())
    assert state.online_device_ids() == {"dev1"}
    state.notify_gateway_revoked({"secret": "TOPSECRET"})

    state.pair_expires_at = {"secret": "x"}
    snap = state.pair_snapshot()
    assert snap["pair_expires_in"] == 0
    assert state.consume_code(snap["pair_code"]) is False
    state.pair_code = {"secret": "TOPSECRET"}
    state.pair_expires_at = 9999999999
    status = state.status()
    assert "TOPSECRET" not in str(status)

    guard = mod.LoginGuard()
    guard._blocked_until["a|1.1.1.1"] = {"secret": "x"}
    assert guard.blocked_for("a", "1.1.1.1") == 0
    pair = mod.PairGuard()
    pair._locked_until["1.1.1.1"] = "9999999999"
    assert pair.blocked_for("1.1.1.1") == 0
    pair._global_failures = {"x": 1}
    assert pair.global_exhausted() is True
    pair.register_failure({"secret": "x"})
    assert pair.blocked_for({"secret": "x"}) == 0
