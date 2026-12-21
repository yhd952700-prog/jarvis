"""Dual-engine model discovery core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.model_discovery import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.model_discovery as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


class _Resp:
    def __init__(self, status_code=200, data=None):
        self.status_code = status_code
        self._data = data
        self.text = ""

    def json(self):
        return self._data


def test_fetch_through_ts_core(ts_core, monkeypatch):
    import src.ai.model_discovery as md

    seen = {}

    def fake_http(method, url, headers=None, timeout=None,
                  follow_redirects=None):
        seen.update(url=url, headers=headers, timeout=timeout)
        return _Resp(200, {"data": [{"id": " m1 "}, {"id": "m1"},
                                    {"id": ""}, {"x": 1}, "junk"]})

    monkeypatch.setattr(md, "http_request", fake_http)
    monkeypatch.setattr(md, "assert_safe_runtime_target",
                        lambda *a, **k: None)
    monkeypatch.setattr(md, "request_uses_proxy", lambda url: False)
    result = md.fetch_model_list("openai", None, "sk-test", timeout=99)
    assert result == {"ok": True, "reason": "", "detail": "",
                      "models": ["m1"],
                      "endpoint": "https://api.openai.com/v1/models"}
    assert seen["headers"] == {"Authorization": "Bearer sk-test"}
    assert seen["timeout"] == 20.0


def test_unknown_provider_and_empty_ollama(ts_core, monkeypatch):
    import src.ai.model_discovery as md

    result = md.fetch_model_list("totally-unknown", "https://example.com/v1")
    assert result["ok"] is False
    assert result["reason"] == "unsupported"
    assert result["manual"] is True
    assert result["models"] == []

    monkeypatch.setattr(
        md, "http_request",
        lambda *a, **k: _Resp(200, {"models": []}))
    monkeypatch.setattr(md, "assert_safe_runtime_target",
                        lambda *a, **k: None)
    monkeypatch.setattr(md, "request_uses_proxy", lambda url: False)
    result = md.fetch_model_list("ollama", "http://127.0.0.1:11434")
    assert result["reason"] == "local_model_missing"


def test_core_unavailable_fails_closed_manual(monkeypatch):
    import src.ai.model_discovery as md
    import src.dual_engine.model_discovery as contract
    from src.dual_engine.computer import SidecarUnavailableError

    class _Down:
        def call(self, *a, **k):
            raise SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", lambda: _Down())
    called = []
    monkeypatch.setattr(md, "http_request",
                        lambda *a, **k: called.append(1))
    result = md.fetch_model_list("openai", None, "sk-test")
    assert result["ok"] is False
    assert result["reason"] == "core_unavailable"
    assert result["manual"] is True
    assert result["models"] == []
    assert called == []
