"""后端五家融合第四批分片B 负测：broker 唯一执行面 + vault secret_provider。

覆盖：旧双面删除计数、broker 默认 executor 走 LocalEnvironment 且缺
Space fail-closed、use_shell 只经 shell argv 进同一执行面、vault
secret_provider 未批建 credential 审批不执行不烧 terminal 批准、
已批 claim/finalize 注入且明文不入输出/历史/日志、跨 Space 条目拒。
"""
from __future__ import annotations

import logging
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

import secrets as _secrets

# Strong generated vault value; placeholder-shaped fixtures are
# rightly refused by the secret-injection authority.
VAULT_VALUE = _secrets.token_urlsafe(24)


def test_old_dual_execution_faces_deleted():
    wi = (ROOT / "src/ai/world_interface.py").read_text(encoding="utf-8")
    assert "class ShellAdapter" not in wi
    assert "_shell_run" not in wi
    assert "subprocess" not in wi
    auto = (ROOT / "src/gateway/automation.py").read_text(encoding="utf-8")
    assert "ShellAdapter" not in auto
    # 生产 host/shell 执行实现只剩 LocalEnvironment 一面。
    broker = (ROOT / "src/ai/host_command/broker.py").read_text(encoding="utf-8")
    assert "local_environment_executor" in broker


