"""Dual-engine 290th batch A: chain-of-thought
reasoning judgement sole authority is the TS
core (reasoning.chain_of_thought)."""
import pytest

from src.ai.reasoning.chain_of_thought import (
    ChainOfThought,
    ReasoningStrategy,
    StepType,
)


def test_create_step_clamp_and_strategy_pick():
    cot = ChainOfThought(
        strategy=ReasoningStrategy.CRITICAL)
    step = cot.add_premise("sky is blue", confidence=1.7)
    assert step.confidence == 1.0
    assert step.strategy is ReasoningStrategy.CRITICAL
    step = cot.add_inference(
        "it is daytime",
        premises=[cot.steps[0].step_id],
        confidence=-0.25,
        strategy=ReasoningStrategy.CREATIVE,
    )
    assert step.confidence == 0.0
    assert step.strategy is ReasoningStrategy.CREATIVE
    # falsy strategy falls back to the engine strategy
    step = cot.add_inference(
        "again", premises=[], strategy=None)
    assert step.strategy is ReasoningStrategy.CRITICAL


def test_validate_premises_first_unknown_raises():
    cot = ChainOfThought()
    cot.add_premise("a")
    known = cot.steps[0].step_id
    with pytest.raises(
            ValueError, match="Unknown premise step id: nope"):
        cot.add_inference(
            "x", premises=[known, "nope", "alsono"])
    with pytest.raises(
            ValueError, match="Unknown step id: ghost"):
        cot.add_correction("ghost", "fixed", "why")


def test_finalize_default_premises_and_contradiction_discount():
    cot = ChainOfThought()
    cot.add_premise(
        "the claim is true and shared words here",
        confidence=1.0)
    cot.add_premise(
        "the claim is false and shared words here",
        confidence=1.0)
    target = cot.steps[0].step_id
    cot.add_correction(target, "the claim is true", "recheck")
    result = cot.finalize("done", confidence=0.9)
    # default premises exclude the correction step
    final = result.final_conclusion
    assert len(final.premises) == 2
    assert len(result.contradictions) >= 1
    assert max(c.severity for c in result.contradictions) == 0.8
    # 0.9 * (1 - 0.8 * 0.5) = 0.54
    assert result.overall_confidence == 0.54


def test_auto_confidence_weighted_and_quantifier_severity():
    cot = ChainOfThought()
    cot.add_premise("all birds fly", confidence=0.6)
    cot.add_premise("no birds fly", confidence=0.9)
    result = cot.finalize("maybe")
    assert result.contradictions
    assert result.contradictions[0].severity == 0.5
    # auto includes final step (itself auto over the
    # two premises = 0.75), then discount 0.5 severity:
    # auto2 = (0.6+0.9+0.75)/3 = 0.75; 0.75*(1-0.25)=0.5625
    assert result.overall_confidence == 0.5625


def test_steps_by_type_and_trace_numbering():
    cot = ChainOfThought()
    cot.add_premise("first")
    cot.add_premise("second")
    ids = [s.step_id for s in cot.steps]
    cot.add_inference(
        "third", premises=[ids[1], ids[0]],
        justification="because")
    assert [s.content for s in cot.steps_by_type(
        StepType.PREMISE)] == ["first", "second"]
    trace = cot.trace()
    assert "based on steps: 2, 1" in trace
    assert "reason: because" in trace


def test_confidence_shape_narrowing_raises():
    cot = ChainOfThought()
    with pytest.raises(TypeError):
        cot.add_premise("x", confidence="high")


def test_core_outage_fails_closed(monkeypatch):
    import src.dual_engine.reasoning_chain_of_thought_judgement as contract  # noqa: E501

    def down():
        raise contract.ReasoningChainOfThoughtContractError(
            "core down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(
            contract.ReasoningChainOfThoughtContractError):
        ChainOfThought().add_premise("a")
