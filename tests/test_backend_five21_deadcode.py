"""backend-five21 分片 B：近重复语义面收敛等价与负测。

真死码面二十批基本枯竭，本批转近重复语义判定/逻辑面：
1. dual_engine 二十个 TS 核心契约模块（build_request/
   unwrap_response/Client.call/sidecar_transport/_supervisor_transport/
   default_client/default_ts_core_path/oneshot_client/envelope_space_id
   此前逐模块复制，差异仅 label/IPC 名/TS 错误名/METHODS/env/文件名/
   错误类）收 ``src.dual_engine.contract`` 单权威，公开名全保留。
2. gateway _require_root/_require_owner 六份 403 判定收
   approvals.require_root_principal（文案由调用方绑定）。
3. approvals/approvals_center _audit_event 两份委托收
   approvals.approval_audit_event。
4. local_handlers 四个 interval env fail-fast 解析收
   env_parse.env_interval_seconds（与 env_float 静默回落刻意分离）。
5. routines 早/晚 digest ensure 两份收 _ensure_digest_routine。
6. airtable/asana path 式 _api_call 两份收 base_adapter
   _path_json_api_call（label/retry_after 绑定；其余 path 式
   适配器 auth/签名不同刻意分离，five11 登记不变）。
7. integrations delete_* 29 处 try/True/except/False 收
   base_adapter._delete_bool（带日志/变体刻意分离）。

刻意分离：dual_engine supervisor/envelope 本体（绑模块全局/路由，
历批登记）、routines/security 契约变体（routine_space_id/
SECURITY_CORE_PATH/_SANDBOX_OPS 形状不同）、runtime_scope
GLOBAL_SPACE（ai 层叶模块，dual_engine 不反向导入 AI 层，
contract 内为 dual_engine 侧唯一权威）、integrations
_require_enabled（绑各自异常/文案）、Space/账号判定面（分片 A）、
orphan/SBOM 面（分片 C）。
"""
from __future__ import annotations

import importlib

import pytest

CONTRACT_MODULES = [
    "account_email", "audit_reconcile", "bot_patrol", "budget",
    "data_retention", "intel_capability", "intel_proposal",
    "knowledge_abstention", "license_assessment", "member_policy",
    "message_pages", "natural_schedule", "probation_gate",
    "reminder_time", "review_debate", "skill_draft", "skill_package",
    "vendor_preset", "version_change", "workflow_definition",
]


def _mod(name):
    return importlib.import_module(f"src.dual_engine.{name}")


# ------------------------------------------------- dual_engine contract
def test_contract_single_authority_exists():
    from src.dual_engine import contract

    for name in ("CoreContract", "CoreClient", "CoreContractError",
                 "CoreRefusalError", "GLOBAL_SPACE", "envelope_space_id",
                 "build_request", "unwrap_response", "sidecar_transport",
                 "supervisor_transport", "default_ts_core_path",
                 "make_default_client", "oneshot_client",
                 "sidecar_core_path"):
        assert hasattr(contract, name), name
    assert contract.GLOBAL_SPACE == "global_legacy"
    assert contract.envelope_space_id("") == "global_legacy"
    assert contract.envelope_space_id(" sp1 ") == "sp1"
    assert contract.envelope_space_id(None) == "global_legacy"


@pytest.mark.parametrize("name", CONTRACT_MODULES)
def test_contract_module_public_names_and_spec(name):
    from src.dual_engine.contract import CoreClient

    mod = _mod(name)
    for public in ("METHODS", "CORE_PATH", "build_request",
                   "unwrap_response", "sidecar_transport",
                   "_supervisor_transport", "default_client",
                   "default_ts_core_path", "oneshot_client"):
        assert hasattr(mod, public), (name, public)
    clients = [v for v in vars(mod).values()
               if isinstance(v, type) and issubclass(v, CoreClient)
               and v is not CoreClient
               and v.__module__ == mod.__name__]
    assert len(clients) == 1, (name, clients)
    spec = clients[0].SPEC
    assert spec.methods == mod.METHODS
    assert spec.core_path == mod.CORE_PATH
    assert "." in spec.ipc_method
    # build_request: 未知方法文案绑 label、space 必填
    with pytest.raises(spec.contract_error) as exc:
        mod.build_request("__nope__", "sp1")
    if name == "member_policy":
        # member-check-d: garbage method never echoes.
        assert str(exc.value) == "unknown member policy method"
    else:
        assert str(exc.value) == f"unknown {spec.label} method: __nope__"
    method = sorted(mod.METHODS)[0]
    req = mod.build_request(method, "sp1", {"a": 1})
    assert req == {"method": method, "space_id": "sp1",
                   "params": {"a": 1}}
    # unwrap: ok / refusal(reason) / generic 三路
    assert mod.unwrap_response({"ok": True, "result": 7}) == 7
    with pytest.raises(spec.refusal_error) as exc:
        mod.unwrap_response({"ok": False, "error": {
            "name": spec.ts_error_name, "reason": "bad_thing",
            "message": "nope"}})
    assert exc.value.reason == "bad_thing"
    assert isinstance(exc.value, spec.contract_error)
    with pytest.raises(spec.contract_error) as exc:
        mod.unwrap_response({"ok": False, "error": {
            "name": "OtherError", "message": "boom"}})
    assert str(exc.value) == "OtherError: boom"
    with pytest.raises(spec.contract_error) as exc:
        mod.unwrap_response({"ok": False})
    assert str(exc.value) == f"Error: {spec.label} core refused"


