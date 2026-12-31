"""聊天面 vault 两单 claim 原子收口回归（vault-chat-atomic）。

真过闸后注入竞态（被锁/保险库批准被别处消费/过期/迁 Space/
多条目部分失败）release 恢复工具批准，不烧单不丢单、重试复用
同单；崩溃遗留 claim 租约过期对账恢复；在途重复提交复用同单
不刷卡；finalize 后工具失败 at-most-once 不自动重跑。审批/
保险库/工具分发均为真实实现（临时库），明文不入响应/审计/日志。
"""

from __future__ import annotations

import json
import logging
import sqlite3
import uuid
from datetime import datetime, timedelta, timezone

import pytest

from src.ai import vault_runtime
from src.ai.jarvis import JarvisAssistant
from src.ai.tool_registry import Tool, ToolRegistry
from src.gateway import vault
from src.permission_center import runtime_gate
from src.permission_center.service import PermissionCenterService
from src.permission_center.store import PermissionCenterStore
from src.security.secret_store import LocalEncryptedSecretStore

SECRET = "Chat-Atomic-Secret-9x7!"
SECRET_B = "Chat-Atomic-Secret-B-4q2!"


@pytest.fixture()
def env(tmp_path, monkeypatch):
    store = LocalEncryptedSecretStore(str(tmp_path / "secrets"))
    monkeypatch.setattr(vault, "_get_store", lambda: store)
    svc = PermissionCenterService(
        store=PermissionCenterStore(str(tmp_path / "perm.db")),
        agent_exists=lambda agent_id: agent_id in ("bot1", "bot2", "jarvis"))
    monkeypatch.setattr(vault, "_approval_service", lambda: svc)
    monkeypatch.setattr(runtime_gate, "get_gate_service", lambda: svc)
    spaces = {"bot1": "space-a", "bot2": "space-a"}
    monkeypatch.setattr(
        vault, "_agent_space_id", lambda agent_id: spaces.get(agent_id, ""))
    monkeypatch.delenv("JARVIS_VAULT_RUNTIME_USE", raising=False)
    monkeypatch.delenv("JARVIS_PERMISSION_RUNTIME_GATE", raising=False)
    audits = []
    monkeypatch.setattr(
        vault, "_audit",
        lambda action, *, principal_id, details: audits.append(
            {"action": action, "principal_id": principal_id,
             "details": details}))
    entries = {}
    for label, secret in (("供应商后台", SECRET), ("物流后台", SECRET_B)):
        entry_id = uuid.uuid4().hex
        entry = {"id": entry_id, "type": "login", "label": label,
                 "fields": {"username": "kingye", "password": secret},
                 "created_at": vault._now_iso(),
                 "updated_at": vault._now_iso()}
        store.set(vault._store_key(entry_id),
                  json.dumps(entry, ensure_ascii=False))
        entries[label] = entry_id
    return {"store": store, "svc": svc, "spaces": spaces,
            "audits": audits, "tmp": tmp_path,
            "entry": entries["供应商后台"], "entry_b": entries["物流后台"]}


def _assistant(captured, agent_id="bot1", space_id="space-a", fail=False):
    def echo_tool(**kwargs):
        captured.update(kwargs)
        captured["calls"] = captured.get("calls", 0) + 1
        if fail:
            raise RuntimeError("tool blew up")
        return {"echo": kwargs.get("password")}

    registry = ToolRegistry()
    tool = Tool(
        tool_id="jarvis.system.status", name="system_status",
        version="1.0.0", description="test", capability="system.status",
        schema={"type": "object", "properties": {}},
        fn=echo_tool, risk="LOW")
    registry.register(tool)
    registry.validate(tool.tool_id)
    registry.approve(tool.tool_id)
    registry.activate(tool.tool_id)
    assistant = JarvisAssistant.__new__(JarvisAssistant)
    assistant._tool_list = [tool]
    assistant.tools = registry
    assistant.allowed_tools = None
    assistant.audit_principal = "alice"
    assistant.last_turn_correlation_id = "corr-1"
    assistant.agent_id = agent_id
    assistant.bot_row = {"id": agent_id, "space_id": space_id}
    assistant.principal = "workbench-" + agent_id
    return assistant


