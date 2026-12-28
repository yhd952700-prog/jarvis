"""电脑画面真接通：终端审批门控 / 画面 SSE 流 / 接管阻断 delegate+resident。

真执行用 sys.executable argv（无 shell）；审批用内存 workflow store
替身走同一 create/get 接口，批准状态由测试翻转（模拟既有待批面决定）。
"""
from __future__ import annotations

import asyncio
import pathlib
import sys

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

ROOT = pathlib.Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-workbench" / "index.html").read_text(encoding="utf-8")
from _ui2_adapter import adapter_text as _adapter_text
ADAPTER = _adapter_text()  # index 内嵌段（F-02 旧 fork 已删）
PNG_1PX = bytes.fromhex(
    "89504e470d0a1a0a0000000d4948445200000001000000010806000000"
    "1f15c4890000000a49444154789c6360000000020001e221bc33000000"
    "0049454e44ae426082")


class MemoryApprovalStore:
    def __init__(self):
        self.rows = {}
        self._n = 0

    def create_approval(self, **kw):
        self._n += 1
        aid = f"ap_test{self._n}"
        import time as _time

        self.rows[aid] = {"approval_id": aid, "status": "pending",
                          "kind": kw.get("kind"), "ref_id": kw.get("ref_id"),
                          "space_id": kw.get("space_id", ""),
                          "expires_at": _time.time()
                          + (kw.get("timeout_seconds") or 1800)}
        return dict(self.rows[aid])

    def get_approval(self, approval_id):
        row = self.rows.get(str(approval_id))
        return dict(row) if row else None

    def decide(self, approval_id, status):
        self.rows[str(approval_id)]["status"] = status


def _client(tmp_path, *, terminal_enabled=True, real_frame=False):
    from src.computer.backends.fake import FakeComputerBackend
    from src.ai.desktop_control.service import DesktopSessionService
    from src.computer.terminal import BotTerminalService
    from src.gateway.ai_management import GoalViewer
    from src.gateway.desktop_control import build_router

    if real_frame:
        class RealImageDesktopBackend(FakeComputerBackend):
            is_real_backend = True
            def screenshot(self):
                return PNG_1PX
        desktop = RealImageDesktopBackend()
    else:
        desktop = FakeComputerBackend()
    from src.computer.lease import ComputerLeaseRegistry

    registry = ComputerLeaseRegistry(str(tmp_path / "leases.db"))
    registry.set_space_desktop_enabled("space-test", True,
                                       company_id="co-test")
    svc = DesktopSessionService(
        whitelist_check=lambda bot, tool: True,
        backend_factory=lambda: (desktop, FakeComputerBackend()),
        lock_root=tmp_path, computer_registry=registry)
    store = MemoryApprovalStore()
    term = BotTerminalService(
        workflow_store=store, enabled=lambda: terminal_enabled,
        workspace_root=str(tmp_path / 'term-ws'),
        space_resolver=lambda bot: 'space-test')
    owner = GoalViewer(principal="root", subtree=("root",), is_root=True)
    app = FastAPI()
    app.include_router(build_router(viewer_dependency=lambda: owner,
                                    service=svc, terminal_service=term))
    return TestClient(app), store


def _start_terminal(c, bot="bot-1"):
    r = c.post(f"/v1/desktop-control/bots/{bot}/terminal/sessions", json={})
    assert r.status_code == 201, r.text
    return r.json()["session"]["session_id"]


def test_terminal_flag_default_off_honest(tmp_path, monkeypatch):
    monkeypatch.delenv("JARVIS_BOT_TERMINAL_ENABLED", raising=False)
    from src.computer.terminal import terminal_enabled

    assert terminal_enabled() is False
    c, _ = _client(tmp_path, terminal_enabled=False)
    body = c.get("/v1/desktop-control/bots/bot-1/computer").json()
    assert body["terminal"]["connected"] is False
    assert "未接通" in body["terminal"]["reason"]
    assert body["terminal"]["approval_required"] is True
    r = c.post("/v1/desktop-control/bots/bot-1/terminal/sessions", json={})
    assert r.status_code == 409
    assert r.json()["detail"]["code"] == "terminal_disabled"


