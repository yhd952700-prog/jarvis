"""reasoning-check 20261228 guards: probe-proven defects."""
import pytest

from src.ai.reasoning.chain_of_thought import (
    ChainOfThought, ReasoningStep, StepType)
from src.ai.reasoning.deductive import DeductiveReasoningStep, Reasoner
from src.ai.reasoning.react import (
    ReActAgent, ReActDecision, ReActStep, ReActStepType, ReactToolResult)

SECRET = "sk-" + "1" * 20


def test_react_unauthorized_tool_never_executes():
    calls = []
    seq = [ReActDecision.action("t", "evil_tool", {"x": 1}),
           ReActDecision.final("t", "done")]

    def act(tool_name, tool_input):
        calls.append(tool_name)
        return ReactToolResult.ok("ok")

    result = ReActAgent(max_steps=3).run(
        "q", lambda **kw: seq.pop(0), act,
        available_tools=["calculator"])
    assert calls == []
    assert result.actions_taken == 0
    # bare-string tools never split per character
    with pytest.raises((TypeError, ValueError)):
        ReActAgent().run("q", lambda **kw: ReActDecision.final("t", "x"),
                         act, available_tools="calculator")


def test_react_empty_or_garbage_final_never_success():
    act = lambda **kw: ReactToolResult.ok("ok")  # noqa: E731
    for decision in (
            ReActDecision.final("t", ""),
            ReActDecision.final("t", "   "),
            ReActDecision(thought="t", is_final="false",
                          final_answer=None),
            ReActDecision(thought="t", is_final=True,
                          final_answer=SECRET),
            {"thought": "x"},
            None):
        result = ReActAgent(max_steps=2).run(
            "q", lambda **kw: decision, act, available_tools=[])
        assert result.success is False
        assert result.final_answer in (None, "")


def test_react_garbage_result_and_cyclic_input():
    seq = [ReActDecision.action("t", "calculator", {}),
           ReActDecision.final("t", "done")]
    result = ReActAgent(max_steps=3).run(
        "q", lambda **kw: seq.pop(0),
        lambda **kw: ReactToolResult(output=123, success="false"),
        available_tools=["calculator"])
    assert result.success is True  # recovered, no crash
    assert all(isinstance(s.content, str) for s in result.steps)

    cyc = {}
    cyc["self"] = cyc
    seq = [ReActDecision.action("t", "calculator", cyc),
           ReActDecision.final("t", "done")]
    result = ReActAgent(max_steps=3).run(
        "q", lambda **kw: seq.pop(0),
        lambda **kw: ReactToolResult.ok("ok"),
        available_tools=["calculator"])
    assert result.success is True


def test_deductive_shadow_identity_and_judged_conclusion():
    steps = Reasoner().deduce(["\uff41lice "], [(["alice"], "bob")])
    assert [s.conclusion for s in steps] == ["bob"]
    for bad in ([""], ["   "], ["\u3164"], [SECRET]):
        with pytest.raises((TypeError, ValueError)):
            Reasoner().deduce(bad, [(bad, "bob")])
    step = DeductiveReasoningStep(
        step_id="rs_12345678", step_type=StepType.INFERENCE,
        content="x", conclusion=SECRET)
    assert step.to_dict()["conclusion"] is None
    with pytest.raises((TypeError, ValueError)):
        Reasoner().reason("q?", context="abc")

    class Provider:
        def generate(self, prompt):
            return {"answer": 1}

    step = Reasoner().reason("q", provider=Provider())
    assert isinstance(step.conclusion, str)
    assert step.confidence == 0.0


def test_cot_finalize_premises_and_contradiction_words():
    cot = ChainOfThought()
    cot.add_premise("small cat sits")
    cot.add_premise("know dog runs")
    assert cot.detect_contradictions() == []
    cot.add_premise("the claim is true today")
    cot.add_premise("the claim is false today")
    assert len(cot.detect_contradictions()) == 1

    cot2 = ChainOfThought()
    premise = cot2.add_premise("a")
    with pytest.raises(ValueError):
        cot2.finalize("done", premises=["unknown_id"])
    result = cot2.finalize(
        "done", premises=[premise.step_id, premise.step_id])
    assert result.final_conclusion.premises == [premise.step_id]
    with pytest.raises(ValueError):
        cot2.finalize("again")
    with pytest.raises((TypeError, ValueError)):
        ChainOfThought().add_premise(SECRET)
    with pytest.raises((TypeError, ValueError)):
        ChainOfThought().add_premise("\u3164\u3164")


def test_repr_never_leaks_secret():
    step = ReasoningStep(
        step_id="cot_12345678", step_type=StepType.PREMISE,
        content=SECRET, metadata={"k": SECRET})
    assert SECRET not in repr(step)
    react_step = ReActStep(
        step_id="react_12345678", step_type=ReActStepType.THOUGHT,
        content=SECRET, action_input={"k": SECRET})
    assert SECRET not in repr(react_step)
    assert SECRET not in repr(ReActDecision(thought=SECRET))
    assert SECRET not in repr(ReactToolResult(output=SECRET))
