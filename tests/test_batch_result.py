import pytest
from src.common.batch_result import make_item, summarize, summary_text


def test_partial_counts_and_retryable():
    r = summarize([make_item(1, "ok"), make_item(2, "error", "权限不足", retryable=True),
                   make_item(3, "skipped")])
    assert r["status"] == "partial" and (r["succeeded"], r["failed"], r["skipped"]) == (1, 1, 1)
    assert r["retryable_ids"] == [2]
    assert summary_text(r) == "成功 1，失败 1，跳过 1（共 3）"


def test_all_success_failure_empty():
    assert summarize([make_item(1, "ok")])["status"] == "success"
    assert summarize([make_item(1, "error", "x")])["status"] == "failure"
    assert summarize([])["status"] == "empty" and "没有" in summary_text(summarize([]))


def test_failed_item_requires_reason():
    with pytest.raises(ValueError):
        make_item(1, "error")
    with pytest.raises(ValueError):
        make_item(1, "nope")
    with pytest.raises(ValueError):
        make_item("", "ok")


def test_ok_item_clears_error_and_retryable():
    i = make_item(1, "ok", error="stale", retryable=True)
    assert i["error"] is None and i["retryable"] is False
