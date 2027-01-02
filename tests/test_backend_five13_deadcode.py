"""backend-five13 分片 B：重复面/死码十查收敛等价与负测。

口径：唯一权威身份断言（``is``）先红后绿；行为断言在基线与收敛后
同绿，证明语义不变。刻意分离面（语义不同）在各组注释注明，不强并：
- preview_server/tools_local 的 _now_iso 是本地时间+毫秒，与 UTC 版不同；
- salesforce/discord/slack/wordpress 与 path 式 _api_call 签名/目标不同；
- NetworkBus.shutdown 关适配器，保留覆写；
- totp/voiceprint 的 _get_record 绑定各自 store，保留；
- safe_math._eval_* 是 simpleeval 反射分派，保留；
- local_handlers 的 register/seed 导入是 globals() 动态注册，保留。
"""

from __future__ import annotations

import ast
import ipaddress
import os
import stat
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _class_methods(rel: str, cls: str) -> set:
    tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == cls:
            return {
                n.name
                for n in node.body
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
            }
    raise AssertionError(f"{cls} not found in {rel}")


# ---------------------------------------------------------------- kernels
KERNEL_MANAGERS = [
    ("src/kernels/audit/__init__.py", "AuditStore"),
    ("src/kernels/capability/__init__.py", "CapabilityRegistry"),
    ("src/kernels/context/__init__.py", "ContextKernel"),
    ("src/kernels/evaluation/__init__.py", "Evaluator"),
    ("src/kernels/event/__init__.py", "EventBus"),
    ("src/kernels/execution/__init__.py", "ExecutionEngine"),
    ("src/kernels/identity/__init__.py", "IdentityManager"),
    ("src/kernels/memory/__init__.py", "MemoryKernel"),
    ("src/kernels/network/__init__.py", "NetworkBus"),
    ("src/kernels/plugin/__init__.py", "PluginRegistry"),
    ("src/kernels/policy/__init__.py", "PolicyEngine"),
    ("src/kernels/resource/__init__.py", "ResourceQuotaManager"),
    ("src/kernels/security/__init__.py", "SecurityEngine"),
    ("src/kernels/trust/__init__.py", "TrustManager"),
]


def test_kernel_lifecycle_single_authority():
    from src.kernels._base import Kernel, KernelLifecycle, KernelStateError

    for rel, cls_name in KERNEL_MANAGERS:
        methods = _class_methods(rel, cls_name)
        # NetworkBus.shutdown 关适配器，语义不同，保留覆写。
        expected_gone = {"initialize", "pause", "resume"}
        if cls_name != "NetworkBus":
            expected_gone.add("shutdown")
        assert not (methods & expected_gone), (rel, methods & expected_gone)
    # 行为：基类状态机与旧逐字拷贝一致。
    k = Kernel()
    assert k.lifecycle is KernelLifecycle.UNINITIALIZED
    k.pause()  # UNINITIALIZED 可 pause（旧口径）
    assert k.lifecycle is KernelLifecycle.PAUSED
    with pytest.raises(KernelStateError):
        k.pause()
    k.resume()
    assert k.lifecycle is KernelLifecycle.READY
    with pytest.raises(KernelStateError):
        k.resume()
    k.shutdown()
    assert k.lifecycle is KernelLifecycle.STOPPED
    k.initialize()
    assert k.lifecycle is KernelLifecycle.READY


def test_kernel_managers_inherit_kernel():
    import importlib

    from src.kernels._base import Kernel

    mods = {
        "AuditStore": "src.kernels.audit",
        "CapabilityRegistry": "src.kernels.capability",
        "ContextKernel": "src.kernels.context",
        "Evaluator": "src.kernels.evaluation",
        "EventBus": "src.kernels.event",
        "ExecutionEngine": "src.kernels.execution",
        "IdentityManager": "src.kernels.identity",
        "MemoryKernel": "src.kernels.memory",
        "NetworkBus": "src.kernels.network",
        "PluginRegistry": "src.kernels.plugin",
        "PolicyEngine": "src.kernels.policy",
        "ResourceQuotaManager": "src.kernels.resource",
        "SecurityEngine": "src.kernels.security",
        "TrustManager": "src.kernels.trust",
    }
    for cls_name, mod_name in mods.items():
        cls = getattr(importlib.import_module(mod_name), cls_name)
        assert issubclass(cls, Kernel), cls_name
        assert cls.pause is Kernel.pause
        assert cls.resume is Kernel.resume
        assert cls.initialize is Kernel.initialize
        if cls_name != "NetworkBus":
            assert cls.shutdown is Kernel.shutdown


