"""relay-check-c 2026-12-27 守卫（探针先实证，残留面）。

首批+b 已判定面未重做。本批：未知 x-jarvis-* 头透传；
Cookie 空重复/截断后重复放行；会话/设备 secret·bidi·
代理字符骑行崩编码；限流表无界二次方与未来锁定巨 retry；
线程槽类级共享；管理 HEAD 带 body；敏感响应无 no-store；
配对重复 code 先胜；设备表篡改字段回写；弱令牌文件照收。
登记 docs/RELAY-CHECK-C-20261227.md。
"""
from __future__ import annotations

import importlib.util
import io
import json
import os
import time
from email.message import Message
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SECRET = "sk-" + "A" * 40


def _relay(tmp):
    os.environ["JARVIS_DATA_DIR"] = str(tmp)
    spec = importlib.util.spec_from_file_location(
        "lan_relay_check_c", ROOT / "scripts" / "ops" / "lan_relay.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _state(module, tmp):
    return module.RelayState(
        backend_host="127.0.0.1", backend_port=9, lan_host="127.0.0.1",
        lan_port=0, admin_port=0,
        devices=module.DeviceStore(Path(tmp) / "devices.json"),
        admin_token="t" * 40)


def _handler(module, cls, state, pairs, command="GET", path="/"):
    handler = object.__new__(cls)
    msg = Message()
    for name, value in pairs:
        msg[name] = value
    handler.headers = msg
    handler.client_address = ("192.168.1.50", 1234)
    handler.server = type("S", (), {"relay": state})()
    handler.command = command
    handler.path = path
    handler.close_connection = False
    handler._body_consumed = False
    handler.wfile = io.BytesIO()
    handler.rfile = io.BytesIO(b"")
    handler._sent = []
    handler.send_response = lambda s, *a: handler._sent.append(("status", s))
    handler.send_header = lambda k, v: handler._sent.append((k, v))
    handler.end_headers = lambda: None
    return handler


def test_unknown_jarvis_headers_stripped(tmp_path):
    from src.common.relay_value import strip_upstream_header
    for name in ("x-jarvis-role", "X-Jarvis-Principal", "x-jarvis-space",
                 "x-jarvis-owner", "x-jarvis-anything-new"):
        assert strip_upstream_header(name) is True
    assert strip_upstream_header("x-custom") is False


def test_cookie_duplicate_empty_and_truncated_fail_closed():
    from src.common.relay_value import parse_device_cookie
    name = "jarvis_relay_device"
    had, device, secret = parse_device_cookie(
        [f"{name}=; {name}=abc123:secretvalue"], name)
    assert had is True and device is None and secret is None
    long = (f"{name}=abc123:secretvalue; x=" + "a" * 9000
            + f"; {name}=evil999:wrong")
    had, device, secret = parse_device_cookie([long], name)
    assert device is None and secret is None
    had, device, secret = parse_device_cookie(
        [f"{name}=abc123:secretvalue"], name)
    assert (had, device, secret) == (True, "abc123", "secretvalue")


def test_session_device_secret_bidi_surrogate_not_riding():
    from src.common.relay_value import clean_device_record, clean_session
    cleaned = clean_session({
        "access_token": "tok123", "display_name": SECRET,
        "scope": "x\u202ey", "permissions": [SECRET, "ok"],
        "principal": {"api_key": SECRET, "name": "n\u202e",
                      "bad": "\ud800", "label": "手机"}})
    blob = json.dumps(cleaned, ensure_ascii=False)
    assert SECRET not in blob and "\u202e" not in blob
    assert cleaned["permissions"] == ["ok"]
    assert cleaned["principal"] == {"label": "手机"}
    blob.encode("utf-8")  # 代理字符不崩编码
    record = clean_device_record("abc123", {
        "secret": "s3cretvalue", "name": SECRET + "\ud800",
        "ip": "not-an-ip " + SECRET})
    blob = json.dumps(record, ensure_ascii=False)
    assert SECRET not in blob
    blob.encode("utf-8")
    assert record["ip"] == ""


def test_guard_maps_bounded_and_future_lock_capped(tmp_path):
    module = _relay(tmp_path)
    guard = module.PairGuard()
    for i in range(3000):
        guard.register_failure(f"10.0.{i // 256}.{i % 256}")
    assert len(guard._failures) <= 1000
    assert guard.global_exhausted() is True  # 全局计数仍 fail-closed
    login = module.LoginGuard()
    login._blocked_until["dev|1.2.3.4"] = time.time() + 10 ** 9
    assert 0 < login.blocked_for("dev", "1.2.3.4") <= 960


def test_thread_slots_per_server_and_admin_head_no_body(tmp_path):
    module = _relay(tmp_path)
    state = _state(module, tmp_path)
    lan = module.QuietHTTPServer(("127.0.0.1", 0), module.RelayHandler)
    admin = module.QuietHTTPServer(("127.0.0.1", 0), module.AdminHandler)
    try:
        assert lan._thread_slots is not admin._thread_slots
    finally:
        lan.server_close()
        admin.server_close()
    handler = _handler(module, module.AdminHandler, state, [],
                       command="HEAD", path="/status")
    handler._json(200, {"pair_code": "123456"})
    assert handler.wfile.getvalue() == b""
    assert ("Cache-Control", "no-store") in handler._sent


def test_relay_json_no_store_and_session_get_only(tmp_path):
    module = _relay(tmp_path)
    state = _state(module, tmp_path)
    handler = _handler(module, module.RelayHandler, state, [])
    handler._json(200, {"token": "tok"})
    assert ("Cache-Control", "no-store") in handler._sent
    record = state.devices.add(name="phone", ip="192.168.1.50")
    cookie = f"jarvis_relay_device={record['id']}:{record['secret']}"
    handler = _handler(module, module.RelayHandler, state,
                       [("Cookie", cookie)], command="POST",
                       path="/__relay/session")
    handler._relay_route("/__relay/session", "")
    assert ("status", 405) in handler._sent
    assert b"token" not in handler.wfile.getvalue()


def test_pair_duplicate_code_and_cross_site_post_rejected(tmp_path):
    module = _relay(tmp_path)
    state = _state(module, tmp_path)
    code = state.pair_snapshot()["pair_code"]
    body = f"code={code}&code=000000".encode()
    handler = _handler(module, module.RelayHandler, state, [
        ("Content-Length", str(len(body))),
        ("Host", "192.168.1.10:8090"),
        ("Origin", "http://192.168.1.10:8090"),
    ], command="POST", path="/__relay/pair")
    handler.rfile = io.BytesIO(body)
    handler._relay_route("/__relay/pair", "")
    assert state.devices.list() == []  # 重复 code 不先胜配对
    body = f"code={code}".encode()
    handler = _handler(module, module.RelayHandler, state, [
        ("Content-Length", str(len(body))),
        ("Host", "192.168.1.10:8090"),
        ("Origin", "http://evil.example"),
    ], command="POST", path="/__relay/pair")
    handler.rfile = io.BytesIO(body)
    handler._relay_route("/__relay/pair", "")
    assert state.devices.list() == []  # 跨站 POST 不消费配对码
    assert state.consume_code(code) is True


def test_device_save_drops_tampered_extra_and_weak_token_rotated(tmp_path):
    module = _relay(tmp_path)
    store = module.DeviceStore(Path(tmp_path) / "d2.json")
    record = store.add(name="phone", ip="192.168.1.50")
    store._devices[record["id"]]["api_key"] = SECRET
    store._save()
    assert SECRET not in (Path(tmp_path) / "d2.json").read_text()
    relay_dir = Path(tmp_path) / "mobile_access"
    relay_dir.mkdir(parents=True, exist_ok=True)
    (relay_dir / "admin.token").write_text("a")
    assert len(module._admin_token()) >= 32
    (relay_dir / "relay.secret").write_text("b")
    assert len(module._relay_secret()) >= 32
