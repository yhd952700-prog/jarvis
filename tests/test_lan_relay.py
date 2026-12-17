"""局域网中继的回归测试：配对一次性、开发接口收敛、健康探针裁剪、登录冷却。

不启动真实网关：用一个最小假后端验证「中继这一层」的边界。
"""
from __future__ import annotations

import http.client
import importlib.util
import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RELAY_PATH = ROOT / "scripts" / "ops" / "lan_relay.py"


def _load_relay():
    spec = importlib.util.spec_from_file_location("lan_relay_under_test", RELAY_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class _FakeBackend(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    seen_origin: list[str] = []
    seen_host: list[str] = []
    # 网关注册表互通的假后端状态：撤销名单 / 登记记录 / 管理撤销通知
    revoked_relay_ids: set = set()
    registered_relay_ids: list = []
    gateway_revoked_ids: list = []

    def log_message(self, *args) -> None:
        pass

    def _json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        _FakeBackend.seen_origin.append(self.headers.get("Origin", ""))
        _FakeBackend.seen_host.append(self.headers.get("Host", ""))
        if self.path == "/v1/health":
            self._json(
                200,
                {
                    "status": "ok",
                    "timestamp": 123,
                    "version": "9.9.9",
                    "ai_provider": {"type": "cloud", "mode": "live"},
                    "trace_id": "trace-abc",
                },
            )
            return
        if self.path == "/v1/ready":
            self._json(200, {"status": "ready", "api_key_manager": {"total_keys": 3}})
            return
        if self.path.startswith("/docs"):
            self._json(200, {"openapi": "leaked"})
            return
        if self.path == "/v1/cross-device/relay-revocations":
            self._json(200, {"revoked_relay_device_ids": sorted(_FakeBackend.revoked_relay_ids)})
            return
        self._json(200, {"ok": True})

    def do_POST(self) -> None:
        _FakeBackend.seen_origin.append(self.headers.get("Origin", ""))
        _FakeBackend.seen_host.append(self.headers.get("Host", ""))
        length = int(self.headers.get("Content-Length", 0) or 0)
        raw = self.rfile.read(length) if length else b"{}"
        if self.path == "/v1/auth/login":
            payload = json.loads(raw.decode("utf-8") or "{}")
            if payload.get("password") == "good":
                self._json(
                    200,
                    {"access_token": "token-ok", "expires_in": 3600, "expires_at": 999},
                )
            else:
                self._json(401, {"detail": "账号或密码不正确"})
            return
        if self.path == "/v1/auth/logout":
            self._json(200, {"revoked": True})
            return
        if self.path == "/v1/auth/device":
            payload = json.loads(raw.decode("utf-8") or "{}")
            if payload.get("device_id") in _FakeBackend.revoked_relay_ids:
                # 与真网关结构化错误体同形：code 摊平顶层，detail 是文案
                self._json(403, {"code": "device_revoked",
                                 "message": "这台设备已被撤销",
                                 "detail": "这台设备已被撤销"})
                return
            self._json(200, {"access_token": "token-device", "expires_in": 3600})
            return
        if self.path == "/v1/cross-device/relay-devices":
            payload = json.loads(raw.decode("utf-8") or "{}")
            _FakeBackend.registered_relay_ids.append(payload.get("relay_device_id"))
            self._json(201, {"ok": True})
            return
        if self.path.startswith("/v1/cross-device/relay-devices/") and self.path.endswith("/revoke"):
            _FakeBackend.gateway_revoked_ids.append(self.path.split("/")[4])
            self._json(200, {"ok": True})
            return
        self._json(200, {"ok": True})


class LanRelayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.relay_module = _load_relay()

        cls.backend = ThreadingHTTPServer(("127.0.0.1", 0), _FakeBackend)
        cls.backend.daemon_threads = True
        threading.Thread(target=cls.backend.serve_forever, daemon=True).start()

        cls.device_file = Path(cls._tmpfile())
        cls.state = cls.relay_module.RelayState(
            backend_host="127.0.0.1",
            backend_port=cls.backend.server_port,
            lan_host="127.0.0.1",
            lan_port=0,
            admin_port=0,
            devices=cls.relay_module.DeviceStore(cls.device_file),
            admin_token="test-token",
        )
        cls.lan = ThreadingHTTPServer(("127.0.0.1", 0), cls.relay_module.RelayHandler)
        cls.lan.daemon_threads = True
        cls.lan.relay = cls.state
        threading.Thread(target=cls.lan.serve_forever, daemon=True).start()

        cls.admin = ThreadingHTTPServer(("127.0.0.1", 0), cls.relay_module.AdminHandler)
        cls.admin.daemon_threads = True
        cls.admin.relay = cls.state
        threading.Thread(target=cls.admin.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls) -> None:
        for server in (cls.lan, cls.admin, cls.backend):
            server.shutdown()
            server.server_close()
        cls.device_file.unlink(missing_ok=True)

    @staticmethod
    def _tmpfile() -> str:
        import tempfile

        handle = tempfile.NamedTemporaryFile(delete=False, suffix=".json")
        handle.close()
        return handle.name

    def _request(
        self,
        method: str,
        path: str,
        *,
        body: bytes | None = None,
        cookie: str = "",
        headers: dict | None = None,
    ):
        connection = http.client.HTTPConnection("127.0.0.1", self.lan.server_port, timeout=10)
        merged = dict(headers or {})
        if cookie:
            merged["Cookie"] = cookie
        if body is not None:
            merged["Content-Length"] = str(len(body))
        connection.request(method, path, body=body, headers=merged)
        response = connection.getresponse()
        raw = response.read()
        result = (response.status, dict(response.getheaders()), raw)
        connection.close()
        return result

    def _pair(self) -> str:
        code = self.state.pair_snapshot()["pair_code"]
        status, headers, _ = self._request(
            "POST",
            "/__relay/pair",
            body=f"code={code}".encode("utf-8"),
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        self.assertEqual(status, 303)
        raw_cookie = headers.get("Set-Cookie", "")
        return raw_cookie.split(";", 1)[0]

    def test_unpaired_cannot_reach_api(self) -> None:
        status, _, raw = self._request("GET", "/v1/health")
        self.assertEqual(status, 401)
        self.assertIn("未配对", raw.decode("utf-8"))

    def test_dev_interfaces_are_404_before_pairing(self) -> None:
        # 未配对也不能靠 401/404 差异探测出开发接口：一律 404。
        for path in ("/docs", "/openapi.json", "/v1/ready"):
            status, _, _ = self._request("GET", path)
            self.assertEqual(status, 404, path)

    def test_pair_new_rotates_without_deadlock(self) -> None:
        # 回归：rotate_pair_code 持锁时又调 pair_snapshot，普通 Lock 会自锁死，
        # 表现为管理面 POST /pair/new 与随后 GET /status 一起超时。
        before = self.state.pair_snapshot()["pair_code"]
        connection = http.client.HTTPConnection("127.0.0.1", self.admin.server_port, timeout=5)
        connection.request(
            "POST", "/pair/new", headers={"Authorization": "Bearer test-token", "Content-Length": "0"}
        )
        response = connection.getresponse()
        self.assertEqual(response.status, 200)
        payload = json.loads(response.read().decode("utf-8"))
        connection.close()
        self.assertNotEqual(payload["pair_code"], before)

        connection = http.client.HTTPConnection("127.0.0.1", self.admin.server_port, timeout=5)
        connection.request("GET", "/status", headers={"Authorization": "Bearer test-token"})
        response = connection.getresponse()
        self.assertEqual(response.status, 200)
        response.read()
        connection.close()

    def test_pair_code_is_single_use(self) -> None:
        code = self.state.pair_snapshot()["pair_code"]
        first = self._request(
            "POST",
            "/__relay/pair",
            body=f"code={code}".encode("utf-8"),
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        self.assertEqual(first[0], 303)
        second = self._request(
            "POST",
            "/__relay/pair",
            body=f"code={code}".encode("utf-8"),
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        self.assertEqual(second[0], 200)
        self.assertIn("无效或已过期", second[2].decode("utf-8"))

    def test_dev_interfaces_are_404_and_health_is_trimmed(self) -> None:
        cookie = self._pair()
        status, _, _ = self._request("GET", "/docs", cookie=cookie)
        self.assertEqual(status, 404)
        status, _, _ = self._request("GET", "/v1/ready", cookie=cookie)
        self.assertEqual(status, 404)

        status, _, raw = self._request("GET", "/v1/health", cookie=cookie)
        self.assertEqual(status, 200)
        payload = json.loads(raw.decode("utf-8"))
        self.assertEqual(set(payload), {"status", "timestamp"})
        self.assertNotIn("version", raw.decode("utf-8"))
        self.assertNotIn("ai_provider", raw.decode("utf-8"))

    def test_origin_is_stripped_and_host_rewritten(self) -> None:
        cookie = self._pair()
        _FakeBackend.seen_origin.clear()
        _FakeBackend.seen_host.clear()
        self._request(
            "POST",
            "/v1/policy/approvals/reject",
            body=json.dumps({"pending_id": "pending:1", "reason": "test"}).encode("utf-8"),
            cookie=cookie,
            headers={
                "Content-Type": "application/json",
                "Origin": f"http://127.0.0.1:{self.lan.server_port}",
            },
        )
        # 手机同源写请求：Origin 被剥掉（网关生产态的回环放行不一定可用），
        # Host 改写成回环，网关只看到本机来源。
        self.assertEqual(_FakeBackend.seen_origin[-1], "")
        self.assertEqual(_FakeBackend.seen_host[-1], f"127.0.0.1:{self.backend.server_port}")

    def test_foreign_origin_write_is_rejected(self) -> None:
        cookie = self._pair()
        status, _, raw = self._request(
            "POST",
            "/v1/policy/approvals/reject",
            body=json.dumps({"pending_id": "pending:1", "reason": "test"}).encode("utf-8"),
            cookie=cookie,
            headers={"Content-Type": "application/json", "Origin": "http://evil.example"},
        )
        self.assertEqual(status, 403)
        self.assertIn("跨站写请求", raw.decode("utf-8"))

    def test_password_login_is_refused_on_lan(self) -> None:
        """手机端不提供密码登录，只有配对码换来的设备凭证。

        这条替换了原来的「登录失败冷却」：路径不再转发，就没有在手机上爆破
        管理员密码的通道，冷却也就无从触发。正确密码同样换不到令牌。
        """
        cookie = self._pair()
        _FakeBackend.seen_origin.clear()
        status, _, raw = self._request(
            "POST",
            "/v1/auth/login",
            body=json.dumps({"password": "good"}).encode("utf-8"),
            cookie=cookie,
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(status, 403)
        self.assertIn("手机端不支持这项操作", raw.decode("utf-8"))
        self.assertEqual(_FakeBackend.seen_origin, [])

    def _device_id_for_cookie(self, cookie: str) -> str:
        return cookie.split("=", 1)[1].split(":", 1)[0]

    def test_pair_registers_with_gateway(self) -> None:
        _FakeBackend.registered_relay_ids.clear()
        cookie = self._pair()
        self.assertIn(self._device_id_for_cookie(cookie),
                      _FakeBackend.registered_relay_ids)

    def test_gateway_revocation_sync_pops_cookie(self) -> None:
        """桌面在网关撤销设备后，中继同步名单 pop 设备，Cookie 立即失效。"""
        cookie = self._pair()
        device_id = self._device_id_for_cookie(cookie)
        status, _, _ = self._request("GET", "/v1/health", cookie=cookie)
        self.assertEqual(status, 200)
        _FakeBackend.revoked_relay_ids.add(device_id)
        try:
            self.state._revoked_cache_at = 0  # 强制下一次请求同步
            status, _, raw = self._request("GET", "/v1/health", cookie=cookie)
            self.assertEqual(status, 401)
            self.assertIn("未配对", raw.decode("utf-8"))
            self.assertFalse(self.state.devices.has(device_id))
        finally:
            _FakeBackend.revoked_relay_ids.discard(device_id)
            self.state._revoked_cache_at = 0

    def test_mint_device_revoked_pops_cookie(self) -> None:
        """名单同步还没赶上时，换令牌遇 device_revoked 也 pop 设备。"""
        cookie = self._pair()
        device_id = self._device_id_for_cookie(cookie)
        _FakeBackend.revoked_relay_ids.add(device_id)
        try:
            # 冻结名单缓存为空，逼请求走换令牌路径
            import time as _time
            self.state._revoked_cache = set()
            self.state._revoked_cache_at = _time.time()
            status, _, raw = self._request("GET", "/v1/cross-device/version",
                                           cookie=cookie)
            self.assertEqual(status, 401)
            self.assertIn("已被电脑端撤销", raw.decode("utf-8"))
            self.assertFalse(self.state.devices.has(device_id))
        finally:
            _FakeBackend.revoked_relay_ids.discard(device_id)
            self.state._revoked_cache_at = 0

    def test_admin_revoke_notifies_gateway(self) -> None:
        cookie = self._pair()
        device_id = self._device_id_for_cookie(cookie)
        _FakeBackend.gateway_revoked_ids.clear()
        connection = http.client.HTTPConnection("127.0.0.1", self.admin.server_port, timeout=10)
        connection.request(
            "POST",
            f"/devices/{device_id}/revoke",
            headers={"Authorization": "Bearer test-token", "Content-Length": "0"},
        )
        response = connection.getresponse()
        self.assertEqual(response.status, 200)
        response.read()
        connection.close()
        self.assertIn(device_id, _FakeBackend.gateway_revoked_ids)

    def test_device_store_preserves_foreign_keys(self) -> None:
        """旧合并文件里的网关键（pairing_codes/devices）保存时不被抹掉。"""
        import tempfile
        handle = tempfile.NamedTemporaryFile(delete=False, suffix=".json")
        handle.close()
        path = Path(handle.name)
        path.write_text(json.dumps({
            "pairing_codes": [{"code_hash": "abc"}],
            "devices": [{"device_id": "dev-1"}],
        }), encoding="utf-8")
        store = self.relay_module.DeviceStore(path)
        record = store.add(name="手机", ip="192.168.1.2")
        raw = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(raw["pairing_codes"], [{"code_hash": "abc"}])
        self.assertEqual(raw["devices"], [{"device_id": "dev-1"}])
        self.assertIn(record["id"], raw)
        path.unlink(missing_ok=True)

    def test_device_list_and_revoke(self) -> None:
        cookie = self._pair()
        connection = http.client.HTTPConnection("127.0.0.1", self.admin.server_port, timeout=10)
        connection.request("GET", "/devices", headers={"Authorization": "Bearer test-token"})
        response = connection.getresponse()
        payload = json.loads(response.read().decode("utf-8"))
        connection.close()
        device_id = payload["devices"][0]["id"]

        connection = http.client.HTTPConnection("127.0.0.1", self.admin.server_port, timeout=10)
        connection.request(
            "POST",
            f"/devices/{device_id}/revoke",
            headers={"Authorization": "Bearer test-token", "Content-Length": "0"},
        )
        response = connection.getresponse()
        self.assertEqual(response.status, 200)
        response.read()
        connection.close()

        status, _, raw = self._request("GET", "/v1/health", cookie=cookie)
        self.assertEqual(status, 401)
        self.assertIn("未配对", raw.decode("utf-8"))


if __name__ == "__main__":
    unittest.main()
