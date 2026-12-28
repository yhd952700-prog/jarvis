"""desktop-check-c: firewall/about verdict backfill + input
shapes fail closed (probe-proved 2026-12-27)."""
from __future__ import annotations

import json

import pytest

import src.desktop.about as ab
import src.desktop.firewall as fw


def _faithful_fw(method, p):
    if method == "parse_list":
        if not p["text_truthy"]:
            return {"pick": "empty", "keep_indices": []}
        if p["parse_outcome"] == "decode_error":
            return {"pick": "decode_error", "keep_indices": []}
        if not p["value_is_dict"] and not p["value_is_list"]:
            return {"pick": "not_list", "keep_indices": []}
        return {"pick": "items", "keep_indices": [
            i for i, v in enumerate(p["item_is_dict"]) if v]}
    if method == "allow_rule":
        return {"found": None if p["out_is_none"]
                else p["normalized_eq_true"]}
    if method == "truthy":
        if p["is_true"]:
            return {"truthy": True, "pick": "is_true"}
        if p["eq_one_truthy"]:
            return {"truthy": True, "pick": "eq_one"}
        return {"truthy": p["str_in_set"], "pick": "str_set"}
    if method == "network_category":
        if p["value_is_str"] and p["str_truthy"]:
            return {"pick": "value"}
        for name, key in (("public", "eq_0"), ("private", "eq_1"),
                          ("domain", "eq_2")):
            if p[key]:
                return {"pick": name}
        return {"pick": "str_value"}
    if method == "inspect":
        reasons, risk = [], "low"
        if p["port_truthy"] and not p["listeners_any"]:
            risk, reasons = "high", ["no_listener"]
        elif p["port_truthy"]:
            if p["addresses_subset_loopback"]:
                risk, reasons = "high", ["loopback_only"]
            else:
                reasons = ["listening"]
        if p["public_any"]:
            risk = "high"
            reasons.append("public_network")
        if p["enabled_any"] and p["port_truthy"] and \
                p["allow_state"] == "false" and risk != "high":
            risk = "medium"
            reasons.append("no_allow_rule")
        if p["enabled_any"] and p["port_truthy"] and \
                p["allow_state"] == "true":
            reasons.append("allow_rule_found")
        errors = [name for name, key in (
            ("profiles", "profiles_error"),
            ("networks", "networks_error"),
            ("listeners", "listeners_error"),
            ("allow_rule", "allow_error")) if p.get(key)]
        return {"supported": p["is_nt"], "risk": risk,
                "reason_codes": reasons, "error_codes": errors,
                "guidance_pick": "port" if p["port_truthy"]
                else "fallback", "auto_modify": False}
    return {"pick": "stdout"}


def _stub_ps(monkeypatch, replies):
    import src.dual_engine.desktop_firewall_judgement as contract
    monkeypatch.setattr(contract, "judge",
                        lambda m, s, p: _faithful_fw(m, p))
    monkeypatch.setattr(
        fw, "_run_powershell",
        lambda s, timeout=20.0: next(
            v for k, v in replies.items() if k in s))


def test_firewall_verdict_tamper_rejected(monkeypatch):
    _stub_ps(monkeypatch, {
        "Get-NetFirewallProfile": ("[]", None),
        "Get-NetConnectionProfile": ("[]", None),
        "Get-NetTCPConnection": ("[]", None),
        "Get-NetFirewallRule": ("false", None)})
    for verdict in (
            {"supported": True, "risk": "low", "reason_codes": [],
             "error_codes": [], "guidance_pick": "fallback",
             "auto_modify": True},
            {"supported": True, "risk": "high",
             "reason_codes": ["no_listener"], "error_codes": [],
             "guidance_pick": "port", "auto_modify": False,
             "api_key": "SECRET"},
            "garbage", None):
        import src.dual_engine.desktop_firewall_judgement as contract
        monkeypatch.setattr(contract, "judge", lambda m, s, p, v=verdict:
                            v if m == "inspect" else _faithful_fw(m, p))
        with pytest.raises(RuntimeError):
            fw.inspect_firewall(8080)
    import src.dual_engine.desktop_firewall_judgement as contract
    monkeypatch.setattr(contract, "judge", lambda m, s, p:
                        {"pick": "items", "keep_indices": [-1]}
                        if m == "parse_list" else _faithful_fw(m, p))
    with pytest.raises(RuntimeError):
        fw._parse_list('[{"Name":"A"},{"Name":"B"}]')
    monkeypatch.setattr(contract, "judge", lambda m, s, p:
                        {"found": "false"} if m == "allow_rule"
                        else _faithful_fw(m, p))
    monkeypatch.setattr(fw, "_run_powershell",
                        lambda s, timeout=20.0: ("false", None))
    with pytest.raises(RuntimeError):
        fw._query_allow_rule(8080)