def test_broker_default_executor_runs_via_local_environment(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_HOST_COMMAND_ENABLED", "1")
    monkeypatch.setenv("JARVIS_TERMINAL_WORKSPACE_ROOT", str(tmp_path / "ws"))
    from src.ai.host_command.enablement import reload as hc_reload

    hc_reload()
    from src.ai.host_command.approval import ApprovalInterface
    from src.ai.host_command.broker import HostCommandBroker
    from src.ai.host_command.capability import CapabilityCatalog
    from src.ai.host_command.models import DecisionOutcome, HostCommandRequest
    from src.ai.host_command.policy import FullAuthorityPolicy

    captured = {}
    broker = HostCommandBroker(
        catalog=CapabilityCatalog(), policy=FullAuthorityPolicy(),
        approvals=ApprovalInterface(),
        event_sink=lambda e, d: captured.setdefault(e, d))
    req = HostCommandRequest(
        command=f'"{sys.executable}" -c "print(42)"', actor="human",
        space_id="space-a", bot_key="bot-1")
    decision = broker.submit(req)
    assert decision.outcome is DecisionOutcome.ALLOW, decision.reason
    result = captured["host_command_executed"]["result"]
    assert result["returncode"] == 0 and "42" in result["stdout"]
    assert result["backend"] == "local"


def test_broker_missing_space_fails_closed(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_HOST_COMMAND_ENABLED", "1")
    monkeypatch.setenv("JARVIS_TERMINAL_WORKSPACE_ROOT", str(tmp_path / "ws"))
    from src.ai.host_command.enablement import reload as hc_reload

    hc_reload()
    from src.ai.host_command.approval import ApprovalInterface
    from src.ai.host_command.broker import HostCommandBroker
    from src.ai.host_command.capability import CapabilityCatalog
    from src.ai.host_command.models import DecisionOutcome, HostCommandRequest
    from src.ai.host_command.policy import FullAuthorityPolicy

    broker = HostCommandBroker(
        catalog=CapabilityCatalog(), policy=FullAuthorityPolicy(),
        approvals=ApprovalInterface(), event_sink=lambda e, d: None)
    decision = broker.submit(HostCommandRequest(
        command=f'"{sys.executable}" -c "print(42)"', actor="human"))
    assert decision.outcome is DecisionOutcome.ERROR
    assert "space_required" in decision.reason


def test_local_executor_use_shell_is_shell_argv_same_face(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_TERMINAL_WORKSPACE_ROOT", str(tmp_path / "ws"))
    from src.ai.host_command.local_executor import local_environment_executor
    from src.ai.host_command.models import HostCommandRequest

    out = local_environment_executor(HostCommandRequest(
        command="echo A; echo B", actor="human", use_shell=True,
        space_id="space-a", bot_key="bot-1"))
    assert out["returncode"] == 0
    assert "A" in out["stdout"] and "B" in out["stdout"]
    # argv 模式元字符不解释（同一执行面）。
    out2 = local_environment_executor(HostCommandRequest(
        command="echo A; echo B", actor="human", use_shell=False,
        space_id="space-a", bot_key="bot-1"))
    assert "A; echo B" in out2["stdout"]


# ---------------------------------------------------------------- vault --

class _MemoryApprovalStore:
    def __init__(self):
        self.rows = {}
        self._n = 0

    def create_approval(self, **kw):
        self._n += 1
        aid = f"ap_t{self._n}"
        import time as _time

        self.rows[aid] = {"approval_id": aid, "status": "pending",
                          "kind": kw.get("kind"), "ref_id": kw.get("ref_id"),
                          "space_id": kw.get("space_id", ""),
                          "expires_at": _time.time()
                          + (kw.get("timeout_seconds") or 1800),
                          "operation": kw.get("operation")}
        return dict(self.rows[aid])

    def get_approval(self, approval_id):
        row = self.rows.get(str(approval_id))
        return dict(row) if row else None

    def decide(self, approval_id):
        self.rows[str(approval_id)]["status"] = "approved"


def _vault_env_entry(monkeypatch, *, space_id="space-a", approved=True):
    """隔离 vault store + permission_center 审批服务替身（真 claim 语义子集）。"""
    from src.gateway import vault as vault_mod

    entries = {
        "e1": {"id": "e1", "type": "env", "label": "my-token-entry",
               "fields": {"name": "MY_TOKEN", "value": VAULT_VALUE},
               "space_id": space_id},
    }

    class Store:
        def get(self, key):
            return None

    monkeypatch.setattr(vault_mod, "_get_store", lambda: Store())
    monkeypatch.setattr(vault_mod, "_load_entry",
                        lambda store, eid: entries.get(eid))
    monkeypatch.setattr(vault_mod, "_list_entries",
                        lambda store, corrupt_ids=None: list(entries.values()))
    monkeypatch.setattr(vault_mod, "_agent_space_id", lambda agent: "space-a")

    class ApprovalSvc:
        def __init__(self):
            self.approved = approved
            self.claims = {}
            self.finalized = []
            self.completed = []
            self.requests = []

        def reconcile_expired_claims(self):
            return None

        def list_approval_requests(self, agent_id=None, status=None):
            if status == "approved" and self.approved:
                return [{"request_id": "r1", "resource": "vault/entry/e1",
                         "space_id": "space-a", "consumed_at": None,
                         "expires_at": None}]
            return list(self.requests)

        def active_claim_for_request(self, request_id):
            return None

        def claim_approved_request(self, agent_id, *a, **kw):
            if not self.approved:
                return None
            self.claims["c1"] = {"claim_id": "c1"}
            return {"claim_id": "c1", "request_id": "r1",
                    "claim_expires_at": None}

        def release_approval_claims(self, ids, agent_id=None, reason=""):
            for i in ids:
                self.claims.pop(i, None)
            return list(ids)

        def finalize_approval_claims_detailed(self, ids, agent_id=None):
            self.finalized.extend(ids)
            return {"ok": True, "outcome": "finalized", "states": {}}

        def complete_approval_claims(self, ids, agent_id=None):
            self.completed.extend(ids)

        def create_approval_request(self, **kw):
            req = {"request_id": "r-pending", "status": "pending", **kw}
            self.requests.append(req)
            return req

    svc = ApprovalSvc()
    monkeypatch.setattr(vault_mod, "_approval_service", lambda: svc)
    monkeypatch.setattr(vault_mod, "_audit", lambda *a, **kw: None)
    return svc


def _terminal_svc(tmp_path):
    from src.computer.terminal import BotTerminalService
    from src.computer.terminal.vault_provider import vault_secret_provider

    store = _MemoryApprovalStore()
    svc = BotTerminalService(
        workflow_store=store, enabled=lambda: True,
        workspace_root=str(tmp_path / "ws"),
        space_resolver=lambda bot: "space-a" if bot == "bot-1" else None,
        secret_provider=vault_secret_provider)
    return svc, store


def test_vault_provider_approved_injects_and_scrubs(tmp_path, monkeypatch, caplog):
    approval_svc = _vault_env_entry(monkeypatch, approved=True)
    svc, store = _terminal_svc(tmp_path)
    sess = svc.start_session(bot_key="bot-1")
    cmd = (f"{sys.executable} -c \"import os;"
           "print(bool(os.environ.get('MY_TOKEN')));"
           "print(os.environ.get('MY_TOKEN',''))\"")
    pending = svc.run_command(bot_key="bot-1", session_id=sess["session_id"],
                              command=cmd, secret_names=["MY_TOKEN"])
    store.decide(pending["approval_id"])
    with caplog.at_level(logging.DEBUG):
        out = svc.run_command(bot_key="bot-1", session_id=sess["session_id"],
                              command=cmd, approval_id=pending["approval_id"],
                              secret_names=["MY_TOKEN"])
    assert out["status"] == "executed"
    assert "True" in out["stdout"]["text"]
    assert VAULT_VALUE not in out["stdout"]["text"]
    assert VAULT_VALUE not in str(
        svc.session_status("bot-1", sess["session_id"])["history"])
    assert VAULT_VALUE not in caplog.text
    assert approval_svc.finalized == ["c1"]
    assert approval_svc.completed == ["c1"]


def test_vault_provider_unapproved_builds_request_and_keeps_terminal_approval(
        tmp_path, monkeypatch):
    approval_svc = _vault_env_entry(monkeypatch, approved=False)
    svc, store = _terminal_svc(tmp_path)
    from src.computer.terminal import TerminalBlockedError

    sess = svc.start_session(bot_key="bot-1")
    cmd = f"{sys.executable} -c \"print(1)\""
    pending = svc.run_command(bot_key="bot-1", session_id=sess["session_id"],
                              command=cmd, secret_names=["MY_TOKEN"])
    store.decide(pending["approval_id"])
    with pytest.raises(TerminalBlockedError, match="vault_use_not_approved"):
        svc.run_command(bot_key="bot-1", session_id=sess["session_id"],
                        command=cmd, approval_id=pending["approval_id"],
                        secret_names=["MY_TOKEN"])
    # credential 审批已建（绑条目+Space），命令未执行、terminal 批准未烧。
    assert approval_svc.requests
    assert approval_svc.requests[0]["resource"] == "vault/entry/e1"
    assert approval_svc.requests[0]["space_id"] == "space-a"
    assert svc.session_status("bot-1", sess["session_id"])["history"] == []
    # vault 批准后凭同一 terminal approval_id 可执行一次。
    approval_svc.approved = True
    out = svc.run_command(bot_key="bot-1", session_id=sess["session_id"],
                          command=cmd, approval_id=pending["approval_id"],
                          secret_names=["MY_TOKEN"])
    assert out["status"] == "executed"


def test_vault_provider_cross_space_entry_refused(tmp_path, monkeypatch):
    _vault_env_entry(monkeypatch, space_id="space-b", approved=True)
    svc, store = _terminal_svc(tmp_path)
    from src.computer.terminal import TerminalBlockedError

    sess = svc.start_session(bot_key="bot-1")
    cmd = f"{sys.executable} -c \"print(1)\""
    pending = svc.run_command(bot_key="bot-1", session_id=sess["session_id"],
                              command=cmd, secret_names=["MY_TOKEN"])
    store.decide(pending["approval_id"])
    with pytest.raises(TerminalBlockedError, match="vault_"):
        svc.run_command(bot_key="bot-1", session_id=sess["session_id"],
                        command=cmd, approval_id=pending["approval_id"],
                        secret_names=["MY_TOKEN"])


def test_default_terminal_service_wires_vault_provider():
    from src.computer.terminal import (
        get_default_terminal_service, reset_default_terminal_service)
    from src.computer.terminal.vault_provider import vault_secret_provider

    reset_default_terminal_service()
    try:
        svc = get_default_terminal_service()
        assert svc._secret_provider is vault_secret_provider
    finally:
        reset_default_terminal_service()
