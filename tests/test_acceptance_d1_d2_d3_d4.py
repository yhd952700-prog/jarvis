"""验收缺陷 D1/D2/D3/D4 回归（2026-12-15 真实 AI 逐项验收）。

D1 onboard 保存时 SSRF 校验与运行时 net_guard 同源 + env 迁移；
D2 Memory entries 与对话召回同源；D4 browser/web.search 默认给模型；
D3 语音模型下载失败人话 503。
"""
from __future__ import annotations

import socket
import sys
import types

import pytest
from fastapi import HTTPException

import src.ai.model_config as model_config_module
from src.ai.model_config import (
    env_model_configured,
    get_model_config_store,
    migrate_env_config_to_store,
)
from src.gateway.models import _assert_url_allowed


def _fake_dns(monkeypatch, mapping):
    def fake_getaddrinfo(host, port, family=0, type=0, proto=0, flags=0):
        ip = mapping[host]
        return [(socket.AF_INET, type or socket.SOCK_STREAM,
                 proto or socket.IPPROTO_TCP, "", (ip, port))]

    monkeypatch.setattr(socket, "getaddrinfo", fake_getaddrinfo)
    for var in ("http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY",
                "all_proxy", "ALL_PROXY"):
        monkeypatch.delenv(var, raising=False)


# ---------------------------------------------------------------- D1
class TestD1SaveTimeGuard:
    def test_trusted_vendor_in_benchmark_range_allowed(self, monkeypatch):
        # 验收现场：api.deepseek.com 解析进 198.18.0.0/15 假 IP 段。
        _fake_dns(monkeypatch, {"api.deepseek.com": "198.18.238.208"})
        assert _assert_url_allowed(
            "https://api.deepseek.com/v1", allow_private=False
        ) == "https://api.deepseek.com/v1"

    def test_untrusted_host_in_benchmark_range_denied_with_hint(self, monkeypatch):
        _fake_dns(monkeypatch, {"evil.example.com": "198.18.1.2"})
        with pytest.raises(HTTPException) as exc:
            _assert_url_allowed("https://evil.example.com/v1", allow_private=False)
        assert exc.value.status_code == 400
        assert "白名单" in str(exc.value.detail)

    def test_trusted_name_resolving_to_private_still_denied(self, monkeypatch):
        # A 类永远拦：可信域名被 DNS 劫持到内网也不能保存。
        _fake_dns(monkeypatch, {"api.deepseek.com": "192.168.1.10"})
        with pytest.raises(HTTPException):
            _assert_url_allowed("https://api.deepseek.com/v1", allow_private=False)

    def test_metadata_ip_literal_denied(self, monkeypatch):
        _fake_dns(monkeypatch, {"169.254.169.254": "169.254.169.254"})
        with pytest.raises(HTTPException):
            _assert_url_allowed(
                "http://169.254.169.254/latest", allow_private=False
            )

    def test_proxied_domain_skips_local_dns(self, monkeypatch):
        def boom(*args, **kwargs):
            raise AssertionError("proxied domain must not resolve locally")

        monkeypatch.setattr(socket, "getaddrinfo", boom)
        monkeypatch.setenv("https_proxy", "http://127.0.0.1:7890")
        monkeypatch.setenv("no_proxy", "localhost")
        assert _assert_url_allowed(
            "https://api.deepseek.com/v1", allow_private=False
        ) == "https://api.deepseek.com/v1"

    def test_proxied_ip_literal_still_checked(self, monkeypatch):
        _fake_dns(monkeypatch, {"10.0.0.5": "10.0.0.5"})
        monkeypatch.setenv("https_proxy", "http://127.0.0.1:7890")
        with pytest.raises(HTTPException):
            _assert_url_allowed("https://10.0.0.5/v1", allow_private=False)


