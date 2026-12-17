"""LangGraph shadow 对比测试（flag 默认关；真执行已装 langgraph 1.2.20）。"""
import pytest

from src.ai import langgraph_shadow as shadow


def test_flag_default_off(monkeypatch):
    monkeypatch.delenv(shadow.FLAG_ENV, raising=False)
    assert shadow.shadow_enabled() is False
    with pytest.raises(shadow.ShadowDisabledError):
        shadow.run_shadow_scenario("approved", space_id="s1", run_id="r1")


def test_reference_transitions():
    assert shadow.reference_transitions("approved") == [
        "prepare", "gate:approved", "execute"]
    assert shadow.reference_transitions("rejected") == [
        "prepare", "gate:rejected", "rejected"]
    with pytest.raises(ValueError):
        shadow.reference_transitions("maybe")


@pytest.fixture()
def enabled(monkeypatch):
    monkeypatch.setenv(shadow.FLAG_ENV, "1")


def test_requires_space_context(enabled):
    with pytest.raises(ValueError):
        shadow.run_shadow_scenario("approved", space_id="", run_id="r1")


def test_approved_interrupt_resume_matches_reference(enabled):
    r = shadow.run_shadow_scenario("approved", space_id="space-1", run_id="run-1")
    assert r["paused_steps"] == ["prepare"]  # interrupt 真暂停，execute 未跑
    assert r["interrupt_payload"]["ask"] == "approve?"
    assert r["interrupt_payload"]["space_id"] == "space-1"
    assert r["next_nodes_at_pause"] == ["gate"]
    assert r["final_steps"] == ["prepare", "gate:approved", "execute"]
    assert r["matches_reference"] is True
    assert r["checkpoint_history_len"] >= 3  # checkpoint 历史可回放
    assert r["authority"] == "shadow-only"


def test_rejected_never_executes(enabled):
    r = shadow.run_shadow_scenario("rejected", space_id="space-1", run_id="run-2")
    assert r["final_steps"] == ["prepare", "gate:rejected", "rejected"]
    assert "execute" not in r["final_steps"]
    assert r["matches_reference"] is True
