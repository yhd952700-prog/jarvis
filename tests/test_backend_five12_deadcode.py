"""backend-five12 分片B：死码删除 + 重复判定单权威等价/负测。

十查口径（动态import/反射/配置/插件/事件/路由/迁移/外部兼容/
Worker定时/构建打包）：12 个私有函数全仓（src/tests/scripts/
examples/sidecar/docs/compliance/Jarvis-O/根配置）仅定义处出现，
无装饰器注册、无字符串引用，判定真死。重复组逐字等价收敛：
demo_seed / sherpa 探测 / full_authority / json loads+dumps+
json_safe / sha256 文本 / sandbox _extract_source / resilience
装饰器 __call__；语义不同者刻意分离（workflow._dumps 的
default=str 回落、rate_limiter/fallback 的 __call__）。
"""
from __future__ import annotations

import ast
import hashlib
import pathlib
import sys
import types

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _top_level_names(rel: str) -> set:
    tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
    return {
        node.name
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }


# ── 真死私有函数删除（AST 核，不重型 import 网关模块） ─────────────

@pytest.mark.parametrize(
    "rel,name",
    [
        ("src/artifacts/report.py", "_fmt_paths"),
        ("src/computer/terminal/detection/patterns.py", "_check_sudo_stdin_guard"),
        ("src/computer/terminal/detection/patterns.py", "_approval_key_aliases"),
        ("src/gateway/owner_data.py", "_require_scope"),
        ("src/gateway/ai_management.py", "_verified_principal"),
        ("src/gateway/ai_management.py", "_goal_idempotency_get"),
        ("src/gateway/ai_management.py", "_goal_idempotency_put"),
        ("src/gateway/chat.py", "_next_stream_item"),
        ("src/gateway/recovery_handoff.py", "_current_user_sid"),
        ("src/kernels/execution/fence.py", "_record_fence_renew_failure"),
        ("src/voice/wake.py", "_reset_spotter_for_tests"),
        ("src/workbench/store.py", "_safe_avatar_id"),
    ],
)
def test_dead_private_functions_removed(rel, name):
    assert name not in _top_level_names(rel)


def test_dead_supporting_state_removed():
    patterns = (ROOT / "src/computer/terminal/detection/patterns.py").read_text(
        encoding="utf-8"
    )
    assert "_PATTERN_KEY_ALIASES" not in patterns
    assert "_REMOVED_PATTERN_KEY_ALIASES" not in patterns
    ai_mgmt = (ROOT / "src/gateway/ai_management.py").read_text(encoding="utf-8")
    assert "_GOAL_IDEMPOTENCY_CACHE" not in ai_mgmt
    assert "GOAL_IDEMPOTENCY_TTL_SECONDS" not in ai_mgmt
    recovery = (ROOT / "src/gateway/recovery_handoff.py").read_text(encoding="utf-8")
    assert "current_user_sid," not in recovery


def test_registry_price_no_unreachable_tail():
    # five13 起两处委托 def 收敛为别名导入（唯一权威本体），无 def 即无尾巴。
    for rel in ("src/ai/auto_pick.py", "src/ai/model_router.py"):
        tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
        assert not any(
            isinstance(n, ast.FunctionDef) and n.name == "_registry_price"
            for n in tree.body
        ), rel
    from src.ai.auto_pick import _registry_price as auto_price
    from src.ai.model_router import _registry_price as router_price

    assert auto_price(None) is None
    assert router_price("") is None
    assert auto_price("no-such-model-xyz") is None
    assert router_price("no-such-model-xyz") is None


# ── demo seed 单权威（env_parse，精确 "1" 语义不变） ───────────────

@pytest.mark.parametrize(
    "value,expected",
    [(None, False), ("", False), ("1", True), ("true", False),
     (" 1", False), ("01", False), ("0", False)],
)
def test_demo_seed_exact(monkeypatch, value, expected):
    from src.common.env_parse import demo_seed_enabled

    if value is None:
        monkeypatch.delenv("JARVIS_DEMO_SEED", raising=False)
    else:
        monkeypatch.setenv("JARVIS_DEMO_SEED", value)
    monkeypatch.delenv("LIUHAO_DEMO_SEED", raising=False)
    assert demo_seed_enabled() is expected


