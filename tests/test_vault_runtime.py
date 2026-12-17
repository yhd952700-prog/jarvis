"""保险库运行时真取用回归（vault-runtime）。

覆盖任务硬门：批准后经 _execute_tool 真分发注入成功（工具内存
拿到明文、返回值脱敏）/未批暂停建审批/重放拒绝/跨员工拒绝/
跨条目拒绝/跨 Space 拒绝/过期拒绝/明文不落日志与审计/flag 关
行为不变。审批与保险库均为真实实现（临时库），只替身员工存在性
与 Space 查询。
"""

from __future__ import annotations

import hashlib
import json
import logging

import pytest

from src.ai.jarvis import JarvisAssistant
from src.ai.tool_registry import Tool, ToolRegistry
from src.ai.vault_runtime import SecretStr, scrub_secrets
from src.gateway import vault
from src.permission_center import runtime_gate
from src.permission_center.service import PermissionCenterService
from src.permission_center.store import PermissionCenterStore
from src.security.secret_store import LocalEncryptedSecretStore

SECRET = "Runtime-Secret-7q2!"
SECRET_B = "Other-Entry-Secret-3m8!"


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
    return {"store": store, "svc": svc, "spaces": spaces,
            "audits": audits, "tmp": tmp_path}


def _make_entry(label="供应商后台", password=SECRET):
    import uuid

    entry_id = uuid.uuid4().hex
    # 经 vault 内部存储格式直接落条目（等价 HTTP create 的落盘形）
    from src.gateway.vault import _now_iso, _store_key

    entry = {"id": entry_id, "type": "login", "label": label,
             "fields": {"username": "kingye", "password": password},
             "created_at": _now_iso(), "updated_at": _now_iso()}
    return entry_id, entry


@pytest.fixture()
def entry(env):
    entry_id, data = _make_entry()
    env["store"].set(vault._store_key(entry_id),
                     json.dumps(data, ensure_ascii=False))
    return entry_id


def _assistant(captured, agent_id="bot1", space_id="space-a"):
    """最小 assistant 替身，走真实 _execute_tool 分发路径。"""
    def echo_tool(**kwargs):
        captured.update(kwargs)
        # 工具故意回显入参：验证返回前脱敏
        return {"echo": kwargs.get("password"),
                "user": kwargs.get("username")}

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


def _args(entry_id):
    return {"vault_ref": [
        {"entry_id": entry_id, "field": "username",
         "inject_as": "username"},
        {"entry_id": entry_id, "field": "password",
         "inject_as": "password"},
    ]}


def _approve(env, entry_id, agent_id="bot1"):
    req = vault.request_entry_use_internal(entry_id, agent_id)
    env["svc"].decide_approval_request(
        req["approval_request_id"], approve=True, decided_by="hughes")
    return req


def test_unapproved_pauses_and_creates_bound_approval(env, entry):
    captured = {}
    out = _assistant(captured)._execute_tool("system_status", _args(entry))
    assert out["status"] == "awaiting_approval"
    assert SECRET not in json.dumps(out)
    assert captured == {}  # 工具未执行
    pending = env["svc"].list_approval_requests(
        agent_id="bot1", status="pending")
    assert len(pending) == 1
    assert pending[0]["resource"] == f"vault/entry/{entry}"
    assert pending[0]["space_id"] == "space-a"
    assert pending[0]["operation_type"] == "credential"
    assert pending[0]["reserved"] is True
    # 重试未批：复用同一待批，不刷第二张卡
    out2 = _assistant({})._execute_tool("system_status", _args(entry))
    assert out2["approval_request_id"] == out["approval_request_id"]
    assert len(env["svc"].list_approval_requests(
        agent_id="bot1", status="pending")) == 1


def test_approved_injection_success_and_output_scrubbed(env, entry, caplog):
    _approve(env, entry)
    captured = {}
    args = _args(entry)
    with caplog.at_level(logging.DEBUG):
        out = _assistant(captured)._execute_tool("system_status", args)
    # 工具执行内存真拿到明文（同条目两字段只消费一次批准）
    assert captured["password"] == SECRET
    assert captured["username"] == "kingye"
    assert isinstance(captured["password"], SecretStr)
    assert repr(captured["password"]) == "'••••••••'"
    # 返回值（SSE/LLM/历史所见）脱敏；原 args 不变
    assert SECRET not in json.dumps(out)
    assert out["echo"] == "••••••••"
    assert "password" not in args and "vault_ref" in args
    # 明文不落日志（含 DEBUG args repr）
    assert SECRET not in caplog.text
    # 审计只记谁/哪条/结果，无明文
    bot_use = [a for a in env["audits"]
               if a["action"] == "vault.entry.bot_use"]
    assert bot_use[-1]["principal_id"] == "bot1"
    assert bot_use[-1]["details"]["entry_id"] == entry
    assert bot_use[-1]["details"]["result"] == "ok"
    assert SECRET not in json.dumps(env["audits"])


def test_replay_rejected(env, entry):
    _approve(env, entry)
    first = _assistant({})._execute_tool("system_status", _args(entry))
    assert first["echo"] == "••••••••"
    # 同一批准重放：拒绝执行（转入新建待批），工具不再拿到明文
    captured = {}
    second = _assistant(captured)._execute_tool(
        "system_status", _args(entry))
    assert second["status"] == "awaiting_approval"
    assert captured == {}
    with pytest.raises(PermissionError):
        vault.resolve_entry_fields_for_approved_use(
            entry, "bot1", space_id="space-a")


