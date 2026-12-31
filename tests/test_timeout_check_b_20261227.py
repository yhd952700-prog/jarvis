"""timeout-check-b guards: residual timeout surfaces fail-closed."""
import os
import threading

GARBAGE = ["x", [], {}, True, float("nan"), float("inf"), -1, 0, 1e308]


def test_timeout_value_text_and_none_judgement():
    from src.common.timeout_value import (
        timeout_seconds_judged,
        timeout_seconds_or_none,
    )
    assert timeout_seconds_judged("30", 120.0, high=3600.0) == 30.0
    assert timeout_seconds_judged(30, 120.0, high=3600.0) == 30.0
    for v in GARBAGE + ["inf", "nan", "-5", "1e308", ""]:
        assert timeout_seconds_judged(v, 120.0, high=3600.0) == 120.0, v
    assert timeout_seconds_or_none(30, high=86400.0) == 30.0
    assert timeout_seconds_or_none("30", high=86400.0) == 30.0
    for v in GARBAGE + [None, "inf"]:
        assert timeout_seconds_or_none(v, high=86400.0) is None, v


def test_llm_env_timeouts_judged(monkeypatch):
    from src.ai.llm_support import model_timeout_seconds, tool_timeout_seconds
    for raw in ["inf", "nan", "1e308", "-5", "x"]:
        monkeypatch.setenv("JARVIS_LLM_TIMEOUT_SECONDS", raw)
        monkeypatch.delenv("JARVIS_LLM_TOOL_TIMEOUT_SECONDS", raising=False)
        assert model_timeout_seconds() == 60.0, raw
        assert tool_timeout_seconds() == 150.0, raw
    monkeypatch.setenv("JARVIS_LLM_TIMEOUT_SECONDS", "30")
    assert model_timeout_seconds() == 30.0
    monkeypatch.setenv("JARVIS_LLM_TIMEOUT_SECONDS", "1")
    assert model_timeout_seconds() == 5.0  # floor preserved
    monkeypatch.setenv("JARVIS_LLM_TOOL_TIMEOUT_SECONDS", "1")
    assert tool_timeout_seconds() == 10.0  # floor preserved


def test_generate_with_timeout_garbage_budget():
    from src.ai.llm_support import generate_with_timeout
    for bad in ["x", [], {}, float("nan"), True, -1]:
        assert generate_with_timeout(lambda p: "ok", "p", timeout=bad) == "ok", bad
    # explicit small budget still times out honestly
    try:
        generate_with_timeout(
            lambda p: threading.Event().wait(2) or "late", "p", timeout=0.05)
        raise AssertionError("expected TimeoutError")
    except TimeoutError:
        pass


def test_python_compute_inf_timeout_no_crash():
    from src.ai.tools_local import python_compute
    out = python_compute(code="result=1", timeout=float("inf"))
    assert isinstance(out, dict)  # judged default, no OverflowError


def test_goal_fail_task_timeout_garbage_limit():
    from src.ai.goal_task_graph import GoalTaskGraph, TaskNode
    graph = GoalTaskGraph.__new__(GoalTaskGraph)
    graph._state_lock = lambda: threading.Lock()
    graph.failed_tasks = set()
    for bad in [float("inf"), "x", [], float("nan")]:
        task = TaskNode(id="t1", description="d")
        results = {}
        graph._fail_task_timeout(task, results, bad)
        assert results["t1"]["timed_out"] is True, bad


def test_sse_idle_garbage_no_crash():
    from src.ai.providers import _iter_sse_text, _iter_ndjson_text
    lines = ['data: {"choices":[{"delta":{"content":"hi"},'
             '"finish_reason":"stop"}]}', "data: [DONE]"]
    for bad in ["x", [], float("inf"), True, -1]:
        assert "".join(_iter_sse_text(
            list(lines), label="t", idle_timeout=bad)) == "hi", bad
    nd = ['{"message":{"content":"hi"},"done":true}']
    for bad in ["x", float("inf")]:
        assert "".join(_iter_ndjson_text(
            list(nd), label="t", idle_timeout=bad)) == "hi", bad


def test_gateway_and_models_delegate_timeout_judgement():
    # gateway.main import cascades beyond the sparse tree; the
    # delegation wiring is asserted on source, judgement itself
    # is covered by test_timeout_value_text_and_none_judgement.
    root = os.path.join(os.path.dirname(__file__), "..")
    main_src = open(os.path.join(root, "src/gateway/main.py"),
                    encoding="utf-8").read()
    assert "timeout_seconds_or_none" in main_src
    models_src = open(os.path.join(root, "src/gateway/models.py"),
                      encoding="utf-8").read()
    assert "timeout_seconds_judged" in models_src
    cfg_src = open(os.path.join(root, "src/ai/model_config.py"),
                   encoding="utf-8").read()
    assert "timeout_seconds_judged" in cfg_src
