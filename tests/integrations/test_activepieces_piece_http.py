"""Activepieces piece-http B-20 收编: connect_apps 单通道真执行 + 负测。

Success tests run the official @activepieces/piece-http 0.13.8
bundle in a Node subprocess against a real loopback HTTP server,
through a connect_apps account (local_runtime connect +
authorize tool grant). They skip only when the locked runtime is
not installed (`npm ci` in src/integrations/activepieces/runtime);
permission/policy negatives run regardless. No mocks of the piece.
"""

import http.server
import json
import threading

import pytest

from src.company_space import CompanySpaceStore, SpaceContext
from src.integrations.activepieces import (
    TOOL_ID, ActivepiecesDenied, ActivepiecesPolicyError,
    connect_piece_account, execute_http_request, runtime_available,
)
from src.integrations.connect_apps import ConnectAppsService
from src.integrations.connection_center import (
    ConnectionCenter, InMemoryCredentialVault,
)

AGENT = "emp-agent"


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
def env(tmp_path):
    store = CompanySpaceStore(tmp_path / "space.db")
    a = store.create_company("Alpha", owner="owner-a")
    b = store.create_company("Beta", owner="owner-b")
    store.add_member(a["space_id"], "emp-member", "member")
    store.add_member(a["space_id"], "emp-viewer", "viewer")
    center = ConnectionCenter(path=str(tmp_path / "cc.db"),
                              vault=InMemoryCredentialVault())
    spaces = {AGENT: a["space_id"]}
    service = ConnectAppsService(
        center,
        space_validator=lambda meta, owners=None: None,
        agent_in_space=lambda agent, space: spaces.get(agent) == space)
    account = connect_piece_account(
        service, owner_principal="emp-member",
        space_id=a["space_id"], company_id=a["company_id"])
    service.set_tool_grant(account["account_id"], agent_id=AGENT,
                           tool_id=TOOL_ID, access="write",
                           actor="emp-member")
    _Handler.hits = []
    server = http.server.HTTPServer(("127.0.0.1", 0), _Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield {
        "store": store, "center": center, "service": service,
        "account": account, "a": a, "b": b,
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
        env["service"], env["account"]["account_id"], ctx,
        store=env["store"], agent_id=AGENT, method=method,
        url=env["base"] + path, **kw)


needs_runtime = pytest.mark.skipif(
    not runtime_available(),
    reason="piece runtime not installed: npm ci in "
           "src/integrations/activepieces/runtime")


@needs_runtime
def test_account_connected_via_local_runtime_no_credential(env):
    account = env["account"]
    assert account["status"] == "connected"
    assert account["auth_method"] == "local_runtime"
    assert account["has_credential"] is False
    # 幂等重连：同 owner/space/label 复用同一账号
    again = connect_piece_account(
        env["service"], owner_principal="emp-member",
        space_id=env["a"]["space_id"], company_id=env["a"]["company_id"])
    assert again["account_id"] == account["account_id"]


@needs_runtime
def test_member_get_real_piece_execution(env):
    result = _call(env, _ctx(env), query_params={"q": "1"})
    assert result.status == 200
    assert result.body == {"ok": True, "path": "/ping?q=1"}
    assert result.piece == "@activepieces/piece-http"
    assert result.piece_version == "0.13.8"
    assert result.account_id == env["account"]["account_id"]
    assert env["hits"] == [("GET", "/ping?q=1")]
    audit = env["service"].audit_log(env["account"]["account_id"])
    actions = [r["action"] for r in audit]
    assert "piece_http_executed" in actions
    executed = [r for r in audit if r["action"] == "piece_http_executed"]
    assert executed[0]["actor"] == "emp-member"
    assert "status=200" in executed[0]["detail"]


@needs_runtime
def test_member_post_json_and_404_passthrough(env):
    created = _call(env, _ctx(env), method="POST", path="/echo",
                    json_body={"hello": "jarvis"})
    assert created.status == 201
    assert created.body == {"echo": {"hello": "jarvis"}}
    missing = _call(env, _ctx(env), path="/missing")
    assert missing.status == 404
    assert missing.body == {"error": "nope"}


def test_no_tool_grant_denied(env):
    with pytest.raises(ActivepiecesDenied):
        execute_http_request(
            env["service"], env["account"]["account_id"], _ctx(env),
            store=env["store"], agent_id="ungranted-agent",
            method="GET", url=env["base"] + "/ping")
    assert env["hits"] == []


def test_read_only_grant_cannot_post(env):
    env["service"].set_tool_grant(
        env["account"]["account_id"], agent_id=AGENT, tool_id=TOOL_ID,
        access="read", policy="read_only", actor="emp-member")
    with pytest.raises(ActivepiecesDenied):
        _call(env, _ctx(env), method="POST", path="/echo",
              json_body={"x": 1})
    assert env["hits"] == []


def test_disabled_account_denied(env):
    env["service"].set_disabled(env["account"]["account_id"], True,
                                 actor="emp-member")
    with pytest.raises(ActivepiecesDenied):
        _call(env, _ctx(env))
    assert env["hits"] == []


def test_viewer_denied(env):
    with pytest.raises(ActivepiecesDenied):
        _call(env, _ctx(env, principal="emp-viewer", role="viewer"))
    assert env["hits"] == []
    audit = env["service"].audit_log(env["account"]["account_id"])
    assert "piece_http_denied" in [r["action"] for r in audit]


def test_non_member_denied(env):
    with pytest.raises(ActivepiecesDenied):
        _call(env, _ctx(env, principal="stranger"))
    assert env["hits"] == []


def test_cross_space_denied(env):
    # emp-member belongs to space A only; claiming space B must fail
    # even with a member role attached to the forged context, and
    # the account is bound to space A (L2 ceiling).
    with pytest.raises(ActivepiecesDenied):
        _call(env, _ctx(env, space="b"))
    assert env["hits"] == []


def test_forged_role_denied(env):
    with pytest.raises(ActivepiecesDenied):
        _call(env, _ctx(env, principal="emp-viewer", role="owner"))
    assert env["hits"] == []


def test_other_owner_denied(env):
    # L1: account owner is emp-member; owner-a (space owner, write
    # role) is still not the account owner.
    with pytest.raises(ActivepiecesDenied):
        _call(env, _ctx(env, principal="owner-a", role="owner"))
    assert env["hits"] == []


def test_credential_header_and_non_loopback_rejected(env):
    with pytest.raises(ActivepiecesPolicyError):
        _call(env, _ctx(env), headers={"Authorization": "Bearer x"})
    with pytest.raises(ActivepiecesPolicyError):
        execute_http_request(
            env["service"], env["account"]["account_id"], _ctx(env),
            store=env["store"], agent_id=AGENT, method="GET",
            url="https://example.com/")
    with pytest.raises(ActivepiecesPolicyError):
        execute_http_request(
            env["service"], env["account"]["account_id"], _ctx(env),
            store=env["store"], agent_id=AGENT, method="GET",
            url="http://user:pass@127.0.0.1:9/")
    assert env["hits"] == []


def test_local_runtime_health_probe(env):
    svc, aid = env["service"], env["account"]["account_id"]
    # 无 probe 本地检查：无凭据不降级、如实标未探活
    out = svc.health_check(aid)
    assert out["health"]["scope"] == "local"
    assert out["status"] == env["account"]["status"]
    # probe 失败 -> degraded + 异常单；probe 成功 -> connected 关单
    out = svc.health_check(aid, probe=lambda a, raw: (False, "down"))
    assert out["status"] == "degraded"
    assert svc.incidents(account_id=aid)
    out = svc.health_check(aid, probe=lambda a, raw: (True, "up"))
    assert out["status"] == "connected"
    assert svc.incidents(account_id=aid) == []


def test_connect_local_runtime_rejects_credential_account(env):
    svc = env["service"]
    acct = svc.create_account("notion", label="n1",
                              owner_principal="emp-member")
    svc.connect_api_key(acct["account_id"], api_key="sk-test",
                        actor="emp-member",
                        validator=lambda k: True)
    with pytest.raises(ValueError):
        svc.connect_local_runtime(acct["account_id"],
                                  probe=lambda: True)
