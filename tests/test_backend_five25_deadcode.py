"""backend-five25 分片 B：近重复/死码收敛等价与负测。

AST 全扫 src（17041 函数，避 A 面 gateway/models.py、
account_settings.py、data_portability.py）：精确重复 58 组/209 函数、
常量抽象 126 组/394 函数、名字抽象 304 组/900 函数。绝大多数组已是
历批唯一权威的绑定包装（a2a 系 load_state、push 台账、cosine、
_default_center、default path、dual_engine 契约变体、Space/账号/
审批判定、厂商 API、抽象契约方法），刻意分离登记不凑数。本批只
收敛仍逐字/近逐字复制的语义面，公开名全保留：

1. gateway/kernels pause/resume、plugins/manager 生命周期三路、
   artifacts/cli execution/goal、ai/personal_context 内核删穿两路、
   model_gateway/router record 两路、pipelines/builder on_* 五路、
   knowledge/pii 正则检测四路、security/encryption OAEP、
   input_sanitizer encode、x_tools 未提供两路、gateway/chat
   turn hook、avatar notify、a2a push topic、kernels/_crosscutting
   信号消费、compliance/registry 框架开关各收单判定。
2. totp/voiceprint principals store 存/取/删收 common.atomic_write
   （与 five24 load_principals_store 同一权威面补齐写侧）。
3. 死码：模块级私有函数零引用仅 totp._record_failure 一处，核实
   为限流漏接线（_check_rate_limit 同样无调用、ATTEMPT_LIMIT
   注释明示防枚举）——不删，根修接进 verify_login_second_factor：
   校验前查限、失败记账、成功清账。
"""
from __future__ import annotations

