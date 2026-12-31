"""S3-3 连接收口端到端验真：Google Sheets + Meta（FB/IG）发布适配器。

验真方式：本地 stub 服务器（http.server）模拟厂商 API 形状——
Sheets 的 values 读/追加/更新响应与 Google 错误体、Graph 的
feed/media/media_publish 响应与 Graph 错误体；适配器经真实 HTTP
打到 stub，验请求构造、鉴权、响应解析、错误映射成人话、审批
fail-closed（未批时 stub 必须零请求）。真账号实测不在本期。
"""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

import pytest

from src.integrations.approval_gate import ApprovalRequiredError, WriteApprovalGate
from src.integrations.base_adapter import IntegrationConfig, IntegrationError
from src.integrations.google_sheets_adapter import GoogleSheetsAdapter
from src.integrations.meta_social_adapter import MetaSocialAdapter
from src.integrations.registry import IntegrationRegistry, register_s3_connnew_adapter_classes


# ---------------------------------------------------------------- stub 服务器


class _StubState:
    def __init__(self) -> None:
        self.requests: list[dict] = []


def _make_server(handler_cls):
    state = _StubState()
    handler_cls.state = state
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler_cls)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, state, f"http://127.0.0.1:{server.server_address[1]}"


class SheetsStubHandler(BaseHTTPRequestHandler):
    state: _StubState

    def log_message(self, *args):  # 静音
        pass

    def _reply(self, code, payload):
        body = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _record(self, method):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b""
        self.state.requests.append({
            "method": method, "path": self.path,
            "authorization": self.headers.get("Authorization"),
            "body": json.loads(raw) if raw else {},
        })

    def do_GET(self):
        self._record("GET")
        if "/values/" in self.path and "missing" in self.path:
            return self._reply(404, {"error": {"code": 404, "message": "Requested entity was not found.",
                                               "status": "NOT_FOUND"}})
        if "/values/" in self.path and "denied" in self.path:
            return self._reply(403, {"error": {"code": 403, "message": "The caller does not have permission",
                                               "status": "PERMISSION_DENIED"}})
        return self._reply(200, {"range": "Sheet1!A1:B2", "majorDimension": "ROWS",
                                 "values": [["name", "qty"], ["apple", "3"]]})

    def do_POST(self):
        self._record("POST")
        return self._reply(200, {"spreadsheetId": "sid-1",
                                 "updates": {"updatedRange": "Sheet1!A3:B3", "updatedRows": 1,
                                             "updatedColumns": 2, "updatedCells": 2}})

    def do_PUT(self):
        self._record("PUT")
        return self._reply(200, {"spreadsheetId": "sid-1", "updatedRange": "Sheet1!A1:B1",
                                 "updatedRows": 1, "updatedColumns": 2, "updatedCells": 2})


class GraphStubHandler(BaseHTTPRequestHandler):
    state: _StubState

    def log_message(self, *args):
        pass

    def _reply(self, code, payload):
        body = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length).decode() if length else ""
        form = {k: v[0] for k, v in parse_qs(raw).items()}
        self.state.requests.append({"method": "POST", "path": self.path, "form": form})
        path = urlparse(self.path).path
        if path.endswith("/feed"):
            if form.get("message") == "TRIGGER_TOKEN_ERROR":
                return self._reply(400, {"error": {"message": "Invalid OAuth access token.",
                                                   "type": "OAuthException", "code": 190}})
            if form.get("message") == "TRIGGER_PERM_ERROR":
                return self._reply(403, {"error": {"message": "(#200) Requires pages_manage_posts",
                                                   "type": "OAuthException", "code": 200}})
            return self._reply(200, {"id": "111_222"})
        if path.endswith("/media"):
            return self._reply(200, {"id": "container-9"})
        if path.endswith("/media_publish"):
            assert form.get("creation_id") == "container-9"
            return self._reply(200, {"id": "ig-post-7"})
        return self._reply(404, {"error": {"message": "Unknown path", "type": "GraphMethodException", "code": 100}})


@pytest.fixture()
def sheets_stub():
    # google-check-b pins the Sheets bearer to the official host;
    # the stub seam is now httpx transport injection, not a
    # loopback base_url. State doubles as the transport handle.
    state = _StubState()
    yield state, state


@pytest.fixture()
def graph_stub():
    server, state, base = _make_server(GraphStubHandler)
    yield state, base
    server.shutdown()


def _approved_gate():
    return WriteApprovalGate(checker=lambda aid: "approved" if aid == "ok-1" else "pending")