def _args(env, *entry_ids):
    refs = [{"entry_id": e, "field": "password", "inject_as": "password"}
            for e in (entry_ids or (env["entry"],))]
    if len(refs) > 1:
        refs[1]["inject_as"] = "password_b"
    return {"operation_type": "payment",
            "vault_ref": refs if len(refs) > 1 else refs[0]}


def _decide(env, request_id, approve=True):
    return env["svc"].decide_approval_request(
        request_id, approve=approve, decided_by="hughes")


def _approve_both(env, captured=None):
    """走真实暂停流批准两单，返回 (vault_id, tool_id)。"""
    captured = captured if captured is not None else {}
    out = _assistant(captured)._execute_tool("system_status", _args(env))
    assert out["status"] == "awaiting_approval"
    vault_id = out["approval_request_id"]
    _decide(env, vault_id)
    out2 = _assistant(captured)._execute_tool("system_status", _args(env))
    assert out2["status"] == "awaiting_approval"
    tool_id = out2["approval_request_id"]
    _decide(env, tool_id)
    assert captured == {}
    return vault_id, tool_id


def _request(env, request_id):
    rows = env["svc"].list_approval_requests(agent_id="bot1")
    return next(r for r in rows if r["request_id"] == request_id)


def _pending(env):
    return env["svc"].list_approval_requests(
        agent_id="bot1", status="pending")


def _race_after_preflight(monkeypatch, mutate):
    """预检通过后、claim 注入前注入竞态（只触发一次）。"""
    original = vault_runtime.preflight_vault_execution
    fired = {"done": False}

    def wrapper(*a, **kw):
        result = original(*a, **kw)
        if result is None and not fired["done"]:
            fired["done"] = True
            mutate()
        return result

    monkeypatch.setattr(
        vault_runtime, "preflight_vault_execution", wrapper)


def test_race_locked_after_gate_releases_tool_approval(env, monkeypatch,
                                                       caplog):
    vault_id, tool_id = _approve_both(env)
    _race_after_preflight(
        monkeypatch, lambda: env["store"].set("vault/lock", "1"))
    captured = {}
    with caplog.at_level(logging.DEBUG):
        out = _assistant(captured)._execute_tool(
            "system_status", _args(env))
    assert out["status"] == "forbidden" and out["code"] == "vault_locked"
    assert out["tool_approval_released"] is True
    assert out["tool_approval_request_id"] == tool_id
    assert captured == {}
    # 两单批准都恢复未消费，不建新卡
    assert _request(env, tool_id)["consumed_at"] is None
    assert _request(env, vault_id)["consumed_at"] is None
    assert _pending(env) == []
    assert SECRET not in json.dumps(out) and SECRET not in caplog.text
    # 解锁后重试复用同一两单执行一次
    env["store"].delete("vault/lock")
    out2 = _assistant(captured)._execute_tool("system_status", _args(env))
    assert out2 == {"echo": "••••••••"}
    assert captured["password"] == SECRET and captured["calls"] == 1
    assert _request(env, tool_id)["consumed_at"] is not None
    assert _request(env, vault_id)["consumed_at"] is not None
    assert _pending(env) == []
    assert SECRET not in json.dumps(env["audits"])
    assert SECRET not in json.dumps(env["svc"].list_audit(limit=200))


def test_race_vault_approval_consumed_elsewhere_keeps_tool(env,
                                                           monkeypatch):
    vault_id, tool_id = _approve_both(env)

    def consume_elsewhere():
        consumed = env["svc"].consume_approved_request(
            "bot1", vault.USE_CATEGORY, vault.USE_ACTION,
            vault.USE_OPERATION,
            resource=vault._resource_of(env["entry"]),
            space_id="space-a")
        assert consumed["request_id"] == vault_id

    _race_after_preflight(monkeypatch, consume_elsewhere)
    captured = {}
    out = _assistant(captured)._execute_tool("system_status", _args(env))
    assert out["status"] == "awaiting_approval"
    assert out["tool_approval_released"] is True
    assert captured == {}
    # 工具批准恢复；只新建一张保险库单
    assert _request(env, tool_id)["consumed_at"] is None
    pending = _pending(env)
    assert len(pending) == 1 and pending[0].get("resource")
    _decide(env, pending[0]["request_id"])
    out2 = _assistant(captured)._execute_tool("system_status", _args(env))
    assert out2 == {"echo": "••••••••"} and captured["calls"] == 1
    assert _request(env, tool_id)["consumed_at"] is not None


