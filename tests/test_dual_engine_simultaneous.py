"""Dual-engine 304A: simultaneous judgement TS sole authority."""
from __future__ import annotations

import pytest

from src.ai.simultaneous import SentenceInterpreter, SimultaneousError


@pytest.fixture(autouse=True)
def _ts_core(monkeypatch):
    import src.dual_engine.simultaneous_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


def _interp(speak=None, translated="hello"):
    return SentenceInterpreter(
        target_language="en",
        translate=lambda src, tgt: translated,
        speak=speak)


def test_init_gates_old_order():
    with pytest.raises(SimultaneousError, match="无翻译引擎"):
        SentenceInterpreter(target_language="  ", translate=None)
    with pytest.raises(SimultaneousError, match="必须指定目标语言"):
        SentenceInterpreter(
            target_language=" ", translate=lambda s, t: "x")


def test_partial_never_commits():
    interp = _interp()
    assert interp.feed_partial("你好") == {
        "display": "你好", "committed": False}
    assert interp.committed == []
    assert interp.stats()["sentences"] == 0


def test_commit_gates_and_spoken():
    spoken = []
    interp = _interp(speak=spoken.append)
    with pytest.raises(SimultaneousError, match="空句不提交"):
        interp.commit_sentence(text="  ", start=2.0, end=1.0)
    with pytest.raises(SimultaneousError, match="段界时间非法"):
        interp.commit_sentence(text="你好", start=2.0, end=1.0)
    with pytest.raises(TypeError):
        interp.commit_sentence(text="你好", start="a", end=1.0)
    entry = interp.commit_sentence(text=" 你好 ", start=1, end=1)
    assert entry == {
        "source": "你好", "translated": "hello", "start": 1.0,
        "end": 1.0, "tier": "injected", "spoken": True}
    assert spoken == ["hello"]
    assert interp.partial == ""


def test_empty_translation_and_no_speak():
    interp = _interp(translated="   ")
    with pytest.raises(SimultaneousError, match="译文为空"):
        interp.commit_sentence(text="你好", start=0.0, end=1.0)
    assert interp.committed == []
    interp2 = _interp()
    entry = interp2.commit_sentence(text="你好", start=0.0, end=1.5)
    assert entry["spoken"] is False


def test_subtitles_and_stats():
    interp = _interp(speak=lambda t: None)
    interp.commit_sentence(text="一", start=0.0, end=1.0)
    interp.commit_sentence(text="二", start=1.0, end=2.0)
    assert interp.dual_subtitles() == [
        {"start": 0.0, "end": 1.0, "source": "一",
         "translated": "hello"},
        {"start": 1.0, "end": 2.0, "source": "二",
         "translated": "hello"}]
    assert interp.stats() == {
        "sentences": 2, "spoken": 2, "target_language": "en",
        "mode": "sentence-level"}