def _sheets(state, gate=None):
    import httpx

    def handler(request):
        body = json.loads(request.content) if request.content else {}
        state.requests.append({
            "method": request.method, "path": str(request.url.path),
            "authorization": request.headers.get("Authorization"),
            "body": body,
        })
        path = str(request.url)
        if request.method == "GET" and "missing" in path:
            return httpx.Response(404, json={"error": {
                "code": 404, "message": "Requested entity was not found.",
                "status": "NOT_FOUND"}})
        if request.method == "GET" and "denied" in path:
            return httpx.Response(403, json={"error": {
                "code": 403,
                "message": "The caller does not have permission",
                "status": "PERMISSION_DENIED"}})
        if request.method == "GET":
            return httpx.Response(200, json={
                "range": "Sheet1!A1:B2", "majorDimension": "ROWS",
                "values": [["name", "qty"], ["apple", "3"]]})
        if request.method == "POST":
            return httpx.Response(200, json={
                "spreadsheetId": "sid-1",
                "updates": {"updatedRange": "Sheet1!A3:B3",
                            "updatedRows": 1, "updatedColumns": 2,
                            "updatedCells": 2}})
        return httpx.Response(200, json={
            "spreadsheetId": "sid-1", "updatedRange": "Sheet1!A1:B1",
            "updatedRows": 1, "updatedColumns": 2, "updatedCells": 2})

    cfg = IntegrationConfig(name="google_sheets",
                            base_url="https://sheets.googleapis.com/v4",
                            access_token="sheets-token")
    return GoogleSheetsAdapter(
        cfg, approval_gate=gate if gate is not None else _approved_gate(),
        transport=httpx.MockTransport(handler))


def _meta(base, gate=None):
    cfg = IntegrationConfig(name="meta_social", base_url=base)
    return MetaSocialAdapter(cfg, approval_gate=gate if gate is not None else _approved_gate(),
                             token_resolver=lambda: {"access_token": "meta-token",
                                                     "page_id": "111", "ig_user_id": "999"})


# ---------------------------------------------------------------- Sheets


class TestSheets:
    def test_read_values_and_auth_header(self, sheets_stub):
        state, base = sheets_stub
        adapter = _sheets(base)
        assert adapter.connect() is True
        rows = adapter.get_values("sid-1", "Sheet1!A1:B2")
        assert rows == [["name", "qty"], ["apple", "3"]]
        req = state.requests[-1]
        assert req["method"] == "GET"
        assert req["authorization"] == "Bearer sheets-token"  # 复用 Google 凭据链的 Bearer 口径
        assert "/spreadsheets/sid-1/values/" in unquote(req["path"])

    def test_append_values_write_with_approval(self, sheets_stub):
        state, base = sheets_stub
        out = _sheets(base).append_values("sid-1", "Sheet1", [["pear", "5"]], approval_id="ok-1")
        assert out["updated_rows"] == 1 and out["updated_cells"] == 2
        req = state.requests[-1]
        assert req["method"] == "POST" and ":append" in unquote(req["path"])
        assert req["body"]["values"] == [["pear", "5"]]

    def test_update_values_write_with_approval(self, sheets_stub):
        state, base = sheets_stub
        out = _sheets(base).update_values("sid-1", "Sheet1!A1:B1", [["x", "y"]], approval_id="ok-1")
        assert out["updated_range"] == "Sheet1!A1:B1"
        assert state.requests[-1]["method"] == "PUT"

    def test_write_denied_without_approval_sends_nothing(self, sheets_stub):
        state, base = sheets_stub
        adapter = _sheets(base)
        with pytest.raises(ApprovalRequiredError):
            adapter.append_values("sid-1", "Sheet1", [["a"]])  # 无 approval_id
        with pytest.raises(ApprovalRequiredError):
            adapter.update_values("sid-1", "Sheet1!A1", [["a"]], approval_id="not-approved")
        assert state.requests == []  # fail-closed：stub 零请求

    def test_write_denied_without_approval_channel(self, sheets_stub):
        state, base = sheets_stub
        cfg = IntegrationConfig(name="google_sheets", base_url="https://sheets.googleapis.com/v4", access_token="t",
                                extra={"use_decision_approval": False})
        adapter = GoogleSheetsAdapter(cfg)  # 无 checker 的门
        assert adapter.get_status().extra["approval_channel"] is False
        with pytest.raises(ApprovalRequiredError):
            adapter.append_values("sid-1", "Sheet1", [["a"]], approval_id="ok-1")
        assert state.requests == []

    def test_error_mapping_not_found(self, sheets_stub):
        _, base = sheets_stub
        with pytest.raises(IntegrationError) as exc:
            _sheets(base).get_values("missing", "Sheet1!A1")
        assert "找不到这张电子表格" in str(exc.value)

    def test_error_mapping_permission(self, sheets_stub):
        _, base = sheets_stub
        with pytest.raises(IntegrationError) as exc:
            _sheets(base).get_values("denied", "Sheet1!A1")
        assert "没有这张表的权限" in str(exc.value)

    def test_not_configured_no_token(self, monkeypatch):
        monkeypatch.delenv("JARVIS_GOOGLE_ACCESS_TOKEN", raising=False)
        cfg = IntegrationConfig(name="google_sheets", base_url="http://127.0.0.1:9")
        adapter = GoogleSheetsAdapter(cfg, approval_gate=_approved_gate())
        with pytest.raises(IntegrationError) as exc:
            adapter.get_values("sid", "A1")
        assert "还没接通" in str(exc.value)


