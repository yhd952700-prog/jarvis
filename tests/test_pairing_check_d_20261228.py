"""pairing-check 续批 d 2026-12-28 守卫：配对残留面。

首批/b 已判定不重做（码过期/attempts/注册表损坏/sync
登记形状等）；本批查填充身份绕 tombstone、远未来码永久、
evil 容器崩 claim、peer 地址/名字/令牌垃圾、公开行第二
判定与影子重复绑定、sync 对端影子名双份。登记
docs/PAIRING-CHECK-20261226.md 续批 d 节。
"""
from __future__ import annotations

import pytest

from src.common import pairing_value as pv
from src.gateway import device_registry as dr

NOW = 1_800_000_000.0
STRONG = "kX9$mQ2!vR7#zL4&wP8"


def test_padded_stored_identity_matches_judged_tombstone():
    data = {"devices": [{
        "device_id": " dev-aaaa1111 ", "relay_device_id": " relay-1111 ",
        "principal": "alice", "revoked_at": NOW - 10,
        "secret_hash": "a" * 64, "token_jtis": []}]}
    assert dr.find_device(data, "dev-aaaa1111") is not None
    assert dr.find_by_relay_id(data, "relay-1111") is not None
    assert dr.revoked_relay_ids(data) == ["relay-1111"]
    made = dr.register_relay_device(
        data, relay_device_id="relay-1111", name="x",
        principal="alice", now=NOW)
    assert len(data["devices"]) == 1 and made.get("revoked_at")
    device, error = dr.bind_pairing_claim(
        data, relay_device_id="relay-1111", principal="alice",
        name="x", secret_hash="b" * 64, now=NOW)
    assert device is None and error == "device_revoked"
    assert len(data["devices"]) == 1
    # Fullwidth stored principal is the same person, not a mismatch.
    data2 = {"devices": [{
        "device_id": "dev-bbbb2222", "relay_device_id": "relay-2222",
        "principal": "ａｌｉｃｅ", "revoked_at": None}]}
    device, error = dr.bind_pairing_claim(
        data2, relay_device_id="relay-2222", principal="alice",
        name="x", secret_hash="c" * 64, now=NOW)
    assert error is None and device["device_id"] == "dev-bbbb2222"


def test_code_alive_far_future_and_evil_shapes_dead():
    assert pv.code_alive({"expires_at": NOW + 300, "attempts": 0}, now=NOW)
    for bad in (1e308, NOW + 366 * 86400, NOW + 8 * 86400):
        assert not pv.code_alive({"expires_at": bad, "attempts": 0}, now=NOW)
    assert not pv.code_alive(
        {"expires_at": NOW + 300, "attempts": 4.9}, now=NOW)
    assert not pv.code_alive(
        {"expires_at": NOW + 300, "attempts": True}, now=NOW)

    class EvilDict(dict):
        def get(self, key, default=None):
            raise RuntimeError("boom")

    class EvilTruthy:
        def __bool__(self):
            raise RuntimeError("boom")

    assert not pv.code_alive(EvilDict(expires_at=NOW + 60), now=NOW)
    assert not pv.code_alive(
        {"expires_at": NOW + 60, "used_at": EvilTruthy()}, now=NOW)


def test_peer_url_name_token_garbage_refused():
    assert pv.peer_url_or_raise("http://127.0.0.1:9/") == "http://127.0.0.1:9"
    assert pv.peer_url_or_raise("https://peer.example/x") \
        == "https://peer.example/x"
    for bad in ("javascript:alert(1)", "file:///etc/passwd",
                "data:text/html,x", "//evil.example/x",
                "https://host/\ue000", "s.k-" + "A" * 40,
                "https://host/#frag", "https://user:pass@host/"):
        with pytest.raises(ValueError):
            pv.peer_url_or_raise(bad)
    assert pv.peer_name_or_raise("café peer") == "café peer"
    for bad in ("\ue000peer", "s.k-" + "A" * 40, "́peer"):
        with pytest.raises(ValueError):
            pv.peer_name_or_raise(bad)
    assert pv.peer_token_or_raise("  " + STRONG + "  ") == STRONG
    for bad in ("a", "aaaaaaaa", "password123456", "A" * 64,
                "\ue000" + "A" * 40, "tok-1"):
        with pytest.raises(ValueError):
            pv.peer_token_or_raise(bad)


def test_public_row_state_bindings_display_judged():
    row = {
        "device_id": "dev-dddd4444", "name": "́phone",
        "principal": "alice", "connection_state": "connected",
        "employee_bindings": [
            {"agent_id": "alice", "space_id": "s1"},
            {"agent_id": "ALICE", "space_id": "s1"},
            {"agent_id": "ａｌｉｃｅ", "space_id": "ｓ1"},
            {"agent_id": "bob", "space_id": "s1"},
        ]}
    pub = pv.clean_public_device(row)
    assert pub["connection_state"] == "unknown"
    assert [b["agent_id"] for b in pub["employee_bindings"]] \
        == ["alice", "bob"]
    assert pub["name"] == ""
    assert pv.device_name_or_default("́phone") == "手机"
    assert pv.device_name_or_default("café 手机") == "café 手机"
    ok = pv.clean_public_device(
        {"device_id": "dev-dddd4444", "connection_state": "connected"})
    assert ok["connection_state"] == "connected"


def test_sync_peer_shadow_name_one_identity(monkeypatch):
    from src.sync import state as ss

    mem = {"s": ss._default_state()}
    mem["s"]["peers"] = [{
        "name": "ｐｅｅｒ-1", "base_url": "http://old",
        "token_wrapped": "old"}]
    monkeypatch.setattr(ss, "load_state", lambda: mem["s"])
    monkeypatch.setattr(ss, "save_state", lambda s: mem.__setitem__("s", s))
    assert ss.get_peer("peer-1")["base_url"] == "http://old"
    ss.add_peer("peer-1", "http://127.0.0.1:9", STRONG)
    assert len(mem["s"]["peers"]) == 1
    assert mem["s"]["peers"][0]["base_url"] == "http://127.0.0.1:9"
    ss.update_peer("ｐｅｅｒ-1", watermark="w1")
    assert mem["s"]["peers"][0]["watermark"] == "w1"
