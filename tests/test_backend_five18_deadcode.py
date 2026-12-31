"""backend-five18 分片 B：死码重复面收敛等价与负测。

十查（动态反射/配置/插件/事件/路由/迁移/外部/Worker/定时/构建）：
真死无新增可删（ruff F401 仅 workbench Space 面、local_handlers
globals 动态注册、trusted_timestamp der_* 别名面，均保留）。
刻意分离：dual_engine supervisor/envelope、integrations
_require_enabled（绑各自异常/文案）、covers_space/may_write/
may_delete 与 _validated_space_id/_require_self（Space 面分片 A）、
sandbox cleanup/cleanup_all 抽象（强制各后端显式声明回收语义，
no-op 也不许默认假成功）、ChatRequest session_id None 保留
（与 presave None->default 语义不同）、reminders 单例（测试
monkeypatch _default_service 缝）、_default_center 懒导入。
"""
from __future__ import annotations

import pytest


def test_push_notify_once_single_authority(tmp_path, monkeypatch):
    from src.tasks import alert_push, approval_push
    from src.tasks.push_ledger import notify_once

    assert alert_push._notify_once is notify_once
    assert approval_push._notify_once is notify_once
    for mod, name in ((alert_push, "alert"), (approval_push, "approval")):
        path = tmp_path / f"{name}.json"
        monkeypatch.setattr(mod, "_ledger_path", lambda p=path: p)
        mod._ATTEMPTED.clear()
    sent = []
    payload = {"title": "t", "body": "b", "url": "/x", "tag": "g"}
    r1 = alert_push.notify_event(
        kind="k", event_id="e1", payload=payload, account="a1",
        sender=lambda p, account: sent.append((p, account)) or {"sent": 1},
    )
    assert r1["status"] == "sent" and sent[0][1] == "a1"
    # 去重：同键第二次不重发
    r2 = alert_push.notify_event(
        kind="k", event_id="e1", payload=payload, account="a1",
        sender=lambda p, account: {"sent": 1},
    )
    assert r2["status"] == "duplicate_skipped"
    entry = alert_push.alert_ledger()["entries"]["k:e1"]
    assert entry["event_id"] == "e1" and "url" not in entry
    # 无账号 fail-closed 不广播
    r3 = approval_push._notify(
        kind="workflow", approval_id="ap1", payload=payload,
        account=None, sender=lambda p, account: {"sent": 1},
    )
    assert r3["status"] == "skipped_no_account"
    entry2 = approval_push.push_ledger()["entries"]["workflow:ap1"]
    assert entry2["approval_id"] == "ap1" and entry2["url"] == "/x"
    # 空 id 不记账
    assert alert_push.notify_event(
        kind="k", event_id="", payload=payload)["status"] == "skipped_no_id"


def test_sandbox_get_status_base_authority():
    from src.plugins.sandbox.backends.base import (
        SandboxBackendBase, SandboxBackendStatus)
    from src.plugins.sandbox.backends.docker_backend import DockerBackend
    from src.plugins.sandbox.backends.gvisor import GVisorBackend
    from src.plugins.sandbox.backends.manager import _BrokenMontyBackend
    from src.plugins.sandbox.backends.monty_backend import MontyBackend
    from src.plugins.sandbox.backends.restricted_python_backend import (
        RestrictedPythonBackend)
    from src.plugins.sandbox.backends.subprocess_backend import (
        SubprocessBackend)

    for cls in (DockerBackend, GVisorBackend, MontyBackend,
                RestrictedPythonBackend, SubprocessBackend,
                _BrokenMontyBackend):
        assert cls.get_status is SandboxBackendBase.get_status, cls
    assert SubprocessBackend().get_status() is SandboxBackendStatus.HEALTHY
    assert _BrokenMontyBackend("x").get_status() is (
        SandboxBackendStatus.UNAVAILABLE)
    # cleanup 仍抽象：子类必须显式声明，不许默认假成功
    assert "cleanup" in SandboxBackendBase.__abstractmethods__
    assert "cleanup_all" in SandboxBackendBase.__abstractmethods__


def test_ingest_job_request_reuses_ingest_request():
    from src.api.routes.knowledge import IngestJobRequest, IngestRequest

    assert issubclass(IngestJobRequest, IngestRequest)
    assert set(IngestJobRequest.model_fields) == set(
        IngestRequest.model_fields)
    ok = IngestJobRequest(text="hello", doc_id="d1", metadata={"a": 1})
    assert ok.doc_id == "d1"
    with pytest.raises(Exception):
        IngestJobRequest(text="hello", metadata={"bad": object()})


def test_intel_clients_share_budgeted_http_base():
    from src.intel.github_client import GitHubClient
    from src.intel.http_base import BudgetedHttpClient
    from src.intel.osv_client import OsvClient

    assert issubclass(GitHubClient, BudgetedHttpClient)
    assert issubclass(OsvClient, BudgetedHttpClient)
    gh = GitHubClient(base_url="https://api.github.com/")
    osv = OsvClient()
    assert gh.network_enabled is False and osv.network_enabled is False
    assert gh.budget is None and osv.budget is None
    gh.close(); osv.close()  # 无客户端 close 不抛
    with GitHubClient() as c:
        assert c.network_enabled is False


