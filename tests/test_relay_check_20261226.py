"""relay-check 2026-12-26 守卫（探针先实证）。

此前 lan_relay 本体：非 ASCII 配对码/设备 secret 使
compare_digest 崩面且失败不计数（可无限猜码）；手机大小写
变体身份/鉴权头与中继写入头双发、转发身份头透传、健康面
透传手机鉴权头；百分号编码/双斜杠/点段路径绕过局域网封锁；
请求体无上限、早退不消费 body 致 keep-alive 脱节；缓存会话
过期不换、is_root="false" 读真；设备表垃圾行崩面、损坏表被
覆盖。登记 docs/RELAY-CHECK-20261226.md。
"""
from __future__ import annotations

import importlib.util
import io
import json
import os
from email.message import Message
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _relay(tmp):
    os.environ["JARVIS_DATA_DIR"] = str(tmp)
    spec = importlib.util.spec_from_file_location(
        "lan_relay_check", ROOT / "scripts" / "ops" / "lan_relay.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _state(module, tmp):
    return module.RelayState(
        backend_host="127.0.0.1", backend_port=9, lan_host="127.0.0.1",
        lan_port=0, admin_port=0,
        devices=module.DeviceStore(Path(tmp) / "devices.json"),
        admin_token="admin-token")


def _handler(module, state, pairs):
    handler = object.__new__(module.RelayHandler)
    msg = Message()
    for name, value in pairs:
        msg[name] = value
    handler.headers = msg
    handler.client_address = ("192.168.1.50", 1234)
    handler.server = type("S", (), {"relay": state})()
    handler.command = "GET"
    handler.path = "/v1/health"
    handler.close_connection = False
    handler._body_consumed = False
    return handler


def test_secret_compare_never_crashes_and_failures_count(tmp_path):
    from src.common.relay_value import secret_equal

    assert secret_equal("abc", "abc") is True
    for supplied, expected in [("é", "123456"), (None, "x"), (123, "x"),
                               ("x", None), ("", ""), (["x"], "x")]:
        assert secret_equal(supplied, expected) is False
    module = _relay(tmp_path)
    state = _state(module, tmp_path)
    assert state.consume_code("é23456") is False
    assert state.consume_code(None) is False
    record = state.devices.add(name="手机", ip="192.168.1.50")
    assert state.devices.identify(record["id"], "é") is None
    assert state.devices.identify(record["id"], None) is None
    assert state.devices.identify(record["id"], record["secret"])["id"] == record["id"]


def test_upstream_headers_strip_phone_identity_and_case_dupes(tmp_path):
    module = _relay(tmp_path)
    state = _state(module, tmp_path)
    pairs = [
        ("x-jarvis-relay", "evil"), ("X-JARVIS-CHANNEL", "evil"),
        ("authorization", "Bearer evil"), ("x-jarvis-token", "Bearer evil"),
        ("X-Forwarded-For", "127.0.0.1"), ("Forwarded", "for=127.0.0.1"),
        ("X-Real-IP", "127.0.0.1"), ("X-Forwarded-Host", "127.0.0.1"),
        ("X-Jarvis-View-As", "root"), ("X-Jarvis-Local-Proof", "evil"),
        ("Connection", "X-Secret-Hop"), ("X-Secret-Hop", "hop"),
        ("Content-Type", "application/json"), ("content-type", "text/plain"),
        ("X-Jarvis-Space-Id", "space-1"),
    ]
    handler = _handler(module, state, pairs)
    out = handler._upstream_headers({"access_token": "real"}, {"id": "dev1"})
    lowered = [name.lower() for name in out]
    assert len(lowered) == len(set(lowered)), out
    assert out["Authorization"] == "Bearer real"
    assert out["X-Jarvis-Channel"] == "lan"
    assert out["X-Jarvis-Device"] == "dev1"
    assert out["X-Jarvis-Client-IP"] == "192.168.1.50"
    assert out["Content-Type"] == "application/json"
    assert out["X-Jarvis-Space-Id"] == "space-1"
    for banned in ("x-forwarded-for", "forwarded", "x-real-ip",
                   "x-forwarded-host", "x-jarvis-view-as",
                   "x-jarvis-local-proof", "x-secret-hop", "connection"):
        assert banned not in lowered, out
    # 健康面（无 session/device 形）同样不透传手机鉴权/身份头，
    # 空令牌会话也不放行手机自带令牌。
    for args in [(), ({"access_token": ""}, {"id": "dev1"})]:
        out = handler._upstream_headers(*args)
        values = " ".join(out.values())
        assert "evil" not in values, out
        assert "127.0.0.1" not in [
            v for k, v in out.items() if k.lower() != "host"]


def test_blocked_paths_normalized(tmp_path):
    module = _relay(tmp_path)
    state = _state(module, tmp_path)
    handler = _handler(module, state, [])
    for path in ("/v1/auth/login", "/v1/%61uth/login", "/v1/auth/%6cogin",
                 "/v1//auth/login", "/v1/./auth/login",
                 "/v1/auth/../auth/login", "/v1/%61ccounts",
                 "/v1/auth%2flogin", "/v1\\auth\\login"):
        assert handler._blocked_for_lan(path) is True, path
    for path in ("/%64ocs", "/docs", "/docs/", "/v1/%72eady",
                 "/%6fpenapi.json", "/redoc"):
        assert module._is_blocked_path(path) is True, path
    assert module._is_blocked_path("/docsXYZ") is False
    assert handler._blocked_for_lan("/v1/accountsXYZ") is False
    assert handler._blocked_for_lan("/v1/chat") is False


def test_body_bounds_and_unconsumed_close(tmp_path):
    module = _relay(tmp_path)
    state = _state(module, tmp_path)
    handler = _handler(module, state, [("Content-Length", "999999999")])
    handler.rfile = io.BytesIO(b"x" * 10)
    try:
        handler._read_body()
        raise AssertionError("oversize body must be rejected")
    except ValueError:
        pass
    handler = _handler(module, state, [("Content-Length", "5_0")])
    handler.rfile = io.BytesIO(b"x" * 50)
    try:
        handler._read_body()
        raise AssertionError("garbage content-length must be rejected")
    except ValueError:
        pass
    handler = _handler(module, state, [("Content-Length", "5000")])
    handler.rfile = io.BytesIO(b"code=123456" + b"x" * 4989)
    assert handler._read_form_code() == ""
    assert handler.close_connection is True
    # 早退响应（body 未消费）必须关连接，防 keep-alive 脱节。
    handler = _handler(module, state, [("Content-Length", "10")])
    handler.rfile = io.BytesIO(b"x" * 10)
    handler.wfile = io.BytesIO()
    handler.request_version = "HTTP/1.1"
    handler.requestline = "POST /v1/x HTTP/1.1"
    handler._json(401, {"detail": "x"})
    assert handler.close_connection is True
    assert b"Connection: close" in handler.wfile.getvalue()


def test_session_clean_expiry_and_payload(tmp_path):
    module = _relay(tmp_path)
    payload = module._session_payload({
        "access_token": "t", "is_root": "false", "permissions": "all"})
    assert payload["isRoot"] is False
    assert payload["permissions"] == []
    state = _state(module, tmp_path)
    record = state.devices.add(name="手机", ip="192.168.1.50")
    state.devices.remember_session(
        record["id"], {"access_token": "old", "expires_at": 1})
    handler = _handler(module, state, [])
    handler._mint_session = lambda device: {"access_token": "new"}
    session = handler._ensure_session(record)
    assert session["access_token"] == "new"


def test_device_store_garbage_and_corrupt_preserved(tmp_path):
    module = _relay(tmp_path)
    path = Path(tmp_path) / "devices.json"
    path.write_text(json.dumps({
        "d1": {"id": "d1", "secret": 123, "name": ["x"], "ip": None,
               "last_seen_at": "soon", "tokens": "abc",
               "session": {"access_token": 123}},
        "d2": {"secret": "s2", "last_seen_at": None},
        "pairing_codes": [{"code_hash": "abc"}],
    }), encoding="utf-8")
    store = module.DeviceStore(path)
    assert store.identify("d1", "123") is None
    assert store.list()  # 不崩
    store.touch("d2", "192.168.1.9")
    store.remember_token("d2", "tok")
    assert store.session("d1") is None
    store.add(name="手机", ip="192.168.1.50")
    raw = json.loads(path.read_text(encoding="utf-8"))
    assert raw["pairing_codes"] == [{"code_hash": "abc"}]

    corrupt = Path(tmp_path) / "corrupt.json"
    corrupt.write_text("{corrupt", encoding="utf-8")
    store = module.DeviceStore(corrupt)
    store.add(name="手机", ip="192.168.1.50")
    quarantined = list(Path(tmp_path).glob("corrupt.json.corrupt*"))
    assert quarantined and quarantined[0].read_text(encoding="utf-8") == "{corrupt"


def test_admin_auth_and_origin_shape(tmp_path):
    module = _relay(tmp_path)
    state = _state(module, tmp_path)
    admin = object.__new__(module.AdminHandler)
    msg = Message()
    msg["Authorization"] = "Bearer é"
    admin.headers = msg
    admin.server = type("S", (), {"relay": state})()
    assert admin._authorized() is False
    msg = Message()
    msg["Authorization"] = "Bearer admin-token"
    msg["Authorization"] = "Bearer evil"
    admin.headers = msg
    assert admin._authorized() is False
    handler = _handler(module, state, [
        ("Origin", "http://127.0.0.1:8090@evil.example"),
        ("Host", "127.0.0.1:8090")])
    assert handler._origin_is_own() is False
    handler = _handler(module, state, [
        ("Origin", "http://127.0.0.1:8090"), ("Host", "127.0.0.1:8090")])
    assert handler._origin_is_own() is True