def test_terminal_command_requires_approval_then_executes_once(tmp_path):
    c, store = _client(tmp_path)
    sid = _start_terminal(c)
    cmd = f"{sys.executable} -c \"print('hello-term')\""
    r = c.post(f"/v1/desktop-control/bots/bot-1/terminal/sessions/{sid}/commands",
               json={"command": cmd})
    assert r.status_code == 200, r.text
    pending = r.json()
    assert pending["status"] == "pending_approval"  # 未批不执行
    aid = pending["approval_id"]
    # 未批准凭 id 执行 -> 403
    r = c.post(f"/v1/desktop-control/bots/bot-1/terminal/sessions/{sid}/commands",
               json={"command": cmd, "approval_id": aid})
    assert r.status_code == 403
    # 批准后执行一次，真输出
    store.decide(aid, "approved")
    r = c.post(f"/v1/desktop-control/bots/bot-1/terminal/sessions/{sid}/commands",
               json={"command": cmd, "approval_id": aid})
    assert r.status_code == 200, r.text
    done = r.json()
    assert done["status"] == "executed" and done["exit_code"] == 0
    assert "hello-term" in done["stdout"]["text"]
    # 同一批准不可重放
    r = c.post(f"/v1/desktop-control/bots/bot-1/terminal/sessions/{sid}/commands",
               json={"command": cmd, "approval_id": aid})
    assert r.status_code == 403
    # 历史审计在会话内
    sess = c.get(f"/v1/desktop-control/bots/bot-1/terminal/sessions/{sid}").json()["session"]
    assert len(sess["history"]) == 1


def test_terminal_approval_bound_to_exact_command_and_bot(tmp_path):
    c, store = _client(tmp_path)
    sid = _start_terminal(c)
    cmd = f"{sys.executable} -c \"print(1)\""
    aid = c.post(f"/v1/desktop-control/bots/bot-1/terminal/sessions/{sid}/commands",
                 json={"command": cmd}).json()["approval_id"]
    store.decide(aid, "approved")
    # 换命令用同一批准 -> 403
    r = c.post(f"/v1/desktop-control/bots/bot-1/terminal/sessions/{sid}/commands",
               json={"command": f"{sys.executable} -c \"print(2)\"",
                     "approval_id": aid})
    assert r.status_code == 403
    # 别的 bot 拿会话 id -> 404 隔离
    r = c.get(f"/v1/desktop-control/bots/bot-2/terminal/sessions/{sid}")
    assert r.status_code == 404
    # 拒绝的批准不执行
    aid2 = c.post(f"/v1/desktop-control/bots/bot-1/terminal/sessions/{sid}/commands",
                  json={"command": cmd}).json()["approval_id"]
    store.decide(aid2, "rejected")
    r = c.post(f"/v1/desktop-control/bots/bot-1/terminal/sessions/{sid}/commands",
               json={"command": cmd, "approval_id": aid2})
    assert r.status_code == 403


def test_terminal_timeout_and_output_cap(tmp_path):
    c, store = _client(tmp_path)
    sid = _start_terminal(c)

    def run_approved(cmd, **kw):
        aid = c.post(
            f"/v1/desktop-control/bots/bot-1/terminal/sessions/{sid}/commands",
            json={"command": cmd, **kw}).json()["approval_id"]
        store.decide(aid, "approved")
        return c.post(
            f"/v1/desktop-control/bots/bot-1/terminal/sessions/{sid}/commands",
            json={"command": cmd, "approval_id": aid, **kw}).json()

    slow = run_approved(
        f"{sys.executable} -c \"import time;time.sleep(5)\"",
        timeout_seconds=1)
    assert slow["timed_out"] is True and slow["exit_code"] is None
    assert slow["timeout_seconds"] == 1
    big = run_approved(
        f"{sys.executable} -c \"print('x'*200000)\"")
    assert big["stdout"]["truncated"] is True
    assert len(big["stdout"]["text"]) <= 65536
    # 超时钳制上限 30
    clamped = c.post(
        f"/v1/desktop-control/bots/bot-1/terminal/sessions/{sid}/commands",
        json={"command": "echo hi", "timeout_seconds": 9999}).json()
    assert clamped["timeout_seconds"] == 30