class TestD1EnvMigration:
    def _env(self, monkeypatch, provider=None, model=None):
        monkeypatch.setenv(model_config_module.MODEL_CONFIG_MIGRATE_ENV, "1")
        if provider is None:
            monkeypatch.delenv("AI_PROVIDER_TYPE", raising=False)
            monkeypatch.delenv("AI_PROVIDER_MODEL", raising=False)
        else:
            monkeypatch.setenv("AI_PROVIDER_TYPE", provider)
            monkeypatch.setenv("AI_PROVIDER_MODEL", model)

    def test_no_config_boot_does_not_block_later_env_boot(self, monkeypatch):
        store = get_model_config_store()
        self._env(monkeypatch)  # 第一阶段：无 env 启动
        result = migrate_env_config_to_store(store)
        assert result and result["reason"] == "no_legacy_config"
        assert store.list_models() == []

        self._env(monkeypatch, "deepseek", "deepseek-chat")  # 第二阶段带 env
        result = migrate_env_config_to_store(store)
        assert result and result["migrated"] is True
        listed = store.list_models()
        assert len(listed) == 1
        assert listed[0]["provider"] == "deepseek"
        assert listed[0]["enabled"] is True

    def test_legacy_marker_with_empty_store_heals(self, monkeypatch):
        store = get_model_config_store()
        conn = store._connect()
        conn.execute(
            "INSERT OR REPLACE INTO ai_model_config_meta (key, value)"
            " VALUES ('env_config_migrated', '1')"
        )
        conn.commit()
        self._env(monkeypatch, "deepseek", "deepseek-chat")
        result = migrate_env_config_to_store(store)
        assert result and result["migrated"] is True
        assert len(store.list_models()) == 1

    def test_env_model_configured(self, monkeypatch):
        self._env(monkeypatch)
        assert env_model_configured() is False
        self._env(monkeypatch, "deepseek", "deepseek-chat")
        assert env_model_configured() is True
        self._env(monkeypatch, "mock", "mock-model")
        assert env_model_configured() is False


# ---------------------------------------------------------------- D2
@pytest.fixture
def memory_db(tmp_path, monkeypatch):
    monkeypatch.setenv(
        "JARVIS_ACCOUNT_MEMORY_DB", str(tmp_path / "account_memory.sqlite3")
    )
    return tmp_path


class TestD2MemoryRecallSameSource:
    def test_recall_finds_entry_by_question(self, memory_db):
        from src.gateway.account_memory import (
            recall_entries_for_owners,
            record_entry_for_owner,
        )

        record_entry_for_owner(
            "owner", "验收暗号是 AI验收记忆-7e2ffd，主人喜欢用中文汇报。",
            source="user",
        )
        hits = recall_entries_for_owners(["owner"], "我的验收暗号是什么？")
        assert len(hits) == 1
        assert "AI验收记忆-7e2ffd" in hits[0]["text"]
        # 别人的条目不召回。
        assert recall_entries_for_owners(["someone-else"], "验收暗号") == []

    def test_search_memory_tool_reads_entries(self, memory_db):
        from src.ai.tools.kernel_tools import make_tools
        from src.gateway.account_memory import record_entry_for_owner

        record_entry_for_owner(
            "owner", "验收暗号是 AI验收记忆-7e2ffd。", source="user"
        )
        tools = {tool.name: tool for tool in make_tools("user-owner")}
        result = tools["search_memory"].fn(query="验收暗号")
        assert "AI验收记忆-7e2ffd" in result