import asyncio
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _src(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


# ---------------------------------------------------------- kernels pause/resume
def test_kernel_pause_resume_single_authority(monkeypatch):
    import src.gateway.kernels as kernels
    from fastapi import HTTPException

    assert "_drive_kernel_lifecycle" in _src("src/gateway/kernels.py")
    monkeypatch.setattr(kernels, "get_entry", lambda name: None)
    for fn in (kernels.post_kernels_pause, kernels.post_kernels_resume):
        with pytest.raises(HTTPException) as exc:
            fn("nope", _="admin")
        assert exc.value.status_code == 404
        assert exc.value.detail == {"error": "unknown_kernel", "name": "nope"}

    entry = SimpleNamespace(reason="factory", accessor=lambda: None)
    monkeypatch.setattr(kernels, "get_entry", lambda name: entry)
    with pytest.raises(HTTPException) as exc:
        kernels.post_kernels_pause("context", _="admin")
    assert exc.value.detail["error"] == "factory_only_no_canonical_instance"

    entry = SimpleNamespace(reason="", accessor=lambda: None)
    monkeypatch.setattr(kernels, "get_entry", lambda name: entry)
    with pytest.raises(HTTPException) as exc:
        kernels.post_kernels_resume("memory", _="admin")
    assert exc.value.status_code == 409
    assert "无法恢复" in exc.value.detail["reason"]

    class _Inst:
        lifecycle = SimpleNamespace(value="paused")

        def pause(self):
            raise kernels.KernelStateError("already paused")

        def resume(self):
            self.lifecycle = SimpleNamespace(value="ready")

    inst = _Inst()
    entry = SimpleNamespace(reason="", accessor=lambda: inst)
    monkeypatch.setattr(kernels, "get_entry", lambda name: entry)
    with pytest.raises(HTTPException) as exc:
        kernels.post_kernels_pause("memory", _="admin")
    assert exc.value.detail["error"] == "illegal_state_transition"
    assert exc.value.detail["current"] == "paused"
    assert kernels.post_kernels_resume("memory", _="admin") == {
        "name": "memory", "lifecycle": "ready", "resumed": True,
    }


# ---------------------------------------------------------- plugins lifecycle
def test_plugin_lifecycle_single_authority():
    from src.plugins.manager import PluginManager
    from src.plugins.base import PluginBaseStatus

    assert "_lifecycle_plugin" in _src("src/plugins/manager.py")
    mgr = PluginManager.__new__(PluginManager)
    mgr._plugins = {}
    mgr._status = {}
    mgr._errors = {}
    mgr._save_state = lambda: None
    assert asyncio.run(mgr.initialize_plugin("ghost")) is False
    assert asyncio.run(mgr.stop_plugin("ghost")) is False

    calls = []

    class _Plugin:
        status = PluginBaseStatus.LOADED
        error = None

        async def initialize(self):
            calls.append("initialize")

        async def start(self):
            calls.append("start")

        async def stop(self):
            calls.append("stop")

    plugin = _Plugin()
    mgr._plugins["p"] = plugin
    assert asyncio.run(mgr.start_plugin("p")) is True
    assert calls == ["initialize", "start"]
    assert mgr._status["p"] is PluginBaseStatus.STARTED
    assert plugin.started_at > 0
    assert asyncio.run(mgr.stop_plugin("p")) is True
    assert mgr._status["p"] is PluginBaseStatus.STOPPED
    assert plugin.stopped_at > 0

    class _Bad:
        status = PluginBaseStatus.INITIALIZED
        error = None

        async def initialize(self):
            raise RuntimeError("boom")

    mgr._plugins["bad"] = _Bad()
    assert asyncio.run(mgr.initialize_plugin("bad")) is False
    assert mgr._status["bad"] is PluginBaseStatus.ERROR
    assert "bad" in mgr._errors


# ---------------------------------------------------------- artifacts cli
def test_artifacts_cli_single_authority(capsys):
    from src.artifacts import cli

    assert "_cmd_by_key" in _src("src/artifacts/cli.py")

    class _Index:
        def artifacts_for_execution(self, key, latest_only=True):
            assert key == "e1" and latest_only is True
            return []

        def artifacts_for_goal(self, key, latest_only=True):
            assert key == "g1" and latest_only is False
            return []

    args = SimpleNamespace(execution_id="e1", all_versions=False, as_json=True)
    assert cli._cmd_execution(_Index(), args) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload == {
        "command": "execution", "execution_id": "e1",
        "all_versions": False, "artifacts": [],
    }
    args = SimpleNamespace(goal_id="g1", all_versions=True, as_json=False)
    assert cli._cmd_goal(_Index(), args) == 0
    assert "目标 g1 没有产物记录" in capsys.readouterr().out


# ---------------------------------------------------------- personal_context
def test_personal_context_kernel_delete_single_authority():
    text = _src("src/ai/personal_context.py")
    assert "_delete_kernel(" in text
    assert text.count("内核记忆删除失败") == 1


# ---------------------------------------------------------- router record
def test_router_record_single_authority():
    from src.model_gateway.router import SmartRouter

    assert "_record_outcome" in _src("src/model_gateway/router.py")
    router = SmartRouter.__new__(SmartRouter)
    seen = []
    router._circuit_breakers = {
        "m": SimpleNamespace(
            record_success=lambda: seen.append("ok"),
            record_failure=lambda: seen.append("bad"),
        )
    }
    router._load_counters = {"m": 2}
    router.record_success("m")
    router.record_failure("m")
    router.record_failure("m")
    assert seen == ["ok", "bad", "bad"]
    assert router._load_counters["m"] == 0
    router.record_success("unknown")


# ---------------------------------------------------------- builder hooks
def test_builder_hooks_single_authority():
    from src.pipelines.builder import PipelineBuilder

    assert "_register_hook" in _src("src/pipelines/builder.py")
    builder = PipelineBuilder.__new__(PipelineBuilder)
    registered = []
    builder._hooks = SimpleNamespace(
        on_start=lambda cb: registered.append(("on_start", cb)),
        on_stage_start=lambda cb: registered.append(("on_stage_start", cb)),
        on_stage_end=lambda cb: registered.append(("on_stage_end", cb)),
        on_end=lambda cb: registered.append(("on_end", cb)),
        on_error=lambda cb: registered.append(("on_error", cb)),
    )
    cb = lambda *a: None  # noqa: E731
    for name in ("on_start", "on_stage_start", "on_stage_end", "on_end", "on_error"):
        assert getattr(builder, name)(cb) is builder
    assert [name for name, _ in registered] == [
        "on_start", "on_stage_start", "on_stage_end", "on_end", "on_error",
    ]


# ---------------------------------------------------------- pii detect
def test_pii_detect_single_authority():
    from src.knowledge.pii import KnowledgePiiPolicy, PIIType

    assert "_detect_regex" in _src("src/knowledge/pii.py")
    detector = KnowledgePiiPolicy()
    email = detector._detect_email("mail me at a@b.example please")
    assert email.pii_type is PIIType.EMAIL and email.detected
    assert email.matches == ["a@b.example"]
    assert detector._detect_id_card("no id here").detected is False
    assert detector._detect_credit_card("no card").pii_type is PIIType.CREDIT_CARD
    assert detector._detect_address("no address").pii_type is PIIType.ADDRESS


# ---------------------------------------------------------- encryption / sanitizer / x
def test_oaep_and_encode_and_x_single_authority():
    assert _src("src/security/encryption.py").count("padding.OAEP(") == 1
    from src.security.input_sanitizer import XssGuard

    sanitizer = XssGuard()
    assert sanitizer.encode_for_attribute('<a href="x">') == (
        sanitizer.encode_for_html('<a href="x">')
    )
    assert "return self.encode_for_html" in _src("src/security/input_sanitizer.py")

    from src.ai.tools.x_tools import x_search_recent, x_user_timeline

    assert x_search_recent("q") == x_user_timeline("u")
    assert x_search_recent("q")["status"] == "not_available"
    assert _src("src/ai/tools/x_tools.py").count("_fail(") == 1


# ---------------------------------------------------------- chat / avatar / a2a
def test_turn_hook_notify_push_single_authority():
    assert "_call_turn_hook" in _src("src/gateway/chat.py")
    from src.gateway.chat import _begin_turn, _end_turn

    calls = []
    assistant = SimpleNamespace(
        begin_turn=lambda: calls.append("begin"),
        end_turn=lambda: calls.append("end"),
    )
    _begin_turn(assistant)
    _end_turn(assistant)
    _begin_turn(SimpleNamespace())
    assert calls == ["begin", "end"]

    assert "_notify_source_event" in _src("src/avatar_state_adapters.py")
    assert "_push_topic" in _src("src/gateway/a2a.py")


# ---------------------------------------------------------- crosscutting / compliance
def test_signal_consume_and_framework_toggle_single_authority():
    from src.kernels import _crosscutting as cc

    assert "_consume_signal" in _src("src/kernels/_crosscutting.py")
    cc.mark_action_denied("no")
    assert cc._consume_denial() == "no"
    assert cc._consume_denial() is None
    cc.mark_action_failed("bad")
    assert cc._consume_failure() == "bad"
    assert cc._consume_failure() is None

    from src.compliance.registry import ComplianceFramework, ComplianceRegistry

    assert "_set_framework" in _src("src/compliance/registry.py")
    registry = ComplianceRegistry()
    framework = next(iter(ComplianceFramework))
    registry.register_framework(framework)
    assert registry.is_framework_active(framework) is True
    registry.unregister_framework(framework)
    assert registry.is_framework_active(framework) is False


# ---------------------------------------------------------- principals store write side
def test_principals_store_write_single_authority(tmp_path):
    from src.common.atomic_write import (
        delete_principal_record,
        get_principal_record,
        load_principals_store,
        put_principal_record,
        save_principals_store,
    )

    path = tmp_path / "store.json"
    save_principals_store(path, {"version": 1, "principals": {}})
    put_principal_record(path, "alice", {"enabled": True},
                         label="TOTP ", error_type=ValueError)
    assert get_principal_record(
        path, "alice", {"enabled": False},
        label="TOTP ", error_type=ValueError) == {"enabled": True}
    assert get_principal_record(
        path, "bob", {"enabled": False},
        label="TOTP ", error_type=ValueError) == {"enabled": False}
    assert delete_principal_record(
        path, "alice", label="TOTP ", error_type=ValueError) is True
    assert delete_principal_record(
        path, "alice", label="TOTP ", error_type=ValueError) is False
    assert load_principals_store(
        path, label="TOTP ", error_type=ValueError)["principals"] == {}

    def _boom(message):
        return RuntimeError(message)

    blocker = tmp_path / "blocker"
    blocker.write_text("x")
    with pytest.raises(RuntimeError, match="无法保存"):
        save_principals_store(
            blocker / "x.json", {}, error_type=_boom,
            error_label=" TOTP")

    for rel in ("src/gateway/totp.py", "src/voice/voiceprint.py"):
        text = _src(rel)
        assert "save_principals_store" in text
        assert "get_principal_record" in text
        assert "put_principal_record" in text
        assert "delete_principal_record" in text
        assert 'data["principals"]' not in text


# ---------------------------------------------------------- totp rate limit wiring
def test_totp_rate_limit_wired(monkeypatch, tmp_path):
    import src.gateway.totp as totp
    from fastapi import HTTPException

    monkeypatch.setenv(totp.TOTP_STORE_ENV, str(tmp_path / "totp.json"))
    monkeypatch.setenv(totp.TOTP_KEY_ENV, str(tmp_path / "totp.key"))
    totp.reset_rate_limit()
    record = totp._empty_record()
    record["enabled"] = True
    record["secret_enc"] = totp._encrypt_secret("alice", "JBSWY3DPEHPK3PXP")
    totp._put_record("alice", record)
    monkeypatch.setattr(totp, "verify_totp_code", lambda *a, **k: None)
    for _ in range(totp.ATTEMPT_LIMIT):
        with pytest.raises(totp.TotpError):
            totp.verify_login_second_factor("alice", "000000")
    with pytest.raises(HTTPException) as exc:
        totp.verify_login_second_factor("alice", "000000")
    assert exc.value.status_code == 429
    assert exc.value.detail["code"] == "TOTP_RATE_LIMITED"
    totp.reset_rate_limit()
