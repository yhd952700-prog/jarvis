"""Dual-engine briefing speech core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.briefing_speech as contract

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_speech_through_ts_core(ts_core):
    from src.tasks.briefing_speech import speech_text, split_speech_chunks

    assert speech_text("# 今日\n\n- [详情](https://example.com/x) 见**报告**。") \
        == "今日 详情 见报告。"
    assert speech_text(None) == ""
    assert split_speech_chunks("一句话。" * 40)[0].count("一句话") == 30
    assert split_speech_chunks("abcdef", 2) == ["ab", "cd", "ef"]
    assert split_speech_chunks("   ", 2) == []
    assert split_speech_chunks("ab", 4.5) == ["ab"]
    with pytest.raises(TypeError):
        split_speech_chunks("abcdef", 4.5)
    with pytest.raises(TypeError):
        split_speech_chunks("ab", "4")
    with pytest.raises(ValueError, match="max_chars"):
        split_speech_chunks("ab", 0)


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.briefing_speech as contract
    from src.dual_engine.computer import SidecarUnavailableError
    from src.tasks.briefing_speech import speech_text, split_speech_chunks

    class _Down:
        def call(self, *a, **k):
            raise SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", lambda: _Down())
    with pytest.raises(RuntimeError):
        speech_text("简报")
    with pytest.raises(RuntimeError):
        split_speech_chunks("简报。")
