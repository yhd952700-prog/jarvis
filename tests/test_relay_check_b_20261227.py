"""relay-check-b 2026-12-27 守卫（探针先实证，残留面）。

首批已判定面未重做。本批：健康上游 503 假报 200 且
Infinity 时间戳发非法 JSON；首页双 Cache-Control 且带 body
的 GET 不关连接脱节；设备 Cookie 重复先错后对放行、
had_cookie 子串误计；无 Origin 时 Sec-Fetch-Site/Referer
跨站写放行；管理面 PUT/DELETE 默认 501；连接表垃圾崩
close_all；撤销缓存未来时刻永不失效；status 篡改字段骑行；
101 升级假转发。登记 docs/RELAY-CHECK-B-20261227.md。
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
        "lan_relay_check_b", ROOT / "scripts" / "ops" / "lan_relay.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _state(module, tmp):
    return module.RelayState(
        backend_host="127.0.0.1", backend_port=9, lan_host="127.0.0.1",
        lan_port=0, admin_port=0,
        devices=module.DeviceStore(Path(tmp) / "devices.json"),
        admin_token="adm")


def _handler(module, state, pairs, command="GET", path="/"):
    handler = object.__new__(module.RelayHandler)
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


class _Resp:
    def __init__(self, status, body, headers=()):
        self.status = status
        self._body = body
        self._headers = list(headers)

    def read(self, n=-1):
        return self._body

    def getheaders(self):
        return self._headers

    def getheader(self, name):
        return dict(self._headers).get(name)


class _Conn:
    resp = None

    def request(self, *a, **k):
        pass

    def getresponse(self):
        return _Conn.resp

    def close(self):
        pass


def test_health_upstream_failure_not_fake_200(tmp_path):
    module = _relay(tmp_path)
    state = _state(module, tmp_path)
    record = state.devices.add(name="phone", ip="192.168.1.50")
    _Conn.resp = _Resp(503, json.dumps(
        {"status": "down", "timestamp": float("inf"),
         "version": "secret"}).encode())
    handler = _handler(module, state, [("Content-Length", "5")])
    handler._connect = lambda: _Conn()
    handler._forward_health(record)
    assert ("status", 503) in handler._sent
    body = json.loads(handler.wfile.getvalue())
    assert body == {"status": "down", "timestamp": None}
    # 带 body 未消费：关连接防脱节。
    assert handler.close_connection is True
    assert ("Connection", "close") in handler._sent


def test_index_single_cache_control_and_body_close(tmp_path):
    module = _relay(tmp_path)
    state = _state(module, tmp_path)
    record = state.devices.add(name="phone", ip="192.168.1.50")
    _Conn.resp = _Resp(200, b"<html><body>x</body></html>", [
        ("Content-Type", "text/html"),
        ("Cache-Control", "public, max-age=9999")])
    handler = _handler(module, state, [("Content-Length", "5")])
    handler._connect = lambda: _Conn()
    handler._forward_index(record, {"access_token": "tok"})
    caches = [v for k, v in handler._sent if k == "Cache-Control"]
    assert caches == ["no-store"]
    assert handler.close_connection is True


def test_cookie_duplicate_ambiguous_and_exact_name(tmp_path):
    from src.common.relay_value import parse_device_cookie

    module = _relay(tmp_path)
    state = _state(module, tmp_path)
    record = state.devices.add(name="phone", ip="192.168.1.50")
    dup = (f"jarvis_relay_device={record['id']}:wrong; "
           f"jarvis_relay_device={record['id']}:{record['secret']}")
    handler = _handler(module, state, [("Cookie", dup)])
    assert handler._cookie_device() is None
    had, device_id, _secret = parse_device_cookie(
        [f"xjarvis_relay_device={record['id']}:{record['secret']}"],
        "jarvis_relay_device")
    assert had is False and device_id is None
    good = _handler(module, state, [(
        "Cookie", f"jarvis_relay_device={record['id']}:{record['secret']}")])
    assert good._cookie_device()["id"] == record["id"]


def test_cross_site_write_without_origin_rejected(tmp_path):
    module = _relay(tmp_path)
    state = _state(module, tmp_path)
    for pairs in (
            [("Host", "192.168.1.10:8090"),
             ("Sec-Fetch-Site", "cross-site")],
            [("Host", "192.168.1.10:8090"),
             ("Sec-Fetch-Site", "same-site")],
            [("Host", "192.168.1.10:8090"),
             ("Referer", "http://evil.example/x")],
            [("Host", "192.168.1.10:8090"),
             ("Origin", "http://192.168.1.10:8090/evil")]):
        handler = _handler(module, state, pairs, command="POST")
        assert handler._origin_is_own() is False, pairs
    own = _handler(module, state, [
        ("Host", "192.168.1.10:8090"),
        ("Origin", "http://192.168.1.10:8090"),
        ("Sec-Fetch-Site", "same-origin"),
        ("Referer", "http://192.168.1.10:8090/chat")], command="POST")
    assert own._origin_is_own() is True
    bare = _handler(module, state, [("Host", "192.168.1.10:8090")],
                    command="POST")
    assert bare._origin_is_own() is True


def test_unsupported_methods_and_101_not_fake_forward(tmp_path):
    module = _relay(tmp_path)
    state = _state(module, tmp_path)
    for name in ("do_PUT", "do_DELETE", "do_PATCH", "do_TRACE",
                 "do_CONNECT"):
        assert hasattr(module.AdminHandler, name), name
    record = state.devices.add(name="phone", ip="192.168.1.50")
    _Conn.resp = _Resp(101, b"", [("Upgrade", "websocket")])
    handler = _handler(module, state, [], path="/ws")
    handler._connect = lambda: _Conn()
    handler._forward(record, {"access_token": "tok"})
    assert ("status", 502) in handler._sent
    assert ("Transfer-Encoding", "chunked") not in handler._sent


def test_garbage_connections_revoked_cache_and_status(tmp_path):
    module = _relay(tmp_path)
    state = _state(module, tmp_path)
    record = state.devices.add(name="phone", ip="192.168.1.50")
    state.connections = {record["id"]: {object()}}
    assert state.close_all_connections() == 0
    state.connections = {record["id"]: 123}
    assert state.close_all_connections() == 0
    state.connections = "garbage"
    assert state.close_all_connections() == 0
    # 撤销缓存未来时刻不永生：过期重拉。
    calls = []
    state._gateway_call = lambda *a, **k: calls.append(a) or {
        "revoked_relay_device_ids": []}
    state._revoked_cache_at = 99999999999.0
    state.sync_gateway_revocations()
    assert calls, "future cache must resync"
    # status 篡改字段不骑行。
    state.started_at = {"secret": "x"}
    state.lan_port = "evil"
    state.admin_port = [1]
    status = state.status()
    assert status["started_at"] is None
    assert status["lan_port"] is None
    assert status["admin_port"] is None
    assert "secret" not in json.dumps(status)
