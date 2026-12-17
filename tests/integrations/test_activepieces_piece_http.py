"""Activepieces piece-http POC: real subprocess execution + negatives.

The success tests run the official @activepieces/piece-http 0.13.8
bundle in a Node subprocess against a real loopback HTTP server.
They skip only when the locked runtime is not installed
(`npm install` in src/integrations/activepieces/runtime); the
permission/policy negatives run regardless. No mocks of the piece.
"""

import http.server
import json
import threading

import pytest

from src.company_space import CompanySpaceStore, SpaceContext
from src.integrations.activepieces import (
    ENABLED_ENV, ActivepiecesDenied, ActivepiecesDisabled,
    ActivepiecesPolicyError, execute_http_request, runtime_available,
)
from src.integrations.connection_center import ConnectionCenter


class _Handler(http.server.BaseHTTPRequestHandler):
    hits = []

    def _reply(self, code, payload):
        body = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        type(self).hits.append(("GET", self.path))
        if self.path.startswith("/missing"):
            self._reply(404, {"error": "nope"})
        else:
            self._reply(200, {"ok": True, "path": self.path})

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length)
        type(self).hits.append(("POST", self.path))
        self._reply(201, {"echo": json.loads(raw or b"{}")})

    def log_message(self, *args):
        pass


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv(ENABLED_ENV, "1")
    store = CompanySpaceStore(tmp_path / "space.db")
    a = store.create_company("Alpha", owner="owner-a")
    b = store.create_company("Beta", owner="owner-b")
    store.add_member(a["space_id"], "emp-member", "member")
    store.add_member(a["space_id"], "emp-viewer", "viewer")
    center = ConnectionCenter(path=str(tmp_path / "cc.db"))
    _Handler.hits = []
    server = http.server.HTTPServer(("127.0.0.1", 0), _Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield {
        "store": store, "center": center, "a": a, "b": b,
        "base": f"http://127.0.0.1:{server.server_address[1]}",
        "hits": _Handler.hits,
    }
    server.shutdown()
    store.close()


def _ctx(env, space="a", principal="emp-member", role="member"):
    return SpaceContext(space_id=env[space]["space_id"],
                        principal_id=principal, role=role)


def _call(env, ctx, method="GET", path="/ping", **kw):
    return execute_http_request(
        ctx, store=env["store"], method=method,
        url=env["base"] + path, audit=env["center"], **kw)


needs_runtime = pytest.mark.skipif(
    not runtime_available(),
    reason="piece runtime not installed: npm install in "
           "src/integrations/activepieces/runtime")


@needs_runtime
def test_member_get_real_piece_execution(env):
    result = _call(env, _ctx(env), query_params={"q": "1"})
    assert result.status == 200
    assert result.body == {"ok": True, "path": "/ping?q=1"}
    assert result.piece == "@activepieces/piece-http"
    assert result.piece_version == "0.13.8"
    assert env["hits"] == [("GET", "/ping?q=1")]
    audit = env["center"].audit_log("activepieces-piece-http")
    assert [r["action"] for r in audit] == ["piece_http_executed"]
    assert audit[0]["actor"] == "emp-member"
    assert "status=200" in audit[0]["detail"]


@needs_runtime
def test_member_post_json_and_404_passthrough(env):
    created = _call(env, _ctx(env), method="POST", path="/echo",
                    json_body={"hello": "jarvis"})
    assert created.status == 201
    assert created.body == {"echo": {"hello": "jarvis"}}
    missing = _call(env, _ctx(env), path="/missing")
    assert missing.status == 404
    assert missing.body == {"error": "nope"}


def test_flag_off_by_default(env, monkeypatch):
    monkeypatch.delenv(ENABLED_ENV, raising=False)
    with pytest.raises(ActivepiecesDisabled):
        _call(env, _ctx(env))
    assert env["hits"] == []


def test_viewer_denied(env):
    with pytest.raises(ActivepiecesDenied):
        _call(env, _ctx(env, principal="emp-viewer", role="viewer"))
    assert env["hits"] == []
    audit = env["center"].audit_log("activepieces-piece-http")
    assert [r["action"] for r in audit] == ["piece_http_denied"]


def test_non_member_denied(env):
    with pytest.raises(ActivepiecesDenied):
        _call(env, _ctx(env, principal="stranger"))
    assert env["hits"] == []


def test_cross_space_denied(env):
    # emp-member belongs to space A only; claiming space B must fail
    # even with a member role attached to the forged context.
    with pytest.raises(ActivepiecesDenied):
        _call(env, _ctx(env, space="b"))
    assert env["hits"] == []


def test_forged_role_denied(env):
    # Viewer claiming owner in their own space: stored role wins.
    with pytest.raises(ActivepiecesDenied):
        _call(env, _ctx(env, principal="emp-viewer", role="owner"))
    assert env["hits"] == []


def test_credential_header_and_non_loopback_rejected(env):
    with pytest.raises(ActivepiecesPolicyError):
        _call(env, _ctx(env), headers={"Authorization": "Bearer x"})
    with pytest.raises(ActivepiecesPolicyError):
        execute_http_request(
            _ctx(env), store=env["store"], method="GET",
            url="https://example.com/", audit=env["center"])
    with pytest.raises(ActivepiecesPolicyError):
        execute_http_request(
            _ctx(env), store=env["store"], method="GET",
            url="http://user:pass@127.0.0.1:9/", audit=env["center"])
    assert env["hits"] == []
