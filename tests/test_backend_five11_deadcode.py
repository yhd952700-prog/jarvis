"""backend-five11 分片D：死码删除 + 重复判定单权威负测/等价测。

覆盖：env_parse（数值/开关/NO_PROXY）、notify_text._shorten、
atomic_write_json、hwm_counter、redact_secrets 再导出、
integrations 限流重试、balanced_json 真死删除。
"""
from __future__ import annotations

import importlib
import json
import logging
import threading

import pytest


# ── env_parse ─────────────────────────────────────────────────────────────

@pytest.mark.parametrize(
    "value,expected",
    [(None, True), ("", True), ("  ", True), ("1", True), ("true", True),
     ("yes", True), ("0", False), ("false", False), ("no", False),
     ("off", False), (" OFF ", False), ("False", False)],
)
def test_env_flag_matrix(monkeypatch, value, expected):
    from src.common.env_parse import env_flag

    if value is None:
        monkeypatch.delenv("JARVIS_TEST_FLAG_X", raising=False)
    else:
        monkeypatch.setenv("JARVIS_TEST_FLAG_X", value)
    assert env_flag("JARVIS_TEST_FLAG_X") is expected
    assert env_flag("JARVIS_TEST_FLAG_X", default=False) is (
        expected if value and value.strip() else False
    )


def test_env_numeric_fallback(monkeypatch):
    from src.common.env_parse import env_float, env_int

    monkeypatch.delenv("JARVIS_TEST_NUM_X", raising=False)
    assert env_int("JARVIS_TEST_NUM_X", 7) == 7
    assert env_float("JARVIS_TEST_NUM_X", 1.5) == 1.5
    monkeypatch.setenv("JARVIS_TEST_NUM_X", " 42 ")
    assert env_int("JARVIS_TEST_NUM_X", 7) == 42
    monkeypatch.setenv("JARVIS_TEST_NUM_X", "not-a-number")
    assert env_int("JARVIS_TEST_NUM_X", 7) == 7
    assert env_float("JARVIS_TEST_NUM_X", 1.5) == 1.5
    monkeypatch.setenv("JARVIS_TEST_NUM_X", "")
    assert env_int("JARVIS_TEST_NUM_X", 7) == 7


def test_migrated_flag_sites_equivalent(monkeypatch):
    from src.common.disk_pressure import pressure_enabled
    from src.gateway.memory_watchdog import watchdog_enabled
    from src.integrations.openclaw.utf16_slice import utf16_slice_enabled
    from src.integrations.rakazo.email_typo import email_typo_enabled
    from src.knowledge.embedding import local_embedding_fallback_enabled

    sites = [
        ("JARVIS_DISK_PRESSURE_ENABLED", pressure_enabled),
        ("JARVIS_MEMORY_WATCHDOG", watchdog_enabled),
        ("JARVIS_OPENCLAW_UTF16_SLICE_ENABLED", utf16_slice_enabled),
        ("JARVIS_RAKAZO_EMAIL_TYPO_ENABLED", email_typo_enabled),
        ("JARVIS_KNOWLEDGE_LOCAL_FALLBACK", local_embedding_fallback_enabled),
    ]
    for env, fn in sites:
        monkeypatch.delenv(env, raising=False)
        assert fn() is True, env
        monkeypatch.setenv(env, "0")
        assert fn() is False, env
        monkeypatch.setenv(env, "")
        assert fn() is True, env


def test_data_retention_flag_semantics_kept_separate(monkeypatch):
    # retention 判定已迁 TS 核心：Python 不再有 _env_flag，原始 env
    # 形状（含显式空串）原样交给核心判定，不在 Python 侧回落默认；
    # 通用 env_flag 空串回落默认的语义与之刻意不同。
    from src.common.env_parse import env_flag
    from src import data_retention

    assert not hasattr(data_retention, "_env_flag")
    monkeypatch.setenv("JARVIS_TEST_RETENTION_X", "")
    assert env_flag("JARVIS_TEST_RETENTION_X", True) is True
    monkeypatch.setenv(data_retention.ENV_ENABLED, "")
    seen = {}

    class _Core:
        def call(self, method, space_id, params):
            seen.update(method=method, params=params)
            return {"enabled": False, "conversation_days": "365",
                    "knowledge_days": "365", "workflow_days": "365",
                    "brief_days": "365", "max_delete": "10000"}

    settings = data_retention.retention_settings(client=_Core())
    assert seen["params"]["env"][data_retention.ENV_ENABLED] == ""
    assert settings["enabled"] is False