@pytest.mark.parametrize("name", CONTRACT_MODULES)
def test_contract_client_call_fail_closed(name):
    from src.dual_engine.computer import SidecarUnavailableError

    mod = _mod(name)
    clients = [v for v in vars(mod).values()
               if isinstance(v, type) and v.__module__ == mod.__name__
               and v.__name__.endswith("Client")]
    client_cls = clients[0]
    method = sorted(mod.METHODS)[0]
    seen = {}

    def ok_transport(request):
        seen.update(request)
        return {"ok": True, "result": {"v": 1}}

    assert client_cls(ok_transport).call(method, "sp1") == {"v": 1}
    assert seen["method"] == method and seen["space_id"] == "sp1"

    def down_transport(request):
        raise RuntimeError("socket gone")

    with pytest.raises(SidecarUnavailableError) as exc:
        client_cls(down_transport).call(method, "sp1")
    if name == "member_policy":
        # member-check-d: transport exception text never echoes.
        assert str(exc.value) == \
            "member policy sidecar unavailable: RuntimeError"
    else:
        assert "sidecar unavailable: socket gone" in str(exc.value)


def test_contract_sidecar_transport_mapping():
    budget = _mod("budget")

    class FakeSidecar:
        def call(self, ipc, payload, *, space_id):
            assert ipc == "budget.policy"
            assert payload == {"space_id": "sp1", "op": "evaluate",
                               "payload": {"x": 2}}
            assert space_id == "sp1"
            return {"outcome": {"status": "ok"}}

    transport = budget.sidecar_transport(FakeSidecar())
    out = transport({"method": "evaluate", "space_id": "sp1",
                     "params": {"x": 2}})
    assert out == {"ok": True, "result": {"status": "ok"}}

    class RefusingSidecar:
        def call(self, ipc, payload, *, space_id):
            raise RuntimeError("BudgetPolicyError[over]: too much")

    out = budget.sidecar_transport(RefusingSidecar())(
        {"method": "evaluate", "space_id": "sp1", "params": {}})
    assert out == {"ok": False, "error": {
        "name": "BudgetPolicyError", "reason": "over",
        "message": "too much"}}
    # 无 Space 不造 IPC 信封，fail-closed
    from src.dual_engine.computer import SidecarUnavailableError

    with pytest.raises(SidecarUnavailableError):
        transport({"method": "evaluate", "space_id": "", "params": {}})


def test_contract_envelope_modules_share_authority():
    from src.dual_engine import contract

    for name in CONTRACT_MODULES:
        mod = _mod(name)
        if name in ("member_policy", "review_debate"):
            assert not hasattr(mod, "envelope_space_id"), name
            continue
        assert mod.GLOBAL_SPACE == contract.GLOBAL_SPACE
        assert mod.envelope_space_id("") == "global_legacy"
        assert mod.envelope_space_id(" sp9 ") == "sp9"


def test_contract_default_ts_core_path_env(monkeypatch):
    budget = _mod("budget")
    monkeypatch.delenv("JARVIS_DUAL_ENGINE_BUDGET_TS_CORE",
                       raising=False)
    assert budget.default_ts_core_path() == budget.CORE_PATH
    monkeypatch.setenv("JARVIS_DUAL_ENGINE_BUDGET_TS_CORE", " /tmp/x.ts ")
    assert str(budget.default_ts_core_path()) == "/tmp/x.ts"


# ------------------------------------------------------- gateway root
def test_require_root_principal_single_authority():
    from fastapi import HTTPException

    from src.gateway.approvals import require_root_principal

    with pytest.raises(HTTPException) as exc:
        require_root_principal(None, "只有 Owner 能操作计划")
    assert exc.value.status_code == 403
    assert exc.value.detail == {
        "code": "not_owner", "message": "只有 Owner 能操作计划"}


