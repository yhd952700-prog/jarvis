"""budget-check-b guards: context_budget adapter shapes.

Probes before fix: configured=True read as window True,
10**30 accepted; summary crashed on bare string / non-dict
rows and rode container seq repr (secret) into the summary;
trim crashed raw on container/NaN window, read bool window
as 1, silently dropped bare-string history, and rode a
container role into provider messages.
"""
import os

import pytest

from src.ai.context_budget import (
    deterministic_summary,
    resolve_context_window,
    trim_history,
)


@pytest.fixture(autouse=True)
def _no_env(monkeypatch):
    monkeypatch.delenv("JARVIS_CONTEXT_WINDOW", raising=False)


def test_configured_window_judged():
    assert resolve_context_window(configured=True)[1] != "config"
    assert resolve_context_window(configured=10**30)[1] != "config"
    assert resolve_context_window(configured=128000) == (128000, "config")
    assert resolve_context_window(
        provider={"x": "SECRET"}, model=["SECRET"]) == (8192, "default")


def test_summary_garbage_rows_and_seq():
    assert deterministic_summary("预算三百元。") == ""
    out = deterministic_summary(
        [123, None, {"seq": {"k": "SECRET"}, "content": "预算三百元。"}])
    assert "SECRET" not in out and "预算三百元" in out
    out = deterministic_summary(
        [{"seq": 7, "content": "预算三百元。"}], max_chars="false")
    assert "[#7]" in out
    assert deterministic_summary(
        [{"content": "预算三百元。"}], max_chars=float("nan"))


def test_trim_window_and_text_judged():
    for bad in ({"x": 1}, float("nan"), True, "8192", 0, -5, 10**30):
        with pytest.raises(ValueError):
            trim_history([], window_tokens=bad,
                         system_text="s", current_message="c")
    with pytest.raises(ValueError):
        trim_history([], window_tokens=8192,
                     system_text={"x": "SECRET"}, current_message="c")
    with pytest.raises(ValueError):
        trim_history("hello", window_tokens=8192,
                     system_text="s", current_message="c")
    with pytest.raises(ValueError):
        trim_history([{"role": "user", "content": "hi"}],
                     window_tokens=8192, system_text="s",
                     current_message="c", keep_recent_turns="false")


def test_trim_container_role_not_riding():
    result = trim_history(
        [{"role": {"x": "SECRET"}, "content": "hi"},
         {"role": "user", "content": {"y": "SECRET2"}}],
        window_tokens=8192, system_text="s", current_message="c")
    blob = repr(result.messages)
    assert "SECRET" not in blob


def test_trim_early_summary_judged():
    history = [{"role": "user", "content": "x" * 9000},
               {"role": "user", "content": "hi"}]
    result = trim_history(history, window_tokens=4096, system_text="s",
                          current_message="c",
                          early_summary={"x": "SECRET"})
    assert "SECRET" not in repr(result.messages)
    assert os.environ.get("JARVIS_CONTEXT_WINDOW") is None