# ---------------------------------------------------------------- Meta


class TestMeta:
    def test_page_post_with_approval(self, graph_stub):
        state, base = graph_stub
        out = _meta(base).post_to_page("hello world", approval_id="ok-1")
        assert out == {"id": "111_222", "page_id": "111", "published": True}
        form = state.requests[-1]["form"]
        assert form["message"] == "hello world"
        assert form["access_token"] == "meta-token"  # vault 凭据经 resolver 注入
        assert state.requests[-1]["path"].endswith("/111/feed")

    def test_ig_two_step_publish(self, graph_stub):
        state, base = graph_stub
        out = _meta(base).publish_ig_photo("https://img.example/x.jpg", caption="cap",
                                           approval_id="ok-1")
        assert out["id"] == "ig-post-7" and out["published"] is True
        paths = [r["path"] for r in state.requests]
        assert paths[0].endswith("/999/media") and paths[1].endswith("/999/media_publish")
        assert state.requests[0]["form"]["image_url"] == "https://img.example/x.jpg"

    def test_publish_denied_without_approval_sends_nothing(self, graph_stub):
        state, base = graph_stub
        adapter = _meta(base)
        with pytest.raises(ApprovalRequiredError):
            adapter.post_to_page("hi")
        with pytest.raises(ApprovalRequiredError):
            adapter.publish_ig_photo("https://img.example/x.jpg", approval_id="pending-1")
        assert state.requests == []
        assert adapter._approval_gate.audit_trail  # 拒绝留痕

    def test_publish_denied_without_channel(self, graph_stub):
        state, base = graph_stub
        cfg = IntegrationConfig(name="meta_social", base_url=base,
                                extra={"use_decision_approval": False})
        adapter = MetaSocialAdapter(cfg, token_resolver=lambda: {"access_token": "t"})
        with pytest.raises(ApprovalRequiredError):
            adapter.post_to_page("hi", page_id="1", approval_id="ok-1")
        assert state.requests == []

    def test_error_mapping_token_expired(self, graph_stub):
        _, base = graph_stub
        with pytest.raises(IntegrationError) as exc:
            _meta(base).post_to_page("TRIGGER_TOKEN_ERROR", approval_id="ok-1")
        assert "令牌已失效" in str(exc.value)

    def test_error_mapping_permission(self, graph_stub):
        _, base = graph_stub
        with pytest.raises(IntegrationError) as exc:
            _meta(base).post_to_page("TRIGGER_PERM_ERROR", approval_id="ok-1")
        assert "缺少发布权限" in str(exc.value)

    def test_not_configured_no_vault_token(self):
        cfg = IntegrationConfig(name="meta_social", base_url="http://127.0.0.1:9")
        adapter = MetaSocialAdapter(cfg, approval_gate=_approved_gate(),
                                    token_resolver=lambda: {})
        with pytest.raises(IntegrationError) as exc:
            adapter.post_to_page("hi", page_id="1", approval_id="ok-1")
        assert "还没接通" in str(exc.value)


# ---------------------------------------------------------------- 登记


class TestRegistry:
    def test_register_new_classes_only_adds(self):
        registry = IntegrationRegistry()
        register_s3_connnew_adapter_classes(registry)
        classes = registry.discover_adapter_classes()
        assert classes["google_sheets"] is GoogleSheetsAdapter
        assert classes["meta_social"] is MetaSocialAdapter
        adapter = registry.create_and_register(
            "google_sheets",
            IntegrationConfig(name="google_sheets", base_url="", access_token="t"))
        assert isinstance(adapter, GoogleSheetsAdapter)
        assert adapter.config.base_url == "https://sheets.googleapis.com/v4"

    def test_lazy_package_import(self):
        from src.integrations import GoogleSheetsAdapter as GS, MetaSocialAdapter as MS
        assert GS is GoogleSheetsAdapter and MS is MetaSocialAdapter
