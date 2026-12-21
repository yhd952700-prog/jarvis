"""AUDIT1 B1/B2/I2/I3 回归：审批重放、WS 未鉴权、节流/轮换竞态。

每条都对应审计里「旧实现会失败」的具体场景：
- B1 一次批准永久可重放、非 shell 批准可借道执行；
- B2 状态 WS 无令牌/无 Origin、订阅队列无界、新连接广播 snapshot；
- I2 登录节流先查后记、并发绕过 5 次上限；
- I3 refresh 先校验后吊销、并发复用旧 refresh。
"""
from __future__ import annotations

import threading
import time
from types import SimpleNamespace

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect


# ---------------------------------------------------------------------------
# B1 危险 shell 审批：原子消费 + 绑定 + 批准后过期
# ---------------------------------------------------------------------------

def _shell_store(tmp_path, monkeypatch):
    from src.workflow import store as store_module
    from src.workflow.store import WorkflowStore

    store = WorkflowStore(str(tmp_path / "workflow.sqlite3"))
    monkeypatch.setattr(store_module, "get_workflow_store", lambda: store)
    return store


def _approved_shell(tmp_path, monkeypatch, *, operation="shell.dangerous",
                    def_id=None, submitted_by="owner1", owner="owner1"):
    from src.gateway import automation
    from src.gateway.decision_approval import SHELL_DEF_ID, create_decision_approval

    store = _shell_store(tmp_path, monkeypatch)
    created = create_decision_approval(
        title="危险命令待确认：echo hi",
        operation=operation,
        reason="test",
        submitted_by=submitted_by,
        owner_account_id=owner,
        def_id=def_id or SHELL_DEF_ID,
        timeout_seconds=1800,
        extra_inputs={"command": "echo hi", "space_id": "space-test"},
    )
    store.decide_approval(
        created["approval_id"], decision="approved", decided_by=owner
    )
    ran = []
    monkeypatch.setattr(automation, "_is_owner", lambda principal: True)
    monkeypatch.setattr(automation, "is_shell_enabled", lambda: True)
    monkeypatch.setattr(
        automation,
        "_run_shell_command",
        lambda command, **kw: ran.append(command) or {
            "stdout": "hi", "stderr": "", "returncode": 0, "duration_ms": 1.0,
        },
    )
    return store, created["approval_id"], ran


def test_b1_approved_shell_executes_exactly_once(tmp_path, monkeypatch):
    from src.gateway import automation

    store, approval_id, ran = _approved_shell(tmp_path, monkeypatch)
    out = automation.automation_shell_execute_approved(approval_id, "owner1")
    assert out["status"] == "executed"
    assert ran == ["echo hi"]
    assert store.get_approval(approval_id)["status"] == "executed"

    # 重放：同一批准第二次执行必须 409，命令不再跑。
    with pytest.raises(HTTPException) as exc:
        automation.automation_shell_execute_approved(approval_id, "owner1")
    assert exc.value.status_code == 409
    assert ran == ["echo hi"]


def test_b1_non_shell_approval_cannot_be_borrowed(tmp_path, monkeypatch):
    from src.gateway import automation

    # team.decision 类批准即使 run inputs 里塞了 command 也不能借道，
    # 且不消费（原批准状态保持 approved）。
    store, approval_id, ran = _approved_shell(
        tmp_path, monkeypatch,
        operation="team.decision", def_id="jarvis-team-decision",
    )
    with pytest.raises(HTTPException) as exc:
        automation.automation_shell_execute_approved(approval_id, "owner1")
    assert exc.value.status_code == 403
    assert ran == []
    assert store.get_approval(approval_id)["status"] == "approved"


def test_b1_other_owners_approval_cannot_be_borrowed(tmp_path, monkeypatch):
    from src.gateway import automation

    store, approval_id, ran = _approved_shell(
        tmp_path, monkeypatch, submitted_by="someone-else", owner="someone-else",
    )
    with pytest.raises(HTTPException) as exc:
        automation.automation_shell_execute_approved(approval_id, "owner1")
    assert exc.value.status_code == 403
    assert ran == []
    assert store.get_approval(approval_id)["status"] == "approved"