# ------------------------------------------------------------ integrations
def test_is_connected_single_authority():
    import glob as glob_mod

    for path in sorted(glob_mod.glob(str(ROOT / "src/integrations/*_adapter.py"))):
        if os.path.basename(path) == "base_adapter.py":
            continue  # 唯一权威本体
        rel = os.path.relpath(path, ROOT)
        tree = ast.parse(Path(path).read_text(encoding="utf-8"))
        for node in tree.body:
            if isinstance(node, ast.ClassDef) and node.name.endswith("Adapter"):
                methods = {
                    n.name
                    for n in node.body
                    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                }
                assert "is_connected" not in methods, rel
    from src.integrations.base_adapter import (
        BaseIntegrationAdapter,
        ConnectionStatus,
    )

    assert not getattr(BaseIntegrationAdapter.is_connected, "__isabstractmethod__", False)
    class _Stub(BaseIntegrationAdapter):
        def connect(self):
            return True

        def disconnect(self):
            return True

        def get_status(self):
            return None

        def test_connection(self):
            return True

    fake = object.__new__(_Stub)
    fake._status = ConnectionStatus.CONNECTED
    assert fake.is_connected() is True
    fake._status = ConnectionStatus.DISCONNECTED
    assert fake.is_connected() is False


def test_api_call_single_authority_and_retry():
    from src.integrations.base_adapter import (
        BaseIntegrationAdapter,
        RateLimitError,
    )

    for mod_name, cls_name in [
        ("github_adapter", "GitHubAdapter"),
        ("gitlab_adapter", "GitlabAdapter"),
        ("hubspot_adapter", "HubSpotAdapter"),
        ("jira_adapter", "JiraAdapter"),
        ("notion_adapter", "NotionAdapter"),
        ("shopify_adapter", "ShopifyAdapter"),
        ("trello_adapter", "TrelloAdapter"),
        ("zendesk_adapter", "ZendeskAdapter"),
    ]:
        methods = _class_methods(f"src/integrations/{mod_name}.py", cls_name)
        assert "_api_call" not in methods, mod_name
    # 行为：限流重试一次后成功；超限原样抛。
    calls = []

    class _Cfg:
        max_retries = 1
        name = "fake"

    class _Stub(BaseIntegrationAdapter):
        def connect(self):
            return True

        def disconnect(self):
            return True

        def get_status(self):
            return None

        def test_connection(self):
            return True

    fake = object.__new__(_Stub)
    fake.config = _Cfg()
    import logging

    fake._logger = logging.getLogger("test-five13")

    def _make_request(method, path, params, json_body):
        calls.append((method, path, params, json_body))
        if len(calls) == 1:
            raise RateLimitError("slow", retry_after=0, adapter_name="fake")
        return {"ok": True}

    fake._make_request = _make_request
    import src.integrations.base_adapter as base_mod

    orig_sleep = base_mod.time.sleep
    base_mod.time.sleep = lambda s: None
    try:
        assert fake._api_call("GET", "/x", {"a": 1}, None) == {"ok": True}
        assert calls == [("GET", "/x", {"a": 1}, None)] * 2
        calls.clear()
        fake.config.max_retries = 0
        with pytest.raises(RateLimitError):
            fake._api_call("GET", "/x")
    finally:
        base_mod.time.sleep = orig_sleep


