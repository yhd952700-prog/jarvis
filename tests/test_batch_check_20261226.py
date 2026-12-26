import math
import pytest
from src.common.batch_result import make_item, summarize, summary_text
from src.ai.tools.executor import BatchResult, ToolExecutor


def test_make_item_shapes():
    for bad in (["a"], True, "", "  ", "x\n" * 300, "x" * 257, 1.5):
        with pytest.raises(ValueError):
            make_item(bad, "ok")
    with pytest.raises(ValueError):
        make_item(1, "error", ["boom"])
    with pytest.raises(ValueError):
        make_item(1, "error", "x" * 2001)
    with pytest.raises(ValueError):
        make_item(1, "error", "x", retryable="false")
    assert make_item(" a ", "ok")["id"] == "a"


def test_summarize_shapes_and_counts():
    for bad in ("abc", {"id": 1}, None, 123):
        with pytest.raises(ValueError):
            summarize(bad)
    with pytest.raises(ValueError):
        summarize([{"id": 1, "status": "weird", "retryable": "false"}])
    with pytest.raises(ValueError):
        summarize([make_item(1, "error", "x", retryable=True), make_item(1, "ok")])
    r = summarize([{"id": 1, "status": "ok"}])
    assert r["status"] == "success" and r["items"][0]["retryable"] is False
    # only skipped is partial, never success
    assert summarize([make_item(1, "skipped")])["status"] == "partial"


def test_summary_text_consistency():
    with pytest.raises(ValueError):
        summary_text(
            {"status": "success", "succeeded": -1, "failed": 5, "skipped": 0, "total": 999}
        )
    with pytest.raises(ValueError):
        summary_text({"status": "success", "succeeded": 1, "failed": 1, "skipped": 0, "total": 2})
    with pytest.raises(ValueError):
        summary_text("nope")


def test_batch_execute_validates_before_side_effects():
    ex = ToolExecutor()
    calls = [("calculator", {"expression": "1+1"}), ("bad",)]
    with pytest.raises(ValueError):
        ex.batch_execute(calls)
    assert ex.stats.total_calls == 0
    for bad in ("ab", [("calculator", "nope")], [(["x"], {})], [("calculator", {1: 2})], None):
        with pytest.raises(ValueError):
            ex.batch_execute(bad)
    with pytest.raises(ValueError):
        ex.batch_execute([("nope", {})], stop_on_error="false")
    for bad_timeout in ("x", float("nan"), float("inf"), -1, 0, True, 99999):
        with pytest.raises(ValueError):
            ex.batch_execute([("nope", {})], timeout=bad_timeout)
    assert ex.stats.total_calls == 0


def test_batch_result_consistency_and_empty():
    ex = ToolExecutor()
    empty = ex.batch_execute([])
    assert empty.total_calls == 0 and empty.all_succeeded is False
    with pytest.raises(ValueError):
        BatchResult(results=[], total_calls=0, successful=5, failed=-5, total_time_ms=math.nan)
    with pytest.raises(ValueError):
        BatchResult(results="x", total_calls=1, successful=1, failed=0, total_time_ms=1.0)