def test_sanitize_no_proxy(monkeypatch):
    from src.common.env_parse import sanitize_no_proxy_env
    from src.media.providers import _sanitize_no_proxy as media_sanitize
    from src.voice.stt import _sanitize_no_proxy as stt_sanitize

    assert media_sanitize is sanitize_no_proxy_env
    assert stt_sanitize is sanitize_no_proxy_env
    monkeypatch.setenv("NO_PROXY", "localhost,[fd8b::1],127.0.0.1")
    monkeypatch.setenv("no_proxy", "example.com")
    sanitize_no_proxy_env()
    import os

    assert os.environ["NO_PROXY"] == "localhost,fd8b::1,127.0.0.1"  # bracket rewritten, bypass kept (proxy-check-b)
    assert os.environ["no_proxy"] == "example.com"  # 无变化不回写


# ── notify_text ───────────────────────────────────────────────────────────

def test_shorten_single_authority():
    from src.tasks import alert_push, approval_push, goal_notify
    from src.tasks.notify_text import shorten_text

    assert alert_push._shorten is shorten_text
    assert approval_push._shorten is shorten_text
    assert shorten_text("  a   b  c ", 10) == "a b c"
    assert shorten_text("abcdef", 4) == "abc…"
    assert shorten_text(None, 4) == ""
    assert shorten_text("ab cd", 4) == "ab…"
    assert goal_notify._shorten("x" * 100) == shorten_text("x" * 100, 60)


# ── atomic_write_json ─────────────────────────────────────────────────────

def test_atomic_write_json_format_and_wrappers(tmp_path):
    from src.common.atomic_write import atomic_write_json
    from src.gateway.skill_runtime import _atomic_write
    from src.kernels.plugin import _atomic_write_json as plugin_write
    from src.mcp_client.store import _atomic_write_json as mcp_write
    from src.upgrade.orchestrator import _atomic_write_json as orch_write

    assert plugin_write is atomic_write_json
    target = tmp_path / "sub" / "state.json"
    atomic_write_json(target, {"b": "中文", "a": 1})
    assert target.read_text(encoding="utf-8") == json.dumps(
        {"b": "中文", "a": 1}, ensure_ascii=False, indent=2
    )
    mcp_target = tmp_path / "mcp.json"
    mcp_write(mcp_target, {"servers": []})
    assert mcp_target.read_text(encoding="utf-8").endswith("}\n")
    orch_target = tmp_path / "journal.json"
    orch_write(orch_target, {"step": 1})
    assert json.loads(orch_target.read_text(encoding="utf-8")) == {"step": 1}
    skill_target = tmp_path / "skill.json"
    _atomic_write(str(skill_target), {"ok": True})
    assert json.loads(skill_target.read_text(encoding="utf-8")) == {"ok": True}


def test_atomic_write_json_failure_keeps_old_file(tmp_path):
    from src.common.atomic_write import atomic_write_json

    target = tmp_path / "state.json"
    target.write_text('{"old": 1}', encoding="utf-8")
    with pytest.raises((TypeError, ValueError)):
        atomic_write_json(target, {"bad": object()})
    assert target.read_text(encoding="utf-8") == '{"old": 1}'


# ── hwm_counter + redact_secrets ──────────────────────────────────────────

