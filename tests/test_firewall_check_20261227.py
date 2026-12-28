"""firewall-check: residual consumer/adapter/listener
shapes fail closed (probe-proved 2026-12-27)."""
from __future__ import annotations

import json

import pytest

import src.desktop.firewall as fw
import src.dual_engine.desktop_firewall_judgement as contract
from tests.test_desktop_check_c_20261227 import _faithful_fw


def _stub(monkeypatch, replies):
    monkeypatch.setattr(contract, "judge",
                        lambda m, s, p: _faithful_fw(m, p))
    monkeypatch.setattr(
        fw, "_run_powershell",
        lambda s, timeout=20.0: next(
            v for k, v in replies.items() if k in s))


_BASE = {
    "Get-NetFirewallProfile": (
        '[{"Name":"Private","Enabled":true}]', None),
    "Get-NetConnectionProfile": (
        '[{"Name":"WiFi","NetworkCategory":" Public "}]', None),
    "Get-NetFirewallRule": ("false", None),
}


def _inspect(monkeypatch, listeners):
    replies = dict(_BASE)
    replies["Get-NetTCPConnection"] = (json.dumps(listeners), None)
    _stub(monkeypatch, replies)
    return fw.inspect_firewall(8080)


def test_parse_error_not_swallowed(monkeypatch):
    _stub(monkeypatch, {"Get-NetFirewallProfile": ("not-json{", None)})
    rows, err = fw._query_list("Get-NetFirewallProfile")
    assert rows == [] and err
    info = _inspect(monkeypatch, [{
        "LocalAddress": "0.0.0.0", "LocalPort": 8080,
        "OwningProcess": 1}])
    # public category with surrounding space is still public
    assert info["public_networks"] == ["WiFi"]
    assert info["risk"] == "high"


def test_allow_garbage_is_unknown_not_false(monkeypatch):
    for out in ("banana SECRET", "true\nfalse", "", "yes"):
        _stub(monkeypatch, {"Get-NetFirewallRule": (out, None)})
        found, err = fw._query_allow_rule(8080)
        assert found is None and err and "SECRET" not in err
    _stub(monkeypatch, {"Get-NetFirewallRule": (" TRUE ", None)})
    assert fw._query_allow_rule(8080) == (True, None)
    _stub(monkeypatch, {"Get-NetFirewallRule": ("false", None)})
    assert fw._query_allow_rule(8080) == (False, None)


def test_listener_rows_judged(monkeypatch):
    # loopback range / mapped loopback are loopback-only
    for addr in ("127.0.0.2", "::ffff:127.0.0.1", "::1"):
        info = _inspect(monkeypatch, [{
            "LocalAddress": addr, "LocalPort": 8080,
            "OwningProcess": 1}])
        assert info["risk"] == "high", addr
        assert any("回环" in r for r in info["reasons"])
    # wrong-port / garbage-address rows never count as listening
    for row in ({"LocalAddress": "0.0.0.0", "LocalPort": 9999},
                {"LocalAddress": "garbage", "LocalPort": 8080},
                {"LocalAddress": "0.0.0.0"},
                {"LocalAddress": "0.0.0.0", "LocalPort": True},
                {"LocalAddress": {"api_key": "SECRET"},
                 "LocalPort": 8080}):
        info = _inspect(monkeypatch, [row])
        assert info["listeners"] == [], row
        assert "SECRET" not in json.dumps(info)
        assert any("没有监听" in r for r in info["reasons"])
        assert info["errors"], row
    # valid LAN listener still works
    info = _inspect(monkeypatch, [{
        "LocalAddress": "192.168.1.5", "LocalPort": 8080,
        "OwningProcess": 42}])
    assert info["listeners"] and info["risk"] == "high"  # public net
    assert fw._network_category(" DomainAuthenticated ") == \
        "DomainAuthenticated"
    assert fw._network_category("SECRET") == "Unknown"


def test_cli_invalid_port_honest(monkeypatch, capsys):
    import src.desktop.__main__ as main

    class Args:
        port = 99999
    assert main._cmd_firewall(Args()) == 2
    out = capsys.readouterr().out
    assert "99999" not in out and "error" in out
    Args.port = {"api_key": "SECRET"}
    assert main._cmd_firewall(Args()) == 2
    assert "SECRET" not in capsys.readouterr().out


def test_adapter_envelope_shapes_judged():
    assert contract.envelope_space_id(None) == "global_legacy"
    assert contract.envelope_space_id({"api_key": "SECRET"}) == \
        "global_legacy"
    with pytest.raises(contract.DesktopFirewallContractError):
        contract.build_request({"x": "SECRET"}, "global_legacy", {})
    with pytest.raises(contract.DesktopFirewallContractError):
        contract.build_request(
            "inspect", "global_legacy", {"api_key": "SECRET"})
    with pytest.raises(contract.DesktopFirewallContractError):
        contract.build_request(
            "inspect", {"api_key": "SECRET"}, {})
    req = contract.build_request(
        "inspect", "global_legacy", {"is_nt": True})
    assert req["params"] == {"is_nt": True}
    for resp in ("garbage", None, {"ok": "false", "result": {}},
                 {"ok": False, "error": {
                     "name": {"api_key": "SECRET"},
                     "message": "SECRET msg", "reason": "bad",
                     "params": {"api_key": "SECRET"}}}):
        with pytest.raises(contract.DesktopFirewallContractError) as ei:
            contract.unwrap_response(resp)
        assert "SECRET" not in str(ei.value)
    client = contract.DesktopFirewallClient(lambda req: "garbage")
    with pytest.raises(contract.DesktopFirewallContractError):
        client.call("inspect", "global_legacy", {})
    def boom(req):
        raise RuntimeError("SECRET transport")
    client = contract.DesktopFirewallClient(boom)
    with pytest.raises(Exception) as ei:
        client.call("inspect", "global_legacy", {})
    assert "SECRET" not in str(ei.value)
    # sidecar garbage outcome / exception never echo
    class Sidecar:
        def call(self, *a, **k):
            return "garbage"
    transport = contract.sidecar_transport(Sidecar())
    with pytest.raises(Exception) as ei:
        transport({"space_id": "global_legacy",
                   "method": "inspect", "params": {}})
    assert "SECRET" not in str(ei.value)
