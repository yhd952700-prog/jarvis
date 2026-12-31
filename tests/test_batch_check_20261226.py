import pytest
from src.common.batch_result import make_item, summarize, summary_text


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