# ---------------------------------------------------------------- D4
class TestD4BrowserAndSearchGivenToModel:
    def test_defaults_enabled_submit_stays_gated(self, tmp_path, monkeypatch):
        monkeypatch.setenv(
            "JARVIS_PRIVACY_SETTINGS_FILE", str(tmp_path / "privacy.json")
        )
        monkeypatch.delenv("JARVIS_WEB_RESEARCH", raising=False)
        from src.gateway.chat_tool_settings import is_chat_tool_enabled

        empty = str(tmp_path / "chat-tools.json")
        for tool_id in (
            "jarvis.web.search",
            "jarvis.browser.navigate",
            "jarvis.browser.read",
            "jarvis.browser.click",
            "jarvis.browser.fill",
        ):
            assert is_chat_tool_enabled(tool_id, path=empty) is True, tool_id
        assert is_chat_tool_enabled("jarvis.browser.submit", path=empty) is False

    def test_make_tools_includes_browser_and_search(self, tmp_path, monkeypatch):
        monkeypatch.setenv(
            "JARVIS_PRIVACY_SETTINGS_FILE", str(tmp_path / "privacy.json")
        )
        monkeypatch.delenv("JARVIS_WEB_RESEARCH", raising=False)
        from src.ai.tools.kernel_tools import make_tools

        names = {tool.name for tool in make_tools("user-owner")}
        assert {"web_search", "browser_navigate", "browser_read",
                "browser_click", "browser_fill"} <= names
        assert "browser_submit" not in names

    def test_explicit_disable_still_respected(self, tmp_path, monkeypatch):
        monkeypatch.setenv(
            "JARVIS_PRIVACY_SETTINGS_FILE", str(tmp_path / "privacy.json")
        )
        monkeypatch.delenv("JARVIS_WEB_RESEARCH", raising=False)
        from src.ai import web_research

        assert web_research.enabled() is True
        web_research.set_research_enabled(False)
        assert web_research.enabled() is False

    def test_browser_guard_blocks_internal_allows_public(self, monkeypatch):
        _fake_dns(monkeypatch, {"example.com": "198.18.10.20"})
        from src.ai.tools.browser_tools import BrowserError, _assert_browsable

        _assert_browsable("https://example.com/")  # B 类假 DNS 放行只读浏览
        with pytest.raises(BrowserError):
            _assert_browsable("http://169.254.169.254/latest/meta-data/")
        with pytest.raises(BrowserError):
            _assert_browsable("http://192.168.1.1/admin")


# ---------------------------------------------------------------- D3
class TestD3VoiceHumanError:
    def test_rate_limited_download_is_human_503(self, monkeypatch):
        fake = types.ModuleType("faster_whisper")

        class LocalEntryNotFoundError(Exception):
            pass

        def boom(*args, **kwargs):
            raise LocalEntryNotFoundError(
                "429 Too Many Requests for url https://huggingface.co/..."
            )

        fake.WhisperModel = boom
        monkeypatch.setitem(sys.modules, "faster_whisper", fake)
        from src.common.engines import EngineUnavailableError
        from src.voice.stt import transcribe_audio

        with pytest.raises(EngineUnavailableError) as exc:
            transcribe_audio(b"RIFF....WAVE", "recording.wav", "zh")
        assert "限流" in exc.value.detail
        assert "429" not in exc.value.detail
        assert "huggingface" not in exc.value.detail.lower()

    def test_offline_download_is_human_503(self):
        from src.voice.stt import _model_load_error

        err = _model_load_error(
            ConnectionError("Failed to establish a new connection"), "small"
        )
        assert "还没下载好" in err.detail
        assert "ConnectionError" not in err.detail


def test_browser_route_guard_aborts_internal_literal():
    from src.ai.tools.browser_tools import _route_guard

    class _Req:
        def __init__(self, url):
            self.url = url

    class _Route:
        def __init__(self, url):
            self.request = _Req(url)
            self.action = None

        def abort(self):
            self.action = "abort"

        def continue_(self):
            self.action = "continue"

    internal = _Route("http://169.254.169.254/latest/meta-data/")
    _route_guard(internal)
    assert internal.action == "abort"
    public = _Route("https://example.com/app.js")
    _route_guard(public)
    assert public.action == "continue"
    local = _Route("http://127.0.0.1:8000/app.js")
    _route_guard(local)
    assert local.action == "continue"
