"""E6 子批1：通知删除（568）/ 全部已读（569）后端单测。"""
import os

import pytest


@pytest.fixture()
def a2a(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_A2A_STATE_FILE", str(tmp_path / "a2a-state.json"))
    from src.gateway import a2a as mod
    return mod


def test_delete_notice(a2a):
    n = a2a.push_notice("done", "搞定了：甲", "结果在甲处。", owner="alice")
    assert a2a.delete_notice(n["id"]) is True
    assert a2a.list_notices("alice") == []
    assert a2a.delete_notice(n["id"]) is False


def test_ack_all_only_own(a2a):
    a2a.push_notice("done", "甲", "x", owner="alice")
    a2a.push_notice("stuck", "乙", "x", owner="bob")
    a2a.push_notice("done", "无主", "x", owner="")
    # 无主通知只归 root：alice 的 ack-all 只确认自己的 1 条，
    # 不顺手抹掉无主通知（旧口径 2 条已废）。
    assert a2a.ack_all_notices("alice") == 1
    bob = a2a.list_notices("bob")
    assert [n["acked"] for n in bob if n.get("owner") == "bob"] == [False]
    assert a2a.ack_all_notices("alice") == 0
    assert a2a.ack_all_notices("root", is_root=True) == 1
