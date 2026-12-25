"""Dual-engine 287th batch A: desktop firewall
read-only inspection judgement sole authority is
the TS core (desktop.firewall)."""
import json

import pytest

import src.desktop.firewall as firewall
from src.desktop.firewall import inspect_firewall


def _fake_powershell(monkeypatch, replies):
    """replies: script-substring -> (stdout, error)."""
    calls = []

    def fake(script, timeout=20.0):
        calls.append(script)
        for needle, reply in replies.items():
            if needle in script:
                return reply
        return None, "unexpected script"

    monkeypatch.setattr(firewall, "_run_powershell", fake)
    monkeypatch.setattr(firewall.os, "name", "nt")
    return calls


def test_loopback_only_listener_is_high_risk(monkeypatch):
    _fake_powershell(monkeypatch, {
        "Get-NetFirewallProfile": (
            json.dumps([{"Name": "Private", "Enabled": True}]),
            None),
        "Get-NetConnectionProfile": (
            json.dumps([{"Name": "Home", "NetworkCategory": 1,
                         "InterfaceAlias": "Wi-Fi"}]), None),
        "Get-NetTCPConnection": (
            json.dumps([{"LocalAddress": "127.0.0.1",
                         "LocalPort": 8080,
                         "OwningProcess": 42}]), None),
        "Get-NetFirewallRule": ("false", None),
    })
    info = inspect_firewall(8080)
    assert info["supported"] is True
    assert info["risk"] == "high"
    assert info["enabled_profiles"] == ["Private"]
    assert info["public_networks"] == []
    assert info["allow_rule_found"] is False
    assert info["auto_modify"] is False
    assert any("回环" in reason for reason in info["reasons"])
    assert any("8080" in step for step in info["guidance"])
    assert info["errors"] == []


def test_public_network_and_missing_allow_rule(monkeypatch):
    _fake_powershell(monkeypatch, {
        "Get-NetFirewallProfile": (
            json.dumps({"Name": "Public", "Enabled": 1}), None),
        "Get-NetConnectionProfile": (
            json.dumps([{"Name": None, "NetworkCategory": 0,
                         "InterfaceAlias": "Ethernet"}]), None),
        "Get-NetTCPConnection": (
            json.dumps([{"LocalAddress": "0.0.0.0",
                         "LocalPort": 9000,
                         "OwningProcess": 7}]), None),
        "Get-NetFirewallRule": ("true", None),
    })
    info = inspect_firewall(9000)
    assert info["risk"] == "high"  # public network wins
    assert info["public_networks"] == ["Ethernet"]
    assert info["allow_rule_found"] is True
    assert any("放行规则" in reason for reason in info["reasons"])


def test_medium_when_firewall_on_without_allow_rule(monkeypatch):
    _fake_powershell(monkeypatch, {
        "Get-NetFirewallProfile": (
            json.dumps([{"Name": "Private", "Enabled": "true"}]),
            None),
        "Get-NetConnectionProfile": (
            json.dumps([{"Name": "Home",
                         "NetworkCategory": "Private",
                         "InterfaceAlias": "Wi-Fi"}]), None),
        "Get-NetTCPConnection": (
            json.dumps([{"LocalAddress": "192.168.1.5",
                         "LocalPort": 8080,
                         "OwningProcess": 42}]), None),
        "Get-NetFirewallRule": ("FALSE", None),
    })
    info = inspect_firewall(8080)
    assert info["risk"] == "medium"
    assert info["allow_rule_found"] is False


def test_no_port_skips_listener_queries(monkeypatch):
    calls = _fake_powershell(monkeypatch, {
        "Get-NetFirewallProfile": ("[]", None),
        "Get-NetConnectionProfile": ("not json", None),
    })
    info = inspect_firewall()
    assert info["port"] is None
    assert info["listeners"] == []
    assert info["allow_rule_found"] is None
    assert info["risk"] == "low"
    assert info["network_profiles"] == []
    assert len(calls) == 2
    assert any("服务实际端口" in step for step in info["guidance"])


def test_query_errors_collected_in_order(monkeypatch):
    _fake_powershell(monkeypatch, {
        "Get-NetFirewallProfile": (None, "boom-profiles"),
        "Get-NetConnectionProfile": (None, "boom-networks"),
        "Get-NetTCPConnection": (None, "boom-listeners"),
        "Get-NetFirewallRule": (None, "boom-rule"),
    })
    info = inspect_firewall(8080)
    assert info["errors"] == [
        "防火墙配置查询失败：boom-profiles",
        "网络配置查询失败：boom-networks",
        "端口监听查询失败：boom-listeners",
        "入站规则查询失败：boom-rule",
    ]
    assert info["risk"] == "high"  # port set, no listeners
    assert info["allow_rule_found"] is None


def test_core_outage_fails_closed(monkeypatch):
    import src.dual_engine.desktop_firewall_judgement as contract

    def down():
        raise contract.DesktopFirewallContractError("core down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(contract.DesktopFirewallContractError):
        inspect_firewall(8080)