def test_cross_agent_and_cross_entry_rejected(env, entry):
    other_id, other = _make_entry("另一条", SECRET_B)
    env["store"].set(vault._store_key(other_id),
                     json.dumps(other, ensure_ascii=False))
    _approve(env, entry, agent_id="bot1")
    # 跨员工：bot2 用 bot1 的批准取同一条 -> 拒绝
    captured = {}
    out = _assistant(captured, agent_id="bot2")._execute_tool(
        "system_status", _args(entry))
    assert out["status"] == "awaiting_approval" and captured == {}
    # 跨条目：bot1 批的是 entry，取 other -> 拒绝且不消费 entry 批准
    captured2 = {}
    out2 = _assistant(captured2)._execute_tool(
        "system_status", _args(other_id))
    assert out2["status"] == "awaiting_approval" and captured2 == {}
    # entry 的批准仍在，可正常取用一次
    ok = _assistant({})._execute_tool("system_status", _args(entry))
    assert ok["echo"] == "••••••••"
    # 通用消费（runtime_gate 口径）偷不走绑条目批准
    _approve(env, other_id, agent_id="bot1")
    assert env["svc"].consume_approved_request(
        "bot1", vault.USE_CATEGORY, vault.USE_ACTION,
        vault.USE_OPERATION) is None


def test_cross_space_and_expired_rejected(env, entry):
    _approve(env, entry)
    # 会话 Space 与申请时 Space 不等 -> 拒绝（批准不消费）
    captured = {}
    out = _assistant(captured, space_id="space-b")._execute_tool(
        "system_status", _args(entry))
    assert out["status"] == "awaiting_approval" and captured == {}
    # 员工迁到新 Space 后旧批准失效
    env["spaces"]["bot1"] = "space-b"
    with pytest.raises(PermissionError):
        vault.resolve_entry_fields_for_approved_use(entry, "bot1")
    env["spaces"]["bot1"] = "space-a"
    # 过期批准拒绝：把 expires_at 改到过去
    import sqlite3

    conn = sqlite3.connect(str(env["tmp"] / "perm.db"))
    conn.execute(
        "UPDATE approval_requests SET expires_at='2000-01-01T00:00:00+00:00'"
        " WHERE status='approved'")
    conn.commit()
    conn.close()
    with pytest.raises(PermissionError):
        vault.resolve_entry_fields_for_approved_use(
            entry, "bot1", space_id="space-a")


def test_locked_and_unknown_field_and_bad_ref(env, entry):
    _approve(env, entry)
    env["store"].set("vault/lock", "1")
    captured = {}
    out = _assistant(captured)._execute_tool("system_status", _args(entry))
    assert out["status"] == "forbidden" and out["code"] == "vault_locked"
    assert captured == {}
    env["store"].delete("vault/lock")
    # 字段不存在：预检拒绝，不消费批准
    bad_field = {"vault_ref": {"entry_id": entry, "field": "nope",
                               "inject_as": "password"}}
    out2 = _assistant({})._execute_tool("system_status", bad_field)
    assert out2["code"] == "vault_field_not_found"
    ok = _assistant({})._execute_tool("system_status", _args(entry))
    assert ok["echo"] == "••••••••"  # 批准未被预检失败烧掉
    # 引用非法：拒绝，不建审批
    out3 = _assistant({})._execute_tool(
        "system_status",
        {"vault_ref": {"entry_id": entry, "field": "password",
                       "inject_as": "__class__"}})
    assert out3["code"] == "vault_ref_invalid"


def test_flag_off_passthrough_unchanged(env, entry, monkeypatch):
    monkeypatch.setenv("JARVIS_VAULT_RUNTIME_USE", "off")
    _approve(env, entry)
    captured = {}
    out = _assistant(captured)._execute_tool("system_status", _args(entry))
    # 关时行为不变：vault_ref 原样透传工具、不解析不消费
    assert captured["vault_ref"] == _args(entry)["vault_ref"]
    assert "password" not in captured
    assert SECRET not in json.dumps(out)
    fields = vault.resolve_entry_fields_for_approved_use(
        entry, "bot1", space_id="space-a")
    assert fields["password"] == SECRET  # 批准未被消费


def test_registry_audit_no_secret_or_digest(env, entry, monkeypatch):
    _approve(env, entry)
    emitted = []
    import src.ai.audit as ai_audit

    monkeypatch.setattr(
        ai_audit, "emit",
        lambda action, **kw: emitted.append({"action": action, **kw}))
    captured = {}
    _assistant(captured)._execute_tool("system_status", _args(entry))
    assert emitted, "工具执行审计应已发出"
    blob = json.dumps(emitted, default=str)
    assert SECRET not in blob
    assert hashlib.sha256(SECRET.encode()).hexdigest() not in blob
    params = emitted[-1]["params"]
    assert params["password"] == {"type": "string", "redacted": True}
    audit = env["svc"].list_audit(agent_id="bot1")
    blob = json.dumps(audit)
    assert SECRET not in blob
    # 注册表工具执行审计走 kernels audit；此处核参数摘要函数本身
    from src.ai.tool_registry import _summarize_inputs

    summary = _summarize_inputs(
        {"password": SECRET, "q": "x"}, sensitive_keys=["password"])
    assert summary["password"] == {"type": "string", "redacted": True}
    assert hashlib.sha256(SECRET.encode()).hexdigest() \
        not in json.dumps(summary)
    assert scrub_secrets({"a": [SECRET]}, [SECRET]) == {"a": ["••••••••"]}