def test_hwm_load_save_monotonic_fail_open(tmp_path):
    from src.security.hwm_counter import load_hwm, save_hwm

    logger = logging.getLogger("test.hwm")
    path = str(tmp_path / "hwm.json")
    lock = threading.RLock()
    assert load_hwm(None, logger) == 0
    assert load_hwm(path, logger) == 0  # missing -> 0
    assert save_hwm(path, 5, lock, logger) == 5
    assert load_hwm(path, logger) == 5
    assert save_hwm(path, 3, lock, logger) == 5  # monotonic: never smaller
    assert load_hwm(path, logger) == 5
    (tmp_path / "hwm.json").write_text("not json", encoding="utf-8")
    assert load_hwm(path, logger) == 0  # fail-open
    assert save_hwm(None, 9, lock, logger) == 9


def test_redact_secrets_single_authority():
    from src.common.redaction import redact_secrets as authority
    from src.security.audit_logger import redact_secrets as reexport

    assert reexport is authority
    out = authority({"api_key": "sk-x", "note": "y" * 600, "n": 1})
    assert out["api_key"] == "[REDACTED]"
    assert out["note"] == "y" * 128 + "...[truncated]"
    assert out["n"] == 1
    assert authority({}) == {}


# ── integrations rate-limit retry ─────────────────────────────────────────

def _github_adapter(max_retries=3):
    from src.integrations.base_adapter import AuthType, IntegrationConfig
    from src.integrations.github_adapter import GitHubAdapter

    return GitHubAdapter(IntegrationConfig(
        name="github-test", base_url="https://api.github.com/",
        auth_type=AuthType.BEARER_TOKEN, access_token="x",
        max_retries=max_retries,
    ))


def test_adapter_retry_then_success(monkeypatch):
    from src.integrations import base_adapter
    from src.integrations.base_adapter import RateLimitError

    sleeps = []
    monkeypatch.setattr(base_adapter.time, "sleep", sleeps.append)
    adapter = _github_adapter()
    calls = {"n": 0}

    def flaky(method, path, params, json_body):
        calls["n"] += 1
        if calls["n"] < 3:
            raise RateLimitError("slow", retry_after=999)
        return {"ok": True}

    adapter._make_request = flaky
    assert adapter._api_call("GET", "user") == {"ok": True}
    assert calls["n"] == 3
    assert sleeps == [60, 60]  # retry_after capped at 60


def test_adapter_retry_exhausted_and_backoff(monkeypatch):
    from src.integrations import base_adapter
    from src.integrations.base_adapter import RateLimitError

    sleeps = []
    monkeypatch.setattr(base_adapter.time, "sleep", sleeps.append)
    adapter = _github_adapter(max_retries=2)

    def always_limited(method, path, params, json_body):
        raise RateLimitError("slow", retry_after=0)

    adapter._make_request = always_limited
    with pytest.raises(RateLimitError):
        adapter._api_call("GET", "user")
    assert sleeps == [1, 2]  # 2**0, 2**1 exponential backoff


def test_adapter_non_rate_limit_not_retried(monkeypatch):
    from src.integrations import base_adapter

    sleeps = []
    monkeypatch.setattr(base_adapter.time, "sleep", sleeps.append)
    adapter = _github_adapter()
    calls = {"n": 0}

    def boom(method, path, params, json_body):
        calls["n"] += 1
        raise ValueError("nope")

    adapter._make_request = boom
    with pytest.raises(ValueError):
        adapter._api_call("GET", "user")
    assert calls["n"] == 1
    assert sleeps == []


# ── balanced_json dead-module deletion ────────────────────────────────────

def test_balanced_json_deleted_parse_authority_alive():
    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("src.integrations.openclaw.balanced_json")
    import src.integrations.openclaw as openclaw_pkg

    assert not any("balanced" in name for name in openclaw_pkg.__all__)
    from src.ai.llm_support import parse_json_payload

    # 活权威语义：先扫数组再扫对象（与已删 balanced_json 的
    # delimiter-first 不同，正是删死留活、不换语义的理由）。
    assert parse_json_payload('prose {"a": [1, 2]} tail') == [1, 2]
    assert parse_json_payload('prose {"a": 1} tail') == {"a": 1}
    assert parse_json_payload('```json\n{"b": 1}\n```') == {"b": 1}
    with pytest.raises(ValueError):
        parse_json_payload("no json here")
