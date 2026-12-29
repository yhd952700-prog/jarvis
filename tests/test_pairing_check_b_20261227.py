"""pairing-check 续批 b 2026-12-27 守卫：配对残留面。

首批已覆盖配对码过期/注册表存量/损坏隔离/登记形状/relay
存量/sync 对端登记；本批查 attempts 上限、claim/verify
模型形状、sync 旧明文令牌与状态保存形状、工具 device_sync
容器形状、网关 sync 握手篡改/无界、sync_status 存量行。
登记 docs/PAIRING-CHECK-20261226.md 续批 b 节。
"""
from __future__ import annotations

import json
import os
import time
import types
from contextlib import contextmanager

import pytest

from src.common import pairing_value as pv
from src.sync import state as ss


@contextmanager
def data_dir(path):
    old = os.environ.get("JARVIS_DATA_DIR")
    os.environ["JARVIS_DATA_DIR"] = str(path)
    try:
        yield
    finally:
        if old is None:
            os.environ.pop("JARVIS_DATA_DIR", None)
        else:
            os.environ["JARVIS_DATA_DIR"] = old


def test_attempts_exhausted_code_is_dead():
    now = time.time()
    base = {"expires_at": now + 100, "attempts": 0}
    assert pv.code_alive(base, now=now)
    for bad in (5, 6, 99, "5", ["x"], True, float("nan"), -1):
        assert not pv.code_alive({**base, "attempts": bad}, now=now), bad
    assert pv.code_alive({**base, "attempts": 4}, now=now)


def test_claim_and_verify_model_shapes():
    from src.gateway.cross_device import DeviceVerify, PairClaim

    assert PairClaim(code=" 12345678 ").code == "12345678"
    # Shadow digits fold to the issued code (code-check /
    # code-check-b supersede the pairing-check-b reject).
    assert PairClaim(code="١٢٣٤٥٦٧٨").code == "12345678"
    assert PairClaim(code="１２３４５６７８").code == "12345678"
    for bad in ("1234abcd",):
        with pytest.raises(Exception):
            PairClaim(code=bad)
    ok = DeviceVerify(device_id="dev-1", device_secret="example-abcDEF123_-xyz")
    assert ok.device_secret == "example-abcDEF123_-xyz"
    for bad in ("  abc def\n", "abc\tdef123", "x" * 300):
        with pytest.raises(Exception):
            DeviceVerify(device_id="dev-1", device_secret=bad)


def test_peer_token_plain_garbage_fail_closed():
    assert ss.peer_token({"token": "kX9$mQ2!vR7#zL4&wP8"}) == "kX9$mQ2!vR7#zL4&wP8"
    for bad in ("  tok en  ", "x" * 5000, ["tok"], 123, ""):
        assert ss.peer_token({"token": bad}) == "", bad
    with pytest.raises(ValueError):
        ss.peer_token(["not-a-dict"])


def test_save_and_load_state_shapes(tmp_path):
    with data_dir(tmp_path):
        for bad in ("x", [], None, {"x": {1, 2}}):
            with pytest.raises(ValueError):
                ss.save_state(bad)
        state = ss._default_state()
        state["owner"] = "  alice‮  "
        state["peers"] = [{"name": ["evil"], "token": "tok"}]
        ss.save_state(state)
        loaded = ss.load_state()
        assert loaded["owner"] == ""
        raw = json.loads((tmp_path / "sync" / "state.json").read_text())
        assert "token" not in raw["peers"][0]


def test_device_sync_tool_container_shapes(tmp_path):
    with data_dir(tmp_path):
        from src.ai.tools.kernel_tools import make_tools

        tools = {t.name: t for t in make_tools("owner-1",
                                               include_disabled=True)}
        fn = tools["device_sync"].fn
        out = json.loads(fn(action=["pair"]))
        assert out["status"] == "failed"
        out = json.loads(fn(action="add_peer", name=["evil"],
                            base_url="http://127.0.0.1:9", token=["tok"]))
        assert out["status"] == "failed"
        assert ss.load_state()["peers"] == []
        out = json.loads(fn(action="bogus‮action"))
        assert out["status"] == "failed" and "‮" not in out["error"]


def test_handshake_prune_tamper_and_cap(monkeypatch):
    from src.gateway import sync as gs

    monkeypatch.setattr(gs, "_require_peer_proof", lambda *a: "pub")
    gs._HANDSHAKES.clear()
    gs._HANDSHAKES["bad"] = types.SimpleNamespace(created_at="soon")
    gs._HANDSHAKES["bad2"] = object()
    out = gs.peer_handshake()
    assert out["handshake_id"] and "bad" not in gs._HANDSHAKES
    for i in range(200):
        gs._HANDSHAKES[f"h{i}"] = types.SimpleNamespace(
            created_at=time.time(), pub_b64="p")
    gs.peer_handshake()
    assert len(gs._HANDSHAKES) <= 65
    gs._HANDSHAKES.clear()


def test_sync_status_stock_rows_cleaned(tmp_path):
    with data_dir(tmp_path):
        state = ss._default_state()
        state["peers"] = [
            {"name": ["evil"], "base_url": {"x": 1},
             "last_sync_at": ["t"], "token": "tok"},
            {"name": "peer-1", "base_url": "http://127.0.0.1:9",
             "token_wrapped": "wrapped"},
        ]
        ss.save_state(state)
        from src.sync import service as sync_service

        status = sync_service.sync_status(["owner"])
        assert status["owner"] == ""
        assert status["peers"][0]["name"] == ""
        assert status["peers"][0]["base_url"] == ""
        assert status["peers"][1]["name"] == "peer-1"
        assert "evil" not in json.dumps(status)
