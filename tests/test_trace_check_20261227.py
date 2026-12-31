"""trace-check guards (2026-12-27): residual trace shapes fail-closed."""

from src.ai.reasoning.chain_of_thought import (
    Contradiction, ReasoningStep, StepType)
from src.ai.reasoning.react import (
    ReActResult, ReActStep, ReActStepType, StopReason)


def test_react_step_to_dict_judged():
    s = ReActStep(
        step_id={"token": "SECRET"}, step_type=ReActStepType.ACTION,
        content={"k": "SECRET2"}, action_name=["SECRET3"],
        action_input={"api_key": "SECRET4", "q": "ok"},
        observation={"o": "SECRET5"}, metadata={"token": "SECRET6"},
        timestamp=float("nan"))
    d = s.to_dict()
    assert "SECRET" not in repr(d)
    assert d["action_input"] == {"q": "ok"}
    assert d["timestamp"] is None
    ok = ReActStep(step_id="s1", step_type="thought", content="hi",
                   timestamp=123.0)
    assert ok.to_dict()["step_type"] == "thought"
    assert ok.to_dict()["content"] == "hi"


def test_react_result_trace_and_dict_judged():
    s = ReActStep(step_id="s1", step_type=ReActStepType.ACTION,
                  content="do", action_name="tool",
                  action_input={"api_key": "SECRET4"},
                  observation="seen")
    r = ReActResult(steps=[s, {"bad": 1}], final_answer={"f": "SECRET7"},
                    stop_reason=StopReason.GOAL_REACHED,
                    total_steps="3", actions_taken=-1,
                    duration_ms=float("inf"), success="false")
    d = r.to_dict()
    assert "SECRET" not in repr(d)
    assert d["total_steps"] == 1 and d["actions_taken"] == 0
    assert d["duration_ms"] is None and d["success"] is False
    assert "SECRET" not in r.trace and "do" in r.trace


def test_chain_step_contradiction_judged():
    s = ReasoningStep(
        step_id={"token": "S1"}, step_type=StepType.PREMISE,
        content={"k": "S2"}, premises="abc", confidence=float("nan"),
        justification=["S3"], metadata={"api_key": "S4"},
        created_at=float("inf"))
    d = s.to_dict()
    assert "S1" not in repr(d) and "S2" not in repr(d)
    assert "S4" not in repr(d)
    assert d["premises"] == [] and d["confidence"] is None
    assert d["created_at"] is None
    ok = ReasoningStep(step_id="a", step_type="premise", content="x",
                       premises=["b"], confidence=0.9, created_at=1.0)
    assert ok.to_dict()["step_type"] == "premise"
    assert ok.to_dict()["premises"] == ["b"]
    c = Contradiction(step_a_id={"t": "S"}, step_b_id="b",
                      description={"d": "S"}, severity="high")
    assert "S" not in repr(c.to_dict()) or c.to_dict()["step_b_id"] == "b"
    assert c.to_dict()["severity"] is None
    bad = ReasoningStep(step_id="a", step_type=StepType.PREMISE,
                        content="x", premises=123, metadata=[1])
    assert bad.to_dict()["premises"] == []
    assert bad.to_dict()["metadata"] == {}


def test_internal_error_body_trace_id_judged():
    from src.gateway.display import internal_error_body
    assert "trace_id" not in internal_error_body({"token": "SECRET"})
    assert "trace_id" not in internal_error_body("abc\r\nX-Evil: 1")
    assert "trace_id" not in internal_error_body("x" * 5000)
    assert internal_error_body("abc-123")["trace_id"] == "abc-123"
    assert internal_error_body("unknown")["trace_id"] == "unknown"


def test_traceability_tampered_judged():
    from src.common.trace_value import judged_traceability
    assert judged_traceability("abc") == []
    assert judged_traceability([{"token": "S"}, "owner", "cap-1"]) == [
        "owner", "cap-1"]
    assert judged_traceability(None) == []
    assert judged_traceability(["a\r\nb", "ok"]) == ["ok"]