# ------------------------------------------------------------- dual_engine
def test_supervisor_transport_deliberately_separate(monkeypatch):
    """七份 _supervisor_transport 文本逐字相同但绑定各自模块的
    sidecar_transport（IPC 路由不同：security/budget/computer…），
    语义不同刻意分离——合并身份会把请求送错核（实测回归）。"""
    from src.dual_engine import (
        account_email,
        budget,
        computer,
        member_policy,
        message_pages,
        security,
        skill_draft,
        skill_package,
    )

    # contract 模块：_supervisor_transport 绑各自 _SPEC 走统一
    # supervisor_transport(spec, request)；security 仍走 sidecar_transport。
    specs = []
    for mod in (
        account_email,
        budget,
        message_pages,
        skill_draft,
        skill_package,
    ):
        assert mod._supervisor_transport is not computer._supervisor_transport
        seen = []

        def _factory(spec, request, seen=seen, **_kw):
            seen.append((spec, request))
            return {"via": id(seen)}

        monkeypatch.setattr(mod, "supervisor_transport", _factory)
        assert mod._supervisor_transport({"method": "x"}) == {"via": id(seen)}
        assert seen[0][1] == {"method": "x"}
        specs.append(seen[0][0])
    assert len({id(s) for s in specs}) == len(specs), "各模块 SPEC 必须分离"
    monkeypatch.setattr(computer, "ensure_default_supervisor", lambda: "sup")
    seen = []

    def _sec_factory(sidecar):
        seen.append(sidecar)
        return lambda req: {"via": id(seen)}

    monkeypatch.setattr(security, "sidecar_transport", _sec_factory)
    assert security._supervisor_transport({"method": "x"}) == {"via": id(seen)}
    assert seen == ["sup"]
    # member_policy (member-check-d): judged-shape variant, no
    # supervisor_transport binding; _supervisor_transport routes via
    # its own sidecar_transport(ensure_default_supervisor()) and the
    # request must carry a real method + Space (no global bucket).
    assert member_policy._supervisor_transport is not \
        computer._supervisor_transport
    calls = []

    class _FakeSidecar:
        def call(self, ipc, payload, *, space_id):
            calls.append((ipc, payload, space_id))
            return {"outcome": {"allowed": True}}

    monkeypatch.setattr(
        computer, "ensure_default_supervisor", lambda: _FakeSidecar())
    out = member_policy._supervisor_transport({
        "method": "validate_member_grant", "space_id": "sp1",
        "params": {}})
    assert out == {"ok": True, "result": {"allowed": True}}
    assert calls == [("member.policy",
                      {"space_id": "sp1", "op": "validate_member_grant",
                       "payload": {}}, "sp1")]


# ------------------------------------------------------------------- _time
def test_now_iso_single_authority():
    from src._time import utc_now_iso
    from src.ai import key_limits
    from src.gateway import account_backup, data_portability, org_export

    for mod in (key_limits, account_backup, data_portability, org_export):
        assert mod._now_iso is utc_now_iso, mod
    from datetime import datetime

    parsed = datetime.fromisoformat(utc_now_iso())
    assert parsed.tzinfo is None  # naive UTC 口径不变


# -------------------------------------------------------------------- tools
def test_tool_ok_single_authority():
    from src.ai.tools import browser_tools, media_tools, voice_tools
    from src.ai.tools.base import tool_ok

    for mod in (browser_tools, media_tools, voice_tools):
        assert mod._ok is tool_ok, mod
    assert tool_ok({"a": 1}) == {"success": True, "a": 1}
    # 旧口径：payload 的 success 覆写 True，原样保留。
    assert tool_ok({"success": False}) == {"success": False}


# ---------------------------------------------------------------------- csv
def test_csv_cell_single_authority():
    from src.common.csv_guard import csv_safe_cell
    from src.gateway import data_portability
    from src.portable_export import service as portable_service

    assert data_portability._csv_cell is csv_safe_cell
    assert portable_service._csv_cell is csv_safe_cell
    for bad in ("=1+1", "+x", "-x", "@x", "\tx", "\rx"):
        assert csv_safe_cell(bad) == "'" + bad
    assert csv_safe_cell("plain") == "plain"
    assert csv_safe_cell("") == ""
    assert csv_safe_cell(3) == 3
    assert csv_safe_cell(None) is None


