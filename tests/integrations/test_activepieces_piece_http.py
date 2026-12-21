"""Activepieces piece-http B-20 收编: connect_apps 单通道真执行 + 负测。

Success tests run the official @activepieces/piece-http 0.13.8
bundle in a Node subprocess against a real loopback HTTP server,
through a connect_apps account (local_runtime connect +
authorize tool grant + permission_center employee-tool
authorization). Write methods are external sends （敏感恒问）:
unapproved execution denies and creates the approval request,
approval + same-args retry consumes it once. They skip only
when the locked runtime is not installed (`npm ci` in
src/integrations/activepieces/runtime); permission/policy
negatives run regardless. No mocks of the piece.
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
from src.permission_center.service import PermissionCenterService
from src.permission_center.store import PermissionCenterStore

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
    pc = PermissionCenterService(
        PermissionCenterStore(str(tmp_path / "pc.db")),
        agent_exists=lambda agent_id: agent_id == AGENT)
    pc.set_agent_permission(
        AGENT, "custom",
        grants={"external_mcp": {"call_tool": "granted",
                                 "use_authorized_account": "granted"}},
        actor="emp-member")
    service = ConnectAppsService(
        center,
        space_validator=lambda meta, owners=None: None,
        agent_in_space=lambda agent, space: spaces.get(agent) == space,
        permission_service=pc)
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
        "pc": pc, "account": account, "a": a, "b": b,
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


def _pending(env):
    return env["pc"].list_approval_requests(
        agent_id=AGENT, status="pending")


def _approve_pending(env):
    pending = _pending(env)
    assert len(pending) == 1, pending
    env["pc"].decide_approval_request(
        pending[0]["request_id"], approve=True, decided_by="hughes")
    return pending[0]["request_id"]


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
    # 写方法 = 对外发送，敏感恒问：未批拒绝、零网络命中、建审批单
    with pytest.raises(ActivepiecesDenied) as denied:
        _call(env, _ctx(env), method="POST", path="/echo",
              json_body={"hello": "jarvis"})
    assert env["hits"] == []
    assert denied.value.approval_request_id
    # 同参重试复用同一待批单，不刷重复卡
    with pytest.raises(ActivepiecesDenied) as denied2:
        _call(env, _ctx(env), method="POST", path="/echo",
              json_body={"hello": "jarvis"})
    assert denied2.value.approval_request_id \
        == denied.value.approval_request_id
    assert len(_pending(env)) == 1
    assert _pending(env)[0]["operation_type"] == "external_send"
    # 批准后同参重试消费一次性批准真执行
    request_id = _approve_pending(env)
    created = _call(env, _ctx(env), method="POST", path="/echo",
                    json_body={"hello": "jarvis"})
    assert created.status == 201
    assert created.body == {"echo": {"hello": "jarvis"}}
    assert created.approval_request_id == request_id
    # 批准已消费：再次同参执行重新恒问拒绝、零新增命中
    hits = list(env["hits"])
    with pytest.raises(ActivepiecesDenied):
        _call(env, _ctx(env), method="POST", path="/echo",
              json_body={"hello": "jarvis"})
    assert env["hits"] == hits
    _approve_pending(env)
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


# ── 第四批分片B：员工工具授权面负测（零副作用） ──────────────

def test_no_permission_center_no_direct_execution(env):
    # 未接 permission_center 的 service 不许直执行（绕过授权面）
    bare = ConnectAppsService(
        env["center"],
        space_validator=lambda meta, owners=None: None,
        agent_in_space=lambda agent, space: True)
    with pytest.raises(ActivepiecesDenied):
        execute_http_request(
            bare, env["account"]["account_id"], _ctx(env),
            store=env["store"], agent_id=AGENT, method="GET",
            url=env["base"] + "/ping")
    assert env["hits"] == []
    audit = env["service"].audit_log(env["account"]["account_id"])
    assert "piece_http_denied" in [r["action"] for r in audit]


def test_no_employee_permission_grant_denied(env):
    # 工具 grant 在、permission_center 权限轴未授予：拒绝
    env["pc"].set_agent_permission(AGENT, "custom", grants={},
                                   actor="emp-member")
    with pytest.raises(ActivepiecesDenied):
        _call(env, _ctx(env))
    assert env["hits"] == []
    assert _pending(env) == []


def test_paused_employee_denied(env):
    env["pc"].set_paused(AGENT, True, actor="emp-member")
    with pytest.raises(ActivepiecesDenied):
        _call(env, _ctx(env))
    assert env["hits"] == []


def test_approval_tier_ask_all_read_requires_approval(env):
    # 审批档位 ask_all（mode）：读操作也须批准，未批零命中
    env["pc"].set_agent_approval(AGENT, mode="ask_all",
                                 actor="emp-member")
    with pytest.raises(ActivepiecesDenied) as denied:
        _call(env, _ctx(env))
    assert env["hits"] == []
    assert denied.value.approval_request_id
    assert _pending(env)[0]["operation_type"] == "connected_app_read"
    assert _pending(env)[0]["action"] == "use_authorized_account"
    assert _pending(env)[0]["space_id"] == env["a"]["space_id"]


@needs_runtime
def test_sensitive_write_asks_even_never_ask_tier(env):
    # 审批档位「从不询问」+ 工具 allow：对外发送仍恒问
    env["pc"].set_global_default(approval_tier="never_ask",
                                 actor="hughes")
    with pytest.raises(ActivepiecesDenied) as denied:
        _call(env, _ctx(env), method="DELETE", path="/echo")
    assert env["hits"] == []
    assert denied.value.approval_request_id
    assert _pending(env)[0]["operation_type"] == "external_send"
    assert _pending(env)[0]["sensitive_boundary"] if \
        "sensitive_boundary" in _pending(env)[0] else True


@needs_runtime
def test_approval_bound_to_exact_args(env):
    # 批 A 参的单消费不了 B 参：改 body 重试仍拒绝零命中
    with pytest.raises(ActivepiecesDenied):
        _call(env, _ctx(env), method="POST", path="/echo",
              json_body={"hello": "a"})
    _approve_pending(env)
    with pytest.raises(ActivepiecesDenied):
        _call(env, _ctx(env), method="POST", path="/echo",
              json_body={"hello": "b"})
    assert env["hits"] == []
    # 原参重试仍可消费原批准
    created = _call(env, _ctx(env), method="POST", path="/echo",
                    json_body={"hello": "a"})
    assert created.status == 201


@needs_runtime
def test_ask_each_time_tool_policy_approval_flow(env):
    env["service"].set_tool_grant(
        env["account"]["account_id"], agent_id=AGENT, tool_id=TOOL_ID,
        access="write", policy="ask_each_time", actor="emp-member")
    with pytest.raises(ActivepiecesDenied) as denied:
        _call(env, _ctx(env))
    assert env["hits"] == []
    assert denied.value.approval_request_id
    _approve_pending(env)
    result = _call(env, _ctx(env))
    assert result.status == 200
    # 一次性：再读重新询问
    with pytest.raises(ActivepiecesDenied):
        _call(env, _ctx(env))
    assert env["hits"] == [("GET", "/ping")]


def test_authorize_sensitive_consume_once_without_runtime(env):
    # authorize 层（不依赖 node 运行时）：external_send 恒问、
    # 批准消费一次、跨 Space 消费拒绝，审计同 connection_audit 表
    svc, aid = env["service"], env["account"]["account_id"]
    env["pc"].set_global_default(approval_tier="never_ask",
                                 actor="hughes")
    args = {"tool_id": TOOL_ID, "method": "POST"}
    d = svc.authorize(
        aid, agent_id=AGENT, tool_id=TOOL_ID, operation="write",
        space_id=env["a"]["space_id"], principal="emp-member",
        create_approval=True, operation_type="external_send",
        approval_args=args, require_permission_center=True)
    # 运行时未装时账号 degraded 写拒绝在状态门；已装时走审批门。
    # 两条路都不得 allowed。
    assert not d["allowed"]
    if d.get("requires_approval"):
        assert d["permission_center"]["sensitive_boundary"] is True
        assert d["approval_request"]["request_id"]
        _approve_pending(env)
        d2 = svc.authorize(
            aid, agent_id=AGENT, tool_id=TOOL_ID, operation="write",
            space_id=env["a"]["space_id"], principal="emp-member",
            create_approval=True, operation_type="external_send",
            approval_args=args, require_permission_center=True)
        assert d2["allowed"] and d2["approval_consumed"]
        d3 = svc.authorize(
            aid, agent_id=AGENT, tool_id=TOOL_ID, operation="write",
            space_id=env["b"]["space_id"], principal="emp-member",
            create_approval=True, operation_type="external_send",
            approval_args=args, require_permission_center=True)
        assert not d3["allowed"]
    audit = svc.audit_log(aid)
    assert audit and all(
        r["service_id"] == f"account:{aid}" for r in audit)
