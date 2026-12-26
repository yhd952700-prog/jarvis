"""Error detail judgement TS sole authority (dual321 A)."""
from __future__ import annotations

import src.dual_engine.error_detail_judgement as contract
from src.common.error_detail import safe_error_message


class _E(Exception):
    pass


def _resident(monkeypatch):
    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)


def test_safe_message_passthrough(monkeypatch):
    _resident(monkeypatch)
    assert safe_error_message(
        _E("文档不存在或无权访问"), "not_found") == "文档不存在或无权访问"
    assert safe_error_message(_E("标题不能为空"), "invalid_request") \
        == "标题不能为空"
    assert safe_error_message(_E("文" * 200), "conflict") == "文" * 200
    assert safe_error_message(_E("ok-1_2% 完成。"), "x") == "ok-1_2% 完成。"


def test_unsafe_message_fallback(monkeypatch):
    _resident(monkeypatch)
    raw = "Traceback (most recent call last):\n  File \"/x/y.py\""
    assert safe_error_message(_E(raw), "knowledge_error") \
        == "知识库操作失败"
    assert safe_error_message(
        _E("/home/hatch/data/db.sqlite locked"),
        "storage_unavailable") == "存储暂时不可用"
    assert safe_error_message(_E("文" * 201), "conflict") \
        == "操作冲突，请刷新后重试"
    assert safe_error_message(_E(""), "not_found") \
        == "文档不存在或无权访问"
    assert safe_error_message(_E("a/b"), "nope") == "服务内部错误"


def test_core_unavailable_fail_closed(monkeypatch):
    def boom():
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", boom)
    # Never pass the raw message through without the core.
    assert safe_error_message(_E("标题不能为空"), "invalid_request") \
        == "服务内部错误"