def test_firewall_input_shapes_judged(monkeypatch):
    _stub_ps(monkeypatch, {
        "Get-NetFirewallProfile": (json.dumps(
            [{"Name": {"api_key": "SECRET"}, "Enabled": True},
             {"Name": "Private", "Enabled": "false"}]), None),
        "Get-NetConnectionProfile": (json.dumps(
            [{"Name": "x" * 100000, "NetworkCategory": 0}]), None),
        "Get-NetTCPConnection": ("[]", None),
        "Get-NetFirewallRule": ("false", None)})
    info = fw.inspect_firewall(8080)
    assert "SECRET" not in json.dumps(info)
    assert info["enabled_profiles"] == ["?"]
    assert len(info["public_networks"][0]) <= 256
    for port in (True, 0, -1, 65536, 99999, "8080", {"a": 1},
                 float("nan")):
        with pytest.raises(RuntimeError):
            fw.inspect_firewall(port)
    # strict JSON: duplicate keys / NaN never flip Enabled
    rows, err = fw._parse_list(
        '[{"Name":"A","Enabled":false,"Enabled":true}]')
    assert rows == [] and err
    rows, err = fw._parse_list('[{"Name":"A","Enabled":NaN}]')
    assert rows == [] and err
    rows, _ = fw._parse_list(json.dumps([{"Name": "A"}] * 5000))
    assert len(rows) <= 1000
    assert fw._parse_list({"api_key": "SECRET"})[0] == []
    # exact shapes only: float/bool/container never read true/private
    assert fw._truthy(1.0) is False
    assert fw._truthy({"api_key": "SECRET"}) is False
    assert fw._truthy(1) is True and fw._truthy("true") is True
    assert fw._network_category(True) == "Unknown"
    assert fw._network_category(1.0) == "Unknown"
    assert fw._network_category({"api_key": "SECRET"}) == "Unknown"
    assert fw._network_category(0) == "Public"
    assert len(fw._network_category("x" * 100000)) <= 256


def _no_package(monkeypatch):
    def missing(_name):
        raise ab.metadata.PackageNotFoundError("jarvis-ai-os")
    monkeypatch.setattr(ab.metadata, "version", missing)
    ab._GIT_CACHE.clear()


def test_about_stamped_shapes_judged(tmp_path, monkeypatch):
    _no_package(monkeypatch)
    (tmp_path / "build-info.json").write_text(json.dumps({
        "commit": {"api_key": "SECRET"}, "build_time": "t",
        "dirty": "false", "branch": "x" * 100000,
        "backend_version": {"k": "SECRET"},
        "frontend": ["SECRET"]}), encoding="utf-8")
    info = ab.collect_about(tmp_path)
    assert "SECRET" not in json.dumps(info)
    assert info["commit"] is None and info["dirty"] is None
    assert info["backend_version"] is None
    assert info["frontend"] is None
    # duplicate keys never flip commit
    (tmp_path / "build-info.json").write_text(
        '{"commit":"good","commit":"evil","build_time":"t"}',
        encoding="utf-8")
    assert ab.collect_about(tmp_path)["commit"] is None
    # unbounded / non-text build time never rides out
    (tmp_path / "build-info.json").write_text(json.dumps(
        {"build_time_utc": "x" * 100000}), encoding="utf-8")
    assert ab.collect_about(tmp_path)["build_time"] is None
    (tmp_path / "build-info.json").write_text(json.dumps(
        {"commit": "abc", "build_time": 12345}), encoding="utf-8")
    info = ab.collect_about(tmp_path)
    assert info["build_time"] is None and info["commit"] == "abc"
    with pytest.raises(RuntimeError):
        ab.collect_about({"api_key": "SECRET"})
    monkeypatch.setattr(ab.metadata, "version",
                        lambda _n: {"api_key": "SECRET"})
    (tmp_path / "build-info.json").write_text("{}", encoding="utf-8")
    assert ab.collect_about(tmp_path)["version"] is None


def test_about_verdict_tamper_rejected(tmp_path, monkeypatch):
    _no_package(monkeypatch)
    (tmp_path / "build-info.json").write_text(json.dumps(
        {"commit": "abc", "build_time": "t"}), encoding="utf-8")
    import src.dual_engine.desktop_about_judgement as contract
    orig = contract.judge
    for method, verdict in (
            ("build_time", {"source": "bogus"}),
            ("collect_final", {"build_time_pick": "chain",
                               "build_source_pick": "chain",
                               "commit_pick": "git",
                               "backend_pick": "version",
                               "dirs_pick": "global"}),
            ("collect_identity", {"identity": "false"}),
            ("package_version", {"source": "metadata"})):
        monkeypatch.setattr(
            contract, "judge",
            lambda m, s, p, mm=method, v=verdict:
            v if m == mm else orig(m, s, p))
        with pytest.raises(RuntimeError):
            if method == "build_time":
                ab._build_time(tmp_path)
            elif method == "package_version":
                ab._package_version(tmp_path)
            else:
                ab.collect_about(tmp_path)
    monkeypatch.setattr(contract, "judge", orig)