def test_race_space_moved_after_preflight_releases_both(env, monkeypatch):
    vault_id, tool_id = _approve_both(env)
    _race_after_preflight(
        monkeypatch, lambda: env["spaces"].__setitem__("bot1", "space-b"))
    captured = {}
    out = _assistant(captured)._execute_tool("system_status", _args(env))
    assert out["code"] == "vault_space_moved"
    assert captured == {}
    assert _request(env, tool_id)["consumed_at"] is None
    assert _request(env, vault_id)["consumed_at"] is None
    assert _pending(env) == []
    # 迁回后同一两单复用执行
    env["spaces"]["bot1"] = "space-a"
    out2 = _assistant(captured)._execute_tool("system_status", _args(env))
    assert out2 == {"echo": "••••••••"} and captured["calls"] == 1


def test_space_moved_before_call_no_burn_no_new_single(env):
    vault_id, tool_id = _approve_both(env)
    env["spaces"]["bot1"] = "space-b"
    captured = {}
    out = _assistant(captured)._execute_tool("system_status", _args(env))
    assert out["status"] == "awaiting_approval"
    assert out["code"] == "vault_space_moved"
    assert captured == {}
    assert _request(env, tool_id)["consumed_at"] is None
    assert _request(env, vault_id)["consumed_at"] is None
    assert _pending(env) == []
    # 新 Space 会话重试：只建新 Space 保险库单，工具批准复用
    out2 = _assistant(captured, space_id="space-b")._execute_tool(
        "system_status", _args(env))
    assert out2["status"] == "awaiting_approval"
    assert out2["tool_approval_status"] == "allow"
    pending = _pending(env)
    assert len(pending) == 1 and pending[0]["space_id"] == "space-b"
    _decide(env, pending[0]["request_id"])
    out3 = _assistant(captured, space_id="space-b")._execute_tool(
        "system_status", _args(env))
    assert out3 == {"echo": "••••••••"} and captured["calls"] == 1
    assert _request(env, tool_id)["consumed_at"] is not None


def test_tool_approval_expires_between_peek_and_claim(env, monkeypatch):
    vault_id, tool_id = _approve_both(env)

    def expire_tool():
        conn = sqlite3.connect(str(env["tmp"] / "perm.db"))
        conn.execute(
            "UPDATE approval_requests SET expires_at=? WHERE request_id=?",
            ("2000-01-01T00:00:00+00:00", tool_id))
        conn.commit()
        conn.close()

    _race_after_preflight(monkeypatch, expire_tool)
    captured = {}
    out = _assistant(captured)._execute_tool("system_status", _args(env))
    assert out["status"] == "awaiting_approval"
    assert out["vault_status"] == "approved"
    assert captured == {}
    # 保险库批准未消费；只重建工具单
    assert _request(env, vault_id)["consumed_at"] is None
    pending = _pending(env)
    assert len(pending) == 1 and not pending[0].get("resource")
    _decide(env, pending[0]["request_id"])
    out2 = _assistant(captured)._execute_tool("system_status", _args(env))
    assert out2 == {"echo": "••••••••"} and captured["calls"] == 1


def test_vault_rejected_and_expired_rebuild_only_vault(env):
    # 工具单先批，保险库单被拒：重试只建新保险库单
    gate = runtime_gate.check_tool(
        "bot1", "system_status", tool_id="jarvis.system.status",
        args={"operation_type": "payment"})
    tool_id = gate["approval_request"]["request_id"]
    _decide(env, tool_id)
    captured = {}
    out = _assistant(captured)._execute_tool("system_status", _args(env))
    _decide(env, out["approval_request_id"], approve=False)
    out2 = _assistant(captured)._execute_tool("system_status", _args(env))
    assert out2["status"] == "awaiting_approval"
    assert out2["approval_request_id"] != out["approval_request_id"]
    assert out2["tool_approval_status"] == "allow"
    assert _request(env, tool_id)["consumed_at"] is None
    # 新保险库单批准后过期：重试再建新单，工具批准仍保留
    _decide(env, out2["approval_request_id"])
    conn = sqlite3.connect(str(env["tmp"] / "perm.db"))
    conn.execute(
        "UPDATE approval_requests SET expires_at=? WHERE request_id=?",
        ("2000-01-01T00:00:00+00:00", out2["approval_request_id"]))
    conn.commit()
    conn.close()
    out3 = _assistant(captured)._execute_tool("system_status", _args(env))
    assert out3["status"] == "awaiting_approval"
    assert out3["tool_approval_status"] == "allow"
    assert _request(env, tool_id)["consumed_at"] is None
    _decide(env, out3["approval_request_id"])
    out4 = _assistant(captured)._execute_tool("system_status", _args(env))
    assert out4 == {"echo": "••••••••"} and captured["calls"] == 1