def test_demo_seed_legacy_name_not_merged(monkeypatch):
    """旧名回退是 env_compat 的事，本权威不擅自放宽（行为不变）。"""
    from src.common.env_parse import demo_seed_enabled

    monkeypatch.delenv("JARVIS_DEMO_SEED", raising=False)
    monkeypatch.setenv("LIUHAO_DEMO_SEED", "1")
    assert demo_seed_enabled() is False


def test_demo_seed_cli_aliases_are_authority():
    from src.cli import cost_commands, org_commands, solution_commands
    from src.common.env_parse import demo_seed_enabled

    assert cost_commands._demo_seed_enabled is demo_seed_enabled
    assert org_commands._demo_seed_enabled is demo_seed_enabled
    assert solution_commands._demo_seed_enabled is demo_seed_enabled


# ── sherpa 探测单权威 ─────────────────────────────────────────────

def test_sherpa_available_probe(monkeypatch):
    from src.voice.sherpa_probe import sherpa_available

    monkeypatch.setitem(sys.modules, "sherpa_onnx", types.ModuleType("sherpa_onnx"))
    assert sherpa_available() is True
    monkeypatch.setitem(sys.modules, "sherpa_onnx", None)
    assert sherpa_available() is False


def test_sherpa_aliases_are_authority():
    from src.voice import voiceprint, wake
    from src.voice.sherpa_probe import sherpa_available

    assert voiceprint._sherpa_available is sherpa_available
    assert wake._sherpa_available is sherpa_available


# ── full_authority 单权威（enablement，失败更严） ──────────────────

def test_full_authority_fail_closed(monkeypatch):
    import src.security.authority_mode as authority_mode
    from src.ai.host_command.enablement import full_authority

    monkeypatch.setattr(authority_mode, "is_full", lambda: True)
    assert full_authority() is True
    monkeypatch.setattr(authority_mode, "is_full", lambda: False)
    assert full_authority() is False

    def _boom():
        raise RuntimeError("authority unavailable")

    monkeypatch.setattr(authority_mode, "is_full", _boom)
    assert full_authority() is False


def test_full_authority_broker_alias_is_authority():
    from src.ai.host_command import broker, enablement

    assert broker._full_authority is enablement.full_authority
    assert enablement._full_authority is enablement.full_authority


# ── json_codec 单权威 ─────────────────────────────────────────────

@pytest.mark.parametrize(
    "text,fallback,expected",
    [
        (None, {"a": 1}, {"a": 1}),
        ("", [1], [1]),
        ("not json", "fb", "fb"),
        ('{"a": 1}', None, {"a": 1}),
        ("[1, 2]", None, [1, 2]),
        ("123", None, 123),
        (0, "fb", "fb"),
        (123, "fb", "fb"),
    ],
)
def test_loads_or_matrix(text, fallback, expected):
    from src.common.json_codec import loads_or

    assert loads_or(text, fallback) == expected


def test_dumps_json_and_workflow_separation():
    from src.common.json_codec import dumps_json
    from src.workflow.store import _dumps as workflow_dumps

    # pydantic-core 单引擎紧凑分隔（2026-12-31 orjson 移除），解析等价。
    assert dumps_json({"x": "中文"}) == '{"x":"中文"}'
    with pytest.raises(TypeError):
        dumps_json({"x": object()})
    # workflow._dumps 语义不同（default=str + 兜底），刻意不并入。
    assert workflow_dumps is not dumps_json
    assert "object" in workflow_dumps({"x": object()})


def test_json_safe_inputs_matrix():
    from src.common.json_codec import json_safe_inputs

    assert json_safe_inputs(None) == {}
    assert json_safe_inputs([1]) == {}
    assert json_safe_inputs({"a": 1, "b": "中文"}) == {"a": 1, "b": "中文"}
    out = json_safe_inputs({"x": object()})
    assert isinstance(out["x"], str)
    circular: dict = {}
    circular["self"] = circular
    out = json_safe_inputs(circular)
    assert isinstance(out["self"], str)


