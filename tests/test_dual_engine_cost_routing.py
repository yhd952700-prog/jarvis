"""Cost-routing grade judgement sole authority is the TS core
(dual264 A): src/ai/cost_routing.py judges through
sidecar/src/cost-routing-judgement.ts via the resident
test transport injected in conftest; only typed facts cross
IPC and a core outage fails closed."""
from __future__ import annotations

import pytest

import src.ai.cost_routing as routing
import src.dual_engine.cost_routing_judgement as contract


def test_looks_light_verdicts():
    assert routing.looks_light("") is False
    assert routing.looks_light("你好") is True
    assert routing.looks_light("hello there friend, how are you today") is False
    assert routing.looks_light("请帮我翻译这段很长的文字内容谢谢") is True
    assert routing.looks_light("写一个分布式系统设计方案并评估风险") is False


def test_grade_turn_verdicts():
    assert routing.grade_turn(explicit_model=True) == "pinned"
    assert routing.grade_turn(member_task=True) == "hard"
    assert routing.grade_turn(prev_turn_used_tools=True) == "hard"
    assert routing.grade_turn(message="你好", context_tokens=4001) == "hard"
    assert routing.grade_turn(message="你好", context_tokens=800) == "light"
    assert routing.grade_turn(message="你好", context_tokens=801) == "hard"
    assert routing.grade_turn(message="你好") == "light"


def test_probe_errors_propagate():
    class _Evil:
        def __bool__(self):
            raise RuntimeError("bool boom")

    with pytest.raises(RuntimeError, match="bool boom"):
        routing.grade_turn(explicit_model=_Evil())


def test_core_unavailable_fails_closed(monkeypatch):
    def down(*args, **kw):
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(contract.SidecarUnavailableError):
        routing.looks_light("你好")
    with pytest.raises(contract.SidecarUnavailableError):
        routing.grade_turn(message="你好", context_tokens=10)