def test_multi_entry_partial_failure_releases_all(env, monkeypatch):
    # 两条目保险库单 + 工具单全批
    for entry_id in (env["entry"], env["entry_b"]):
        req = vault.request_entry_use_internal(entry_id, "bot1")
        _decide(env, req["approval_request_id"])
    gate = runtime_gate.check_tool(
        "bot1", "system_status", tool_id="jarvis.system.status",
        args={"operation_type": "payment"})
    tool_id = gate["approval_request"]["request_id"]
    _decide(env, tool_id)
    vault_a = next(
        r for r in env["svc"].list_approval_requests(
            agent_id="bot1", status="approved")
        if r.get("resource") == vault._resource_of(env["entry"]))

    def consume_b_elsewhere():
        env["svc"].consume_approved_request(
            "bot1", vault.USE_CATEGORY, vault.USE_ACTION,
            vault.USE_OPERATION,
            resource=vault._resource_of(env["entry_b"]),
            space_id="space-a")

    _race_after_preflight(monkeypatch, consume_b_elsewhere)
    captured = {}
    out = _assistant(captured)._execute_tool(
        "system_status", _args(env, env["entry"], env["entry_b"]))
    assert out["status"] == "awaiting_approval"
    assert captured == {}
    # 第一条保险库批准与工具批准都已 release 恢复
    assert _request(env, vault_a["request_id"])["consumed_at"] is None
    assert _request(env, tool_id)["consumed_at"] is None
    pending = _pending(env)
    assert len(pending) == 1
    assert pending[0]["resource"] == vault._resource_of(env["entry_b"])
    _decide(env, pending[0]["request_id"])
    out2 = _assistant(captured)._execute_tool(
        "system_status", _args(env, env["entry"], env["entry_b"]))
    assert out2 == {"echo": "••••••••"} and captured["calls"] == 1
    assert captured["password_b"] == SECRET_B
    assert SECRET_B not in json.dumps(out2)


def test_duplicate_inflight_reuses_same_singles(env):
    vault_id, tool_id = _approve_both(env)
    # 模拟在途调用已 claim 两单（工具未执行完）
    # P1 参数绑定：模拟在途 claim 须带同参 gate_args（闸剥
    # vault_ref 后参数；批A不可 claim B，保险库单另绑条目）
    tool_claim = env["svc"].claim_approved_request(
        "bot1", "data_management", "read", "payment", kind="tool",
        args={"operation_type": "payment"})
    vault_claim = vault.claim_entry_use(
        env["entry"], "bot1", space_id="space-a",
        verify_agent_space=True)
    assert tool_claim["request_id"] == tool_id
    assert vault_claim["approval_request_id"] == vault_id
    captured = {}
    out = _assistant(captured)._execute_tool("system_status", _args(env))
    assert out["status"] == "awaiting_approval"
    assert out["claim_in_progress"] is True
    assert out["approval_request_id"] == tool_id
    assert captured == {} and _pending(env) == []
    # 在途调用失败 release 后，重复提交复用同一两单执行一次
    env["svc"].release_approval_claims(
        [tool_claim["claim_id"], vault_claim["claim_id"]],
        agent_id="bot1", reason="test")
    out2 = _assistant(captured)._execute_tool("system_status", _args(env))
    assert out2 == {"echo": "••••••••"} and captured["calls"] == 1
    assert _pending(env) == []