def test_json_aliases_are_authority():
    from src.common.json_codec import dumps_json, json_safe_inputs, loads_or
    from src.kernels.execution import _json_safe_inputs
    from src.model_hub.store import _loads as model_hub_loads
    from src.tasks.routines import _dumps as routines_dumps
    from src.tasks.routines import _loads as routines_loads
    from src.tasks.teach import _dumps as teach_dumps
    from src.tasks.teach import _loads as teach_loads
    from src.workflow.store import _loads as workflow_loads

    assert routines_loads is loads_or
    assert teach_loads is loads_or
    assert workflow_loads is loads_or
    assert model_hub_loads is loads_or
    assert routines_dumps is dumps_json
    assert teach_dumps is dumps_json
    assert _json_safe_inputs is json_safe_inputs
    # ai_management 静态方法别名：AST 核（避免重型 import）。
    tree = ast.parse(
        (ROOT / "src/gateway/ai_management.py").read_text(encoding="utf-8")
    )
    found = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Assign)
        and any(
            isinstance(t, ast.Name) and t.id == "_json_safe_inputs"
            for t in node.targets
        )
    ]
    assert found, "AIStateManager._json_safe_inputs alias missing"


# ── sha256 文本单权威 ─────────────────────────────────────────────

def test_sha256_text_vectors():
    from src.common.hash_chain import sha256_text

    assert sha256_text("") == hashlib.sha256(b"").hexdigest()
    assert sha256_text("中文") == hashlib.sha256("中文".encode("utf-8")).hexdigest()
    with pytest.raises(AttributeError):
        sha256_text(b"bytes-not-str")  # type: ignore[arg-type]


def test_sha256_aliases_are_authority():
    from src.ai.knowledge.service import _sha256 as knowledge_sha
    from src.automation.confirm import _sha256 as confirm_sha
    from src.common.hash_chain import sha256_text
    from src.desktop.diagnostics import _sha256 as diagnostics_sha
    from src.intel.scanner import _sha256 as scanner_sha

    assert knowledge_sha is sha256_text
    assert confirm_sha is sha256_text
    assert diagnostics_sha is sha256_text
    assert scanner_sha is sha256_text


# ── sandbox _extract_source 基类单权威 ────────────────────────────

@pytest.mark.parametrize(
    "command,expected",
    [
        ([], None),
        (["python"], None),
        (["python", "-c"], None),
        (["python", "-m", "mod"], None),
        (["python", "-c", "print(1)"], "print(1)"),
        (["python", "-c", "print(1)", "extra"], "print(1)"),
    ],
)
def test_extract_source_matrix(command, expected):
    from src.plugins.sandbox.backends.base import SandboxBackendBase

    assert SandboxBackendBase._extract_source(command) == expected


def test_extract_source_inherited_not_copied():
    from src.plugins.sandbox.backends.base import SandboxBackendBase
    from src.plugins.sandbox.backends.monty_backend import MontyBackend
    from src.plugins.sandbox.backends.restricted_python_backend import (
        RestrictedPythonBackend,
    )

    assert "_extract_source" not in MontyBackend.__dict__
    assert "_extract_source" not in RestrictedPythonBackend.__dict__
    assert MontyBackend._extract_source is SandboxBackendBase._extract_source


# ── resilience 装饰器 __call__ 单权威 ─────────────────────────────

def test_resilience_decorator_mixin():
    from src.resilience.bulkhead import Bulkhead
    from src.resilience.circuit_breaker import CircuitBreaker
    from src.resilience.decorator import CallDecoratorMixin
    from src.resilience.retry import Retry

    for cls in (Bulkhead, CircuitBreaker, Retry):
        assert issubclass(cls, CallDecoratorMixin)
        assert "__call__" not in cls.__dict__

    @Bulkhead()
    def add(a, b=2):
        """add doc"""
        return a + b

    assert add(1) == 3
    assert add.__name__ == "add"

    @CircuitBreaker()
    def boom():
        raise ValueError("nope")

    with pytest.raises(ValueError):
        boom()

    calls = {"n": 0}

    @Retry()
    def flaky():
        calls["n"] += 1
        return "ok"

    assert flaky() == "ok"
    assert calls["n"] == 1