def test_screen_stream_honest_409_and_real_frames(tmp_path):
    c, _ = _client(tmp_path)
    sid = c.post("/v1/desktop-control/sessions",
                 json={"bot_key": "bot-1", "space_id": "space-test",
                       "company_id": "co-test"}).json()["session"]["session_id"]
    r = c.get(f"/v1/desktop-control/sessions/{sid}/screen/stream",
              params={"max_frames": 2, "interval_ms": 200})
    assert r.status_code == 409  # Linux/fake 不造假画面流
    assert r.json()["detail"]["code"] == "screen_unavailable"
    r = c.get("/v1/desktop-control/bots/bot-1/browser/screen/stream",
              params={"max_frames": 1})
    assert r.status_code == 409

    c2, _ = _client(tmp_path / "b", real_frame=True)
    sid2 = c2.post("/v1/desktop-control/sessions",
                   json={"bot_key": "bot-1", "space_id": "space-test",
                       "company_id": "co-test"}).json()["session"]["session_id"]
    r = c2.get(f"/v1/desktop-control/sessions/{sid2}/screen/stream",
               params={"max_frames": 2, "interval_ms": 200})
    assert r.status_code == 200, r.text
    assert r.headers["content-type"].startswith("text/event-stream")
    assert r.text.count("event: frame") == 2
    assert '"media_type": "image/png"' in r.text


@pytest.fixture()
def ops_store(tmp_path):
    from src.ai import ops_console as ops

    store = ops.OpsStateStore(tmp_path / "ops.json")
    ops.set_ops_store(store)
    yield store
    ops.set_ops_store(None)


def test_takeover_blocks_delegate_and_release_restores(ops_store):
    from src.ai import ops_console as ops
    from src.ai.takeover_gate import DispatchBlockedError
    from src.gateway.a2b import delegate_subtask

    ops.takeover_bot("bot-to", actor="owner", store=ops_store)
    with pytest.raises(DispatchBlockedError) as ei:
        delegate_subtask(from_bot="bot-from", to_bot="bot-to", title="活",
                         submitted_by="root", owner="root")
    assert ei.value.status_code == 423
    assert ei.value.block["code"] == "bot_dispatch_blocked"
    ops.release_bot("bot-to", actor="owner", store=ops_store)
    # 释放后不再因接管被拦（后续协作判定可能拒，但不是 423 接管阻断）
    try:
        delegate_subtask(from_bot="bot-from", to_bot="bot-to", title="活",
                         submitted_by="root", owner="root")
    except DispatchBlockedError:
        pytest.fail("释放接管后 delegate 仍被接管阻断")
    except Exception:
        pass  # 协作名单等其它判定与本测试无关


def test_takeover_blocks_team_delegate(ops_store):
    from src.ai import ops_console as ops
    from src.ai.takeover_gate import DispatchBlockedError
    from src.ai.team_service import TeamService

    ops.takeover_bot("coder", actor="owner", store=ops_store)
    svc = TeamService.__new__(TeamService)
    with pytest.raises(DispatchBlockedError):
        svc.dispatch("root", "coder", "写代码")
    ops.release_bot("coder", actor="owner", store=ops_store)


def test_takeover_defers_resident_pump_and_release_restores(ops_store):
    from src.ai import ops_console as ops
    from src.ai.resident_pump import ResidentPump

    ran = []

    class Queue:
        def status(self):
            return {}

    pump = ResidentPump("bot-r", queue=Queue(),
                        executor=lambda item, route: ran.append(item["id"]) or
                        {"status": "completed"})
    item = {"id": "i1", "goal_id": "g1"}
    ops.takeover_bot("bot-r", actor="owner", store=ops_store)
    assert pump.status()["dispatch_blocked"] is True
    assert asyncio.run(pump._run_item(item)) == "deferred"
    assert ran == []  # 接管期间不执行
    ops.release_bot("bot-r", actor="owner", store=ops_store)
    assert pump.status()["dispatch_blocked"] is False
    assert asyncio.run(pump._run_item(item)) == "completed"
    assert ran == ["i1"]


def test_frontend_terminal_and_stream_contract():
    for path in ("/terminal", "/terminal/sessions", "/commands",
                 "/screen/stream", "/browser/screen/stream"):
        assert path in ADAPTER, path
    for name in ("terminalState", "terminalStart", "terminalCommand",
                 "terminalClose", "desktopScreenStreamPath",
                 "browserScreenStreamPath"):
        assert f"{name}: {name}" in ADAPTER, name
    # 段界定到 botconsole 本 script:其后 B/C 组尾段脚本含推送 SW
    # 注册 URL(/v1/push/sw.js,单接缝唯一例外),不属本段
    g1 = INDEX.split('id="botconsole-g1-js"', 1)[1].split('</script>', 1)[0]
    # ci-i: approval copy lives in the terminal/computer islands
    # bundle; takeover 423 copy in host author code.
    assert "每命令须逐条审批" in INDEX
    assert "delegate 派活返回 423" in INDEX
    assert "/v1/" not in g1 and "/api/v2/" not in g1