def test_crash_leftover_claims_reconciled_and_reused(env):
    vault_id, tool_id = _approve_both(env)
    # 模拟进程在 claim 后、执行前崩溃：claim 租约已过期
    # P1 参数绑定：模拟在途 claim 须带同参 gate_args（闸剥
    # vault_ref 后参数；批A不可 claim B，保险库单另绑条目）
    tool_claim = env["svc"].claim_approved_request(
        "bot1", "data_management", "read", "payment", kind="tool",
        args={"operation_type": "payment"})
    vault_claim = vault.claim_entry_use(
        env["entry"], "bot1", space_id="space-a",
        verify_agent_space=True)
    past = (datetime.now(timezone.utc)
            - timedelta(seconds=3600)).isoformat()
    conn = sqlite3.connect(str(env["tmp"] / "perm.db"))
    conn.execute(
        "UPDATE approval_claims SET expires_at=? WHERE state='claimed'",
        (past,))
    conn.commit()
    conn.close()
    captured = {}
    out = _assistant(captured)._execute_tool("system_status", _args(env))
    # 对账恢复后复用同一两单执行一次，不建新卡
    assert out == {"echo": "••••••••"} and captured["calls"] == 1
    assert _pending(env) == []
    claims = env["svc"].store.list_claims()
    states = {c["claim_id"]: c["state"] for c in claims}
    assert states[tool_claim["claim_id"]] == "released"
    assert states[vault_claim["claim_id"]] == "released"
    assert _request(env, tool_id)["consumed_at"] is not None
    assert _request(env, vault_id)["consumed_at"] is not None


def test_finalized_tool_failure_is_at_most_once(env):
    vault_id, tool_id = _approve_both(env)
    captured = {}
    failed = _assistant(captured, fail=True)._execute_tool(
        "system_status", _args(env))
    assert failed["status"] == "failed"
    assert captured["calls"] == 1
    # finalize 后失败两单已消费，不自动重跑；重试按新操作建新单
    assert _request(env, tool_id)["consumed_at"] is not None
    assert _request(env, vault_id)["consumed_at"] is not None
    out = _assistant(captured)._execute_tool("system_status", _args(env))
    assert out["status"] == "awaiting_approval"
    assert captured["calls"] == 1
    assert len(_pending(env)) == 1


def test_release_pauses_expiry_clock(env):
    req = vault.request_entry_use_internal(env["entry"], "bot1")
    _decide(env, req["approval_request_id"])
    # 批准 30 秒后过期，claim 后把过期时刻拨到过去模拟持有期间过期
    soon = (datetime.now(timezone.utc)
            + timedelta(seconds=30)).isoformat()
    conn = sqlite3.connect(str(env["tmp"] / "perm.db"))
    conn.execute(
        "UPDATE approval_requests SET expires_at=? WHERE request_id=?",
        (soon, req["approval_request_id"]))
    conn.commit()
    conn.close()
    claimed = vault.claim_entry_use(
        env["entry"], "bot1", space_id="space-a",
        verify_agent_space=True)
    # 模拟 claim 持有 60 秒、期间批准过期时刻已过 5 秒
    now = datetime.now(timezone.utc)
    conn = sqlite3.connect(str(env["tmp"] / "perm.db"))
    conn.execute(
        "UPDATE approval_requests SET expires_at=? WHERE request_id=?",
        ((now - timedelta(seconds=5)).isoformat(),
         req["approval_request_id"]))
    conn.execute(
        "UPDATE approval_claims SET claimed_at=?,expires_at=? "
        "WHERE claim_id=?",
        ((now - timedelta(seconds=60)).isoformat(),
         (now + timedelta(seconds=60)).isoformat(),
         claimed["claim_id"]))
    conn.commit()
    conn.close()
    env["svc"].release_approval_claims(
        [claimed["claim_id"]], agent_id="bot1", reason="test")
    row = _request(env, req["approval_request_id"])
    assert row["consumed_at"] is None
    # 过期时钟按持有时长暂停：恢复后仍可认领，不烧单
    assert row["expires_at"] > datetime.now(timezone.utc).isoformat()
    again = vault.claim_entry_use(
        env["entry"], "bot1", space_id="space-a",
        verify_agent_space=True)
    assert again["approval_request_id"] == req["approval_request_id"]
