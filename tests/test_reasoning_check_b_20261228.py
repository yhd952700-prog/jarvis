"""reasoning-check-b 20261228 guards: probe-proven defects."""
from src.ai.reasoning.react import (
    ReActAgent, ReActDecision, ReactToolResult)
from src.common.failure_value import failure_space_or_none
from src.common.reasoning_value import (
    fact_key_or_none, reasoning_text_or_none, tool_name_or_none)


def test_second_identity_text_fact_tool_refused():
    for bad in ("teacher account:alice", "lead human密alice",
                "team nu11", "team gl0bal_legacy", "【alice】",
                "alice•bob", "tenant:alice", "org:alice",
                "account:alice", "human密alice"):
        assert reasoning_text_or_none(bad, required=True) is None, bad
        assert fact_key_or_none(bad) is None, bad
    for bad_tool in ("account:calculator", "human密calculator",
                     "【calculator】", "calc•ulator", "nu11",
                     "gl0bal_legacy", "tenant:calculator",
                     "calculator。"):
        assert tool_name_or_none(bad_tool) is None, bad_tool
    for keep in ("Alice Smith", "token count 5",
                 "bank account explained", "alice@example.com",
                 "read:docs guide", "café ★",
                 "the null hypothesis is true",
                 "none of the cats are black",
                 "all humans are mortal", "modern • calm",
                 "llama3:8b", "system.status"):
        assert reasoning_text_or_none(keep, required=True) == keep, keep
    assert tool_name_or_none("calculator") == "calculator"
    assert tool_name_or_none("system.status") == "system.status"


def test_react_question_context_input_never_ride_raw():
    seen = {}

    def think(question, history, available_tools, context):
        seen["q"] = question
        seen["ctx"] = context
        if not history:
            return ReActDecision.action(
                "calc it", "calculator",
                {"bank_account": "123456", "pin_code": "1234",
                 "author": "alice", "4uthor": "mallory",
                 "expr": "2+2"})
        return ReActDecision.final("done", "4")

    def act(tool_name, tool_input):
        seen["input"] = tool_input
        return ReactToolResult.ok("4")

    result = ReActAgent().run(
        question="what is 2+2?", think_fn=think, act_fn=act,
        available_tools=["calculator"],
        context={"note": "magiclinkabc123xyz",
                 "who": "teacher account:alice",
                 "bank_account": "123456", "plan": "add numbers"})
    assert result.success is True
    assert seen["ctx"] == {"plan": "add numbers"}
    assert seen["input"] == {"author": "alice", "expr": "2+2"}
    action_steps = [s for s in result.steps if s.action_input]
    assert action_steps[0].action_input == seen["input"]

    # Labelled/namespace question never reaches the thinker.
    calls = []
    result = ReActAgent().run(
        question="my pin is 1234", think_fn=lambda **kw: calls.append(kw),
        act_fn=act, available_tools=[])
    assert calls == []
    assert result.success is False


def test_global_legacy_sentinel_preserved():
    # Exact sentinel is the dual-engine global envelope; shadow
    # spellings still refuse.
    assert failure_space_or_none("global_legacy") == "global_legacy"
    assert failure_space_or_none("gl0bal_legacy") is None
    assert failure_space_or_none("【global_legacy】") is None


def test_cot_shadow_contradiction_strategy_confidence():
    import pytest

    from src.ai.reasoning.chain_of_thought import (
        ChainOfThought, ReasoningStrategy)
    for other in ("the claim is fa1se today",
                  "the claim is  false today",
                  "the claim isn't true today",
                  "the claim is not true today"):
        cot = ChainOfThought()
        cot.add_premise("the claim is true today")
        cot.add_premise(other)
        assert len(cot.detect_contradictions()) == 1, other
    cot = ChainOfThought()
    cot.add_premise("all cats are animals here")
    cot.add_premise("ｎｏ cats are animals here")
    assert len(cot.detect_contradictions()) == 1

    cot = ChainOfThought(strategy="【analytical】")
    assert cot.strategy is ReasoningStrategy.ANALYTICAL
    premise = cot.add_premise("a fact")
    step = cot.add_inference(
        "b fact", premises=[premise.step_id], strategy="cr3ative")
    assert step.strategy is ReasoningStrategy.CREATIVE
    with pytest.raises((TypeError, ValueError)):
        ChainOfThought(strategy="nu11")
    with pytest.raises((TypeError, ValueError)):
        cot.add_inference(
            "c fact", premises=[premise.step_id], strategy="nu11")

    for conf, expected in ((2.0, 1.0), (-1.0, 0.0)):
        cot = ChainOfThought()
        cot.add_premise("a fact")
        result = cot.finalize("done", confidence=conf)
        assert result.overall_confidence == expected
    for conf in (float("nan"), float("inf"), True):
        cot = ChainOfThought()
        cot.add_premise("a fact")
        with pytest.raises((TypeError, ValueError)):
            cot.finalize("done", confidence=conf)
