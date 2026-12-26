import pytest
from src.common.toast_spec import MAX_STACK, center_summary, expire, make_toast, merge_stack


def test_error_alert_longer_ttl():
    t = make_toast("error", "失败", now=100)
    assert t["role"] == "alert" and t["expires_at"] == 112 and t["read"] is False


def test_invalid_level_title_action():
    for kw in [("nope", "x"), ("info", "  ")]:
        with pytest.raises(ValueError):
            make_toast(*kw)
    with pytest.raises(ValueError):
        make_toast("info", "x", actions=["explode"])


def test_undo_retry_actions():
    t = make_toast("success", "已删", actions=["undo", {"kind": "retry", "label": "重试"}])
    assert [a["kind"] for a in t["actions"]] == ["undo", "retry"]


def test_dedupe_and_overflow_to_center():
    stack, overflow = [], []
    for i in range(MAX_STACK + 2):
        stack, ov = merge_stack(stack, make_toast("info", f"t{i}", now=i))
        overflow += ov
    assert len(stack) == MAX_STACK and len(overflow) == 2
    stack, ov = merge_stack(stack, make_toast("info", "dup", dedupe_key="k", now=10))
    stack, ov = merge_stack(stack, make_toast("info", "dup", dedupe_key="k", now=11))
    assert [t["count"] for t in stack if t["dedupe_key"] == "k"] == [2]


def test_expire_and_summary():
    stack = [make_toast("info", "a", now=0), make_toast("error", "b", now=0)]
    active, expired = expire(stack, now=6)
    assert [t["title"] for t in active] == ["b"] and [t["title"] for t in expired] == ["a"]
    s = center_summary(expired + active)
    assert s["total"] == 2 and s["unread"] == 2 and s["by_level"]["error"] == 1