def test_approval_audit_event_single_authority(monkeypatch):
    import src.workflow.engine as engine
    from src.gateway.approvals import approval_audit_event

    seen = {}

    def fake_audit(action, **kwargs):
        seen["action"] = action
        seen.update(kwargs)
        return {"landed": True}

    monkeypatch.setattr(engine, "_audit", fake_audit)
    out = approval_audit_event(
        "approval.decided", principal_id="p1", outcome="approved",
        details={"a": 1}, correlation_id="c1")
    assert out == {"landed": True}
    assert seen == {"action": "approval.decided", "principal_id": "p1",
                    "outcome": "approved", "details": {"a": 1},
                    "correlation_id": "c1"}


# ------------------------------------------------------------ env parse
def test_env_interval_seconds_fail_fast(monkeypatch):
    from src.common.env_parse import env_interval_seconds

    monkeypatch.delenv("JARVIS_X_INTERVAL", raising=False)
    assert env_interval_seconds("JARVIS_X_INTERVAL", 300.0, 10.0) == 300.0
    monkeypatch.setenv("JARVIS_X_INTERVAL", "")
    assert env_interval_seconds("JARVIS_X_INTERVAL", 300.0, 10.0) == 300.0
    monkeypatch.setenv("JARVIS_X_INTERVAL", "45")
    assert env_interval_seconds("JARVIS_X_INTERVAL", 300.0, 10.0) == 45.0
    monkeypatch.setenv("JARVIS_X_INTERVAL", "abc")
    with pytest.raises(ValueError, match="must be a number"):
        env_interval_seconds("JARVIS_X_INTERVAL", 300.0, 10.0)
    monkeypatch.setenv("JARVIS_X_INTERVAL", "5")
    with pytest.raises(ValueError, match="must be >= 10s"):
        env_interval_seconds("JARVIS_X_INTERVAL", 300.0, 10.0)


def test_local_handlers_intervals_delegate(monkeypatch):
    from src.tasks import local_handlers as lh

    monkeypatch.setenv("JARVIS_LOCAL_HEARTBEAT_INTERVAL", "5")
    with pytest.raises(ValueError, match="JARVIS_LOCAL_HEARTBEAT_INTERVAL"):
        lh.heartbeat_interval_seconds()
    monkeypatch.delenv("JARVIS_EMAIL_POLL_INTERVAL", raising=False)
    assert lh.email_poll_interval_seconds() == lh.DEFAULT_EMAIL_POLL_SECONDS


# --------------------------------------------------------------- digest
def test_digest_ensure_single_authority():
    from src.tasks import routines

    assert hasattr(routines, "_ensure_digest_routine")

    class FakeStore:
        def __init__(self):
            self.created = None
            self.rows = []

        def list_routines(self, owners, limit):
            return list(self.rows)

        def create_routine(self, **kwargs):
            self.created = kwargs
            row = dict(kwargs)
            self.rows.append(row)
            return row

    store = FakeStore()
    row = routines.ensure_morning_digest_routine(
        store, owner_account_id="o1", created_by="c1")
    assert row["name"] == routines.DIGEST_ROUTINE_NAME
    assert row["action_kind"] == routines.ACTION_DAILY_DIGEST
    # 已存在不重复建
    again = routines.ensure_morning_digest_routine(
        store, owner_account_id="o1", created_by="c1")
    assert again is row
    evening = routines.ensure_evening_digest_routine(
        store, owner_account_id="o1", created_by="c1")
    assert evening["name"] == routines.EVENING_DIGEST_ROUTINE_NAME
    assert evening["action_kind"] == routines.ACTION_EVENING_DIGEST


# ---------------------------------------------------------- integrations
def test_delete_bool_single_authority():
    from src.integrations.base_adapter import BaseIntegrationAdapter

    assert hasattr(BaseIntegrationAdapter, "_delete_bool")
    assert hasattr(BaseIntegrationAdapter, "_path_json_api_call")


def test_delete_bool_behavior():
    from src.integrations.github_adapter import GitHubAdapter
    from tests.test_backend_five20_deadcode import _cfg

    adapter = GitHubAdapter(_cfg("github"))
    adapter._approval_gate = type("Gate", (), {"require": lambda self, *a, **k: True})()  # 自有门让行中央守卫（单测本体）
    calls = []
    adapter._api_call = lambda method, path: calls.append((method, path))
    assert adapter.delete_repository("o/r") is True
    assert calls == [("DELETE", "repos/o/r")]

    def boom(method, path):
        raise RuntimeError("down")

    adapter._api_call = boom
    assert adapter.delete_repository("o/r") is False