def test_workflow_store_lazy_mixin_single_authority():
    from src.ai.desktop_control.service import DesktopSessionService
    from src.common.workflow_store_lazy import WorkflowStoreLazyMixin
    from src.computer.terminal.service import BotTerminalService

    assert issubclass(DesktopSessionService, WorkflowStoreLazyMixin)
    assert issubclass(BotTerminalService, WorkflowStoreLazyMixin)
    class _SentinelStore:
        def create_approval(self, **kwargs):
            return {"approval_id": "ap-sentinel"}

    sentinel = _SentinelStore()
    svc = DesktopSessionService(workflow_store=sentinel)
    assert svc._store() is sentinel
    term = BotTerminalService(workflow_store=sentinel)
    assert term._store() is sentinel


def test_desktop_terminal_default_singleton_authority():
    from src.ai.desktop_control import service as desktop_svc
    from src.common.singleton import LazySingleton
    from src.computer.terminal import service as terminal_svc

    assert isinstance(desktop_svc._default_singleton, LazySingleton)
    assert isinstance(terminal_svc._default_singleton, LazySingleton)
    desktop_svc.reset_default_service()
    terminal_svc.reset_default_terminal_service()
    a = desktop_svc.get_default_service()
    assert desktop_svc.get_default_service() is a
    desktop_svc.reset_default_service()
    assert desktop_svc.get_default_service() is not a
    desktop_svc.reset_default_service()
    t = terminal_svc.get_default_terminal_service()
    assert terminal_svc.get_default_terminal_service() is t
    terminal_svc.reset_default_terminal_service()


def test_coded_error_http_exception_and_definition_error():
    from fastapi import HTTPException

    from src.common.coded_error import CodedError
    from src.gateway import routines, teach
    from src.tasks.routines import RoutineError
    from src.workflow.definition import DefinitionError

    assert routines._http_error is CodedError.http_exception
    assert teach._http_error is CodedError.http_exception
    exc = RoutineError(422, "bad_cron", "坏例程")
    http = routines._http_error(exc)
    assert isinstance(http, HTTPException)
    assert http.status_code == 422
    assert http.detail == {"code": "bad_cron", "message": "坏例程"}
    assert issubclass(DefinitionError, CodedError)
    d = DefinitionError("invalid_definition", "缺 start")
    assert (d.code, d.message, d.status_code) == (
        "invalid_definition", "缺 start", 400)
    assert d.detail() == {"code": "invalid_definition", "message": "缺 start"}
    assert d.http_exception().status_code == 400


def test_distribution_lease_close_mixin():
    from src.distribution.coordination import (
        EtcdLease, RedisLease, _InjectedClientCloseMixin)

    assert issubclass(RedisLease, _InjectedClientCloseMixin)
    assert issubclass(EtcdLease, _InjectedClientCloseMixin)
    assert RedisLease.close is _InjectedClientCloseMixin.close
    assert EtcdLease.close is _InjectedClientCloseMixin.close

    class FakeClient:
        closed = False
        def close(self):
            self.closed = True

    fake = FakeClient()
    lease = RedisLease(client=fake)
    lease.close()
    assert fake.closed is False  # 注入客户端不代关
    lease2 = EtcdLease()
    lease2._client = FakeClient()
    lease2._injected_client = False
    lease2._connected = True
    lease2.close()
    assert lease2._client is None and lease2._connected is False


def test_atomic_write_alias_single_authority():
    from src.common.atomic_write import atomic_write_json
    from src.gateway import skill_runtime
    from src.upgrade import orchestrator

    assert skill_runtime._atomic_write is atomic_write_json
    assert orchestrator._atomic_write_json is atomic_write_json


def test_model_registry_indexes_loop_equivalence():
    from src.model_gateway.model_registry_extended import (
        Capability, ModelRegistryExtended, GatewayModelStatus, GatewayModelTier,
        RegisteredModelExtended)

    reg = ModelRegistryExtended()
    model = RegisteredModelExtended(
        model_id="m1", model_name="M1", provider="p1",
        capabilities={Capability.TEXT_GENERATION, Capability.VISION},
        tier=GatewayModelTier.STANDARD, status=GatewayModelStatus.ACTIVE)
    reg.register(model)
    assert reg.filter_by_capability(Capability.VISION)[0].model_id == "m1"
    reg.unregister("m1")
    assert reg.get("m1") is None
    assert reg.filter_by_capability(Capability.TEXT_GENERATION) == []
    assert reg._provider_index.get("p1") == []


def test_chat_presave_session_id_normalize_authority():
    from src.gateway.chat import (
        ChatPresaveRequest, ChatPresaveRetractRequest, ChatRequest,
        _normalize_presave_session_id)

    assert _normalize_presave_session_id(None) == "default"
    assert ChatPresaveRequest(message="hi", session_id=None).session_id == "default"
    assert ChatPresaveRetractRequest(
        client_request_id="r1", session_id=None).session_id == "default"
    # ChatRequest 语义不同：None 保留，不并入 presave 口径
    assert ChatRequest(message="hi", session_id=None).session_id is None