# ---------------------------------------------------------------- providers
def test_simulation_opted_in_single_authority(monkeypatch):
    from src.providers import openai as openai_provider
    from src.providers import self_host
    from src.providers.llm_base import SIMULATION_OPT_IN_ENV, simulation_opted_in

    assert openai_provider._simulation_opted_in is simulation_opted_in
    assert self_host._simulation_opted_in is simulation_opted_in
    assert openai_provider._SIMULATION_OPT_IN_ENV == SIMULATION_OPT_IN_ENV
    assert self_host._SIMULATION_OPT_IN_ENV == SIMULATION_OPT_IN_ENV
    monkeypatch.delenv(SIMULATION_OPT_IN_ENV, raising=False)
    assert simulation_opted_in() is False
    for value, expected in [
        ("1", True), (" TRUE ", True), ("yes", True), ("on", True),
        ("0", False), ("", False), ("maybe", False),
    ]:
        monkeypatch.setenv(SIMULATION_OPT_IN_ENV, value)
        assert simulation_opted_in() is expected, value


# ---------------------------------------------------------------- ai prices
def test_registry_price_alias_identity():
    from src.ai import auto_pick, model_router
    from src.models.registry import registry_price_per_1k

    assert auto_pick._registry_price is registry_price_per_1k
    assert model_router._registry_price is registry_price_per_1k


# --------------------------------------------------------------- fs / net
def test_secure_chmod_single_authority(tmp_path):
    from src.common.fs_permissions import chmod_owner_only
    from src.gateway import totp
    from src.voice import voiceprint

    assert totp._secure_chmod is chmod_owner_only
    assert voiceprint._secure_chmod is chmod_owner_only
    target = tmp_path / "secret.txt"
    target.write_text("x", encoding="utf-8")
    chmod_owner_only(str(target))
    if os.name == "posix":
        assert stat.S_IMODE(target.stat().st_mode) == 0o600
    chmod_owner_only(str(tmp_path / "missing.txt"))  # fail-open 不抛


def test_coerce_address_single_authority():
    from src.ai.net_guard import coerce_ip_address
    from src.upgrade import sources

    assert sources._coerce_address is coerce_ip_address
    mapped = ipaddress.ip_address("::ffff:127.0.0.1")
    assert coerce_ip_address(mapped) == ipaddress.ip_address("127.0.0.1")
    plain = ipaddress.ip_address("10.0.0.1")
    assert coerce_ip_address(plain) is plain
    v6 = ipaddress.ip_address("::1")
    assert coerce_ip_address(v6) is v6


# ---------------------------------------------------------------- dead code
def test_dead_private_functions_removed():
    # desktop 私有方法全仓零引用（十查：无动态/反射/路由/插件面）。
    tree = ast.parse((ROOT / "src/desktop/app.py").read_text(encoding="utf-8"))
    names = {
        n.name
        for n in ast.walk(tree)
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
    }
    assert "_auto_login_has_credential" not in names
    # audit 已弃用 no-op shim，零引用。
    assert "_ensure_writer_lease" not in _class_methods(
        "src/kernels/audit/__init__.py", "AuditStore"
    )


def test_unused_imports_removed_but_dynamic_registration_kept():
    # local_handlers 的 register/seed 是 globals() 动态注册，必须保留。
    src = (ROOT / "src/tasks/local_handlers.py").read_text(encoding="utf-8")
    assert "register_system_jobs" in src
    assert "seed_system_jobs" in src
    # patterns 的 _quoted_grep_pattern_spans 是文档声明的 re-export，保留。
    patterns = (
        ROOT / "src/computer/terminal/detection/patterns.py"
    ).read_text(encoding="utf-8")
    assert "_quoted_grep_pattern_spans" in patterns
    # 真未用导入已删（抽查）。
    assert "import shlex" not in (
        ROOT / "src/ai/world_interface.py"
    ).read_text(encoding="utf-8")
    assert "validate_avatar_id" not in (
        ROOT / "src/api/avatar_state_api.py"
    ).read_text(encoding="utf-8")
