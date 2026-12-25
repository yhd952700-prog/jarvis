"""Dual-engine 289th batch A: deductive
reasoning judgement sole authority is the TS
core (reasoning.deductive)."""
import pytest

from src.ai.reasoning.deductive import Reasoner


def test_deduce_forward_chaining_order():
    steps = Reasoner().deduce(
        ["a"],
        [(["b"], "c"), (["a"], "b"), (["a", "c"], "d")],
    )
    assert [s.conclusion for s in steps] == ["b", "c", "d"]
    assert steps[0].premises == ["a"]
    assert steps[2].premises == ["a", "c"]
    assert all(s.confidence == 1.0 for s in steps)
    assert all(s.justification == "deduction" for s in steps)
    assert all(s.content == s.conclusion for s in steps)


def test_deduce_known_and_unreachable_skip():
    steps = Reasoner().deduce(
        ["a", "b"],
        [(["a"], "b"), (["x"], "y"), ([], "z")],
    )
    assert [s.conclusion for s in steps] == ["z"]
    assert steps[0].premises == []


def test_deduce_sorted_premises_keep_duplicates():
    steps = Reasoner().deduce(
        ["b", "a"],
        [(["b", "a", "b"], "c")],
    )
    assert steps[0].premises == ["a", "b", "b"]


def test_deduce_shape_narrowing_raises():
    with pytest.raises(TypeError):
        Reasoner().deduce(["a"], [(["a"], 3)])
    with pytest.raises(TypeError):
        Reasoner().deduce("a", [])


def test_reason_provider_and_fallback():
    class Provider:
        def generate(self, prompt):
            return f"answer:{prompt}"

    step = Reasoner().reason(
        "q?", context=["ctx"], provider=Provider())
    assert step.conclusion == "answer:Question: q?\nContext: ['ctx']"
    assert step.confidence == 0.5
    assert step.justification == "generative"
    assert step.premises == ["ctx"]

    step = Reasoner().reason("q?")
    assert step.conclusion == "<no-provider> q?"
    assert step.confidence == 0.0
    assert step.justification == "no-provider-fallback"

    step = Reasoner().reason("q?", provider=object())
    assert step.justification == "no-provider-fallback"


def test_core_outage_fails_closed(monkeypatch):
    import src.dual_engine.reasoning_deductive_judgement as contract

    def down():
        raise contract.ReasoningDeductiveContractError(
            "core down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(
            contract.ReasoningDeductiveContractError):
        Reasoner().deduce(["a"], [(["a"], "b")])
