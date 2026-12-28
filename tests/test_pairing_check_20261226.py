"""pairing-check 2026-12-26 守卫：配对残留面。

relay-check 已覆盖 lan_relay 配对本体、token-check-b 已覆盖
配对码 attempts/主体/同步令牌哈希；本批查网关设备注册表
存量行、claim/verify/登记形状、注册表损坏文件、sync 对端
登记形状。登记 docs/PAIRING-CHECK-20261226.md。
"""
from __future__ import annotations

import json

import pytest

from src.common import pairing_value as pv
from src.gateway import device_registry as dr


def test_stock_garbage_device_rows_never_crash_or_ride():
    data = {"pairing_codes": "garbage", "devices": [
        "x", 42, {"name": "no-id"}, {"device_id": ["a"]},
        {"device_id": "dev-1", "name": ["evil"], "principal": {"x": 1},
         "employee_bindings": "abc", "revoked_at": "false",
         "created_at": "soon", "relay_device_id": ["r"]},
    ]}
    assert dr.find_device(data, "dev-1")["device_id"] == "dev-1"
    assert dr.find_device(data, ["dev-1"]) is None
    assert dr.find_by_relay_id(data, "r1") is None
    assert dr.revoked_relay_ids(data) == []
    pub = dr.public_device(data["devices"][4])
    assert pub["name"] == "" and pub["principal"] == ""
    assert pub["created_at"] is None and pub["relay_device_id"] is None
    assert pub["revoked"] is True  # garbage revoked_at fail-closed
    assert dr.public_device({"name": "x"})["device_id"] == ""


def test_registry_corrupt_file_isolated_and_shapes_kept(tmp_path, monkeypatch):
    monkeypatch.setattr(dr, "store_path", lambda: tmp_path / "gateway_devices.json")
    monkeypatch.setattr(dr, "_legacy_path", lambda: tmp_path / "devices.json")
    (tmp_path / "gateway_devices.json").write_text("{corrupt!!")
    assert dr.load() == {"pairing_codes": [], "devices": []}
    isolated = list(tmp_path.glob("gateway_devices.json.corrupt-*"))
    assert len(isolated) == 1
    assert isolated[0].read_text() == "{corrupt!!"
    # devices shape garbage must not drop valid pairing codes
    (tmp_path / "gateway_devices.json").write_text(json.dumps(
        {"devices": "garbage", "pairing_codes": [{"code_hash": "h"}]}))
    loaded = dr.load()
    assert loaded["devices"] == []
    assert loaded["pairing_codes"] == [{"code_hash": "h"}]
    (tmp_path / "gateway_devices.json").write_text(json.dumps(
        {"devices": [], "pairing_codes": "garbage"}))
    assert dr.load()["pairing_codes"] == []


def test_bind_register_and_hash_shapes():
    data = {"devices": [
        {"device_id": "dev-1", "relay_device_id": "relay-1",
         "principal": "alice", "created_at": "soon", "token_jtis": "abc"},
        {"device_id": "dev-2", "relay_device_id": "relay-1",
         "principal": "alice", "created_at": 5},
    ]}
    device, error = dr.bind_pairing_claim(
        data, relay_device_id="relay-1", principal="alice",
        name="n\nx\u202e", secret_hash="a"*64)
    assert error is None and device["device_id"] == "dev-2"
    fresh = {"devices": []}
    made = dr.register_relay_device(
        fresh, relay_device_id="relay-9", name=["x"], principal="alice")
    assert made["name"] == "手机"
    with pytest.raises(ValueError):
        dr.register_relay_device(
            {"devices": []}, relay_device_id="relay-9",
            name="n", principal=["alice"])
    with pytest.raises(ValueError):
        dr.hash_value(["x"])


def test_relay_store_garbage_rows_cleaned(tmp_path, monkeypatch):
    monkeypatch.setattr(dr, "_legacy_path", lambda: tmp_path / "devices.json")
    (tmp_path / "devices.json").write_text(json.dumps({
        "pairing_codes": [], "devices": [],
        "relay-1": {"id": ["relay-1"], "secret": "s", "name": ["evil"],
               "tokens": "abc", "paired_at": "soon"},
        "relay-2": {"id": "relay-2", "secret": "s", "name": "手机\nx",
               "tokens": ["tok-1", 42, ""], "paired_at": 5},
    }))
    rows = dr.relay_store_devices()
    assert [r["relay_device_id"] for r in rows] == ["relay-1", "relay-2"]
    assert rows[0]["name"] == "手机" and rows[0]["tokens"] == []
    assert rows[0]["paired_at"] is None
    assert rows[1]["tokens"] == ["tok-1"]


def test_pairing_code_expiry_and_claim_models():
    now = 1000.0
    assert pv.code_alive({"expires_at": now + 10}, now=now)
    for bad in (None, "soon", float("nan"), float("inf"), True, now - 1):
        assert not pv.code_alive({"expires_at": bad}, now=now)
    assert not pv.code_alive({"expires_at": now + 10, "used_at": "false"},
                             now=now)
    from src.gateway.cross_device import (
        DeviceVerify, PairClaim, RelayDeviceRegister,
    )
    claim = PairClaim(code=" 12345678 ", device_name="a\nb\u202e")
    assert claim.code == "12345678" and "\n" not in claim.device_name
    with pytest.raises(Exception):
        RelayDeviceRegister(relay_device_id="../../etc")
    with pytest.raises(Exception):
        DeviceVerify(device_id="dev 1", device_secret="x" * 8)


def test_sync_peer_shapes(monkeypatch):
    from src.sync import state as ss

    mem = {"s": ss._default_state()}
    monkeypatch.setattr(ss, "load_state", lambda: mem["s"])
    monkeypatch.setattr(ss, "save_state", lambda s: mem.__setitem__("s", s))
    with pytest.raises(ValueError):
        ss.add_peer(["evil"], "http://x", "tok")
    with pytest.raises(ValueError):
        ss.add_peer("p", ["http://x"], "tok")
    ss.add_peer("p1", "http://x/", "  kX9$mQ2!vR7#zL4&wP8  ")
    assert mem["s"]["peers"][0]["base_url"] == "http://x"
    assert ss.peer_token(mem["s"]["peers"][0]) == "kX9$mQ2!vR7#zL4&wP8"
    mem["s"]["peers"] = ["garbage", {"name": "p1"}]
    assert ss.get_peer("p1") == {"name": "p1"}
    ss.update_peer("p1", token="plain-secret", watermark=["x"],
                   last_sync_at="2026-12-26T00:00:00")
    peer = mem["s"]["peers"][1]
    assert "token" not in peer and "watermark" not in peer
    assert peer["last_sync_at"] == "2026-12-26T00:00:00"
    assert ss.set_enabled("false")["enabled"] is False
    assert ss.set_enabled(True)["enabled"] is True
    mem["s"]["peers"] = [{"name": "p", "token": 12345}, "garbage"]
    ss._migrate_peer_tokens(mem["s"])
    assert "token" not in mem["s"]["peers"][0]


def test_peer_gateway_model_bounds():
    from src.gateway.sync import PeerIn

    with pytest.raises(Exception):
        PeerIn(name="x" * 1000, base_url="http://a", token="t")
    with pytest.raises(Exception):
        PeerIn(name="p", base_url="http://a", token="t" * 10000)