def test_b1_stale_approval_expires(tmp_path, monkeypatch):
    from src.gateway import automation
    from src.gateway.decision_approval import SHELL_APPROVED_EXECUTE_TTL_SECONDS

    store, approval_id, ran = _approved_shell(tmp_path, monkeypatch)
    # 把批准时刻拨回执行窗口之外（模拟批准后拖太久才执行）。
    stale = time.time() - SHELL_APPROVED_EXECUTE_TTL_SECONDS - 60
    with store._tx() as conn:
        conn.execute(
            "UPDATE workflow_approvals SET decided_at=? WHERE approval_id=?",
            (stale, approval_id),
        )
    with pytest.raises(HTTPException) as exc:
        automation.automation_shell_execute_approved(approval_id, "owner1")
    assert exc.value.status_code == 409
    assert ran == []


def test_b1_consume_approval_cas_concurrent(tmp_path, monkeypatch):
    store, approval_id, _ran = _approved_shell(tmp_path, monkeypatch)
    from src.gateway.decision_approval import SHELL_DEF_ID

    results = []

    def consume():
        results.append(store.consume_approval(
            approval_id,
            operation="shell.dangerous",
            def_id=SHELL_DEF_ID,
            owner_account_id="owner1",
            submitted_by="owner1",
            decided_after=time.time() - 600,
        ))

    threads = [threading.Thread(target=consume) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert results.count(True) == 1
    assert results.count(False) == 7


# ---------------------------------------------------------------------------
# B2 状态 WS：令牌 + Origin + 有界队列 + snapshot 不广播
# ---------------------------------------------------------------------------

def test_b2_push_hub_queue_is_bounded_and_keeps_latest():
    from src.gateway.a2a import PushHub

    from src.kernels.event import EventBus
    hub = PushHub(maxsize=3, bus=EventBus())
    q = hub.subscribe()
    for i in range(10):
        hub.publish("overview.updated", {"seq": i})
    assert q.qsize() == 3
    drained = [q.get_nowait()["data"]["seq"] for _ in range(3)]
    assert drained == [7, 8, 9]  # 丢旧保新


def _ws_client(monkeypatch):
    from src.gateway import a2a, policy

    def fake_validate(x_jarvis, x_liuhao, authorization, **_kw):
        token = None
        for value in (x_jarvis, x_liuhao, authorization):
            if isinstance(value, str) and value.lower().startswith("bearer "):
                token = value.split(" ", 1)[1].strip()
                break
        if token != "good-token":
            raise HTTPException(status_code=401, detail="bad token")
        return SimpleNamespace(sub="owner1", metadata={"kind": "human"})

    monkeypatch.setattr(policy, "require_bearer_payload", fake_validate)
    app = FastAPI()
    app.include_router(a2a.router)
    return TestClient(app, raise_server_exceptions=False)


def test_b2_ws_without_token_is_refused(monkeypatch):
    client = _ws_client(monkeypatch)
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/v1/a2a/ws/status"):
            pass


def test_b2_ws_cross_origin_is_refused_even_with_token(monkeypatch):
    client = _ws_client(monkeypatch)
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect(
            "/v1/a2a/ws/status",
            headers={
                "Authorization": "Bearer good-token",
                "Origin": "https://evil.example.com",
            },
        ):
            pass


def test_b2_ws_with_token_connects_and_gets_snapshot(monkeypatch):
    client = _ws_client(monkeypatch)
    with client.websocket_connect(
        "/v1/a2a/ws/status",
        headers={"Authorization": "Bearer good-token"},
    ) as ws:
        first = ws.receive_json()
        assert first["type"] in ("overview.snapshot", "team.snapshot")


def test_b2_ws_query_token_for_browser(monkeypatch):
    client = _ws_client(monkeypatch)
    with client.websocket_connect(
        "/v1/a2a/ws/status?token=good-token",
        headers={"Origin": "http://testserver"},
    ) as ws:
        first = ws.receive_json()
        assert first["type"] in ("overview.snapshot", "team.snapshot")


def test_b2_new_connection_snapshot_not_broadcast(monkeypatch):
    from src.gateway import a2a

    # 清掉总线旧快照后连两个连接：第二个连接的入场不应给第一个推
    # 空 snapshot（旧实现 push_overview/push_team 向全体广播）。
    from src.kernels.event import EventBus
    monkeypatch.setattr(a2a, "_HUB", a2a.PushHub(bus=EventBus()))
    client = _ws_client(monkeypatch)
    headers = {"Authorization": "Bearer good-token"}
    with client.websocket_connect("/v1/a2a/ws/status", headers=headers) as ws1:
        assert ws1.receive_json()["type"] == "overview.snapshot"
        assert ws1.receive_json()["type"] == "team.snapshot"
        with client.websocket_connect("/v1/a2a/ws/status", headers=headers) as ws2:
            assert ws2.receive_json()["type"] == "overview.snapshot"
            assert ws2.receive_json()["type"] == "team.snapshot"
            # ws1 不应收到 ws2 入场的广播：发 ping，下一条应是 pong。
            ws1.send_json({"ping": True})
            # 服务端在事件后才读 ping；先推一条真实事件触发回路。
            a2a.push_overview({"tasks": {"n": 1}}, snapshot=False)
            seen = [ws1.receive_json() for _ in range(2)]
            assert [m.get("type") for m in seen] == ["overview.updated", None]
            assert seen[1].get("pong") is True


# ---------------------------------------------------------------------------
# I2 登录节流：原子预留
# ---------------------------------------------------------------------------

@pytest.fixture()
def throttle_env(tmp_path, monkeypatch):
    from src.gateway import auth

    monkeypatch.setenv(
        "JARVIS_LOGIN_THROTTLE_DB", str(tmp_path / "login_throttle.sqlite3")
    )
    auth.reset_throttle()
    yield auth
    auth.reset_throttle()


def test_i2_concurrent_attempts_cannot_bypass_limit(throttle_env):
    auth = throttle_env
    outcomes = []

    def attempt():
        try:
            auth._reserve_login_attempt([("victim", auth.MAX_FAILURES)])
            outcomes.append("reserved")
        except auth.AuthError as exc:
            outcomes.append(exc.status_code)

    threads = [threading.Thread(target=attempt) for _ in range(20)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert outcomes.count("reserved") == auth.MAX_FAILURES
    assert outcomes.count(429) == 20 - auth.MAX_FAILURES


def test_i2_dual_key_reservation_is_all_or_nothing(throttle_env):
    auth = throttle_env
    # IP 键上限 1：第一单占满，第二单（换账号同 IP）被拒，
    # 且被拒那单的账号键不被计数（整单原子）。
    auth._reserve_login_attempt([("a.one", 5), ("ip:1.2.3.4", 1)])
    with pytest.raises(auth.AuthError):
        auth._reserve_login_attempt([("b.two", 5), ("ip:1.2.3.4", 1)])
    assert auth.throttle_failure_count("b.two") == 0
    assert auth.throttle_failure_count("a.one") == 1


def test_i2_release_reservation_frees_ip_slot(throttle_env):
    auth = throttle_env
    reserved = auth._reserve_login_attempt([("ip:5.6.7.8", 1)])
    auth._release_reservation("ip:5.6.7.8", reserved["ip:5.6.7.8"])
    # 释放后同一 IP 还能再预留（成功登录不占名额）。
    auth._reserve_login_attempt([("ip:5.6.7.8", 1)])


# ---------------------------------------------------------------------------
# I3 refresh 轮换：原子吊销 CAS
# ---------------------------------------------------------------------------

def test_i3_revocation_add_if_absent_only_first_wins(tmp_path):
    from src.security.jwt_handler import RevocationStore

    store = RevocationStore(str(tmp_path / "revoked.sqlite3"))
    assert store.add_if_absent("jti-1", kind="refresh") is True
    assert store.add_if_absent("jti-1", kind="refresh") is False
    assert store.contains("jti-1", "refresh") is True


def test_i3_concurrent_refresh_reuse_only_one_wins(tmp_path, monkeypatch):
    monkeypatch.setenv(
        "JARVIS_JWT_REVOCATION_DB", str(tmp_path / "revoked.sqlite3")
    )
    from src.security.jwt_handler import JWTHandler

    handler = JWTHandler(algorithm="HS256", secret_key="audit1-test-secret-key-0123456789")
    pair = handler.create_token_pair(
        subject="owner1", metadata={"kind": "human", "client": "web"}
    )
    refresh = pair["refresh_token"]

    outcomes = []

    def rotate():
        try:
            handler.refresh_access_token(refresh, rotate=True)
            outcomes.append("ok")
        except Exception:
            outcomes.append("rejected")

    threads = [threading.Thread(target=rotate) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert outcomes.count("ok") == 1
    assert outcomes.count("rejected") == 7

    # 顺序复用同样拒绝。
    with pytest.raises(Exception):
        handler.refresh_access_token(refresh, rotate=True)
