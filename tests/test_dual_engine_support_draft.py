"""Dual-engine 305A: support draft judgement TS sole authority."""
from __future__ import annotations

import json

import pytest

from src.ai.support_draft import (
    SupportDraftError,
    approve_draft,
    create_draft,
    list_drafts,
    reject_draft,
    send_draft,
)


@pytest.fixture(autouse=True)
def _ts_core(monkeypatch):
    import src.dual_engine.support_draft_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


def _store(tmp_path):
    return tmp_path / "support-drafts.json"


def test_create_gates_old_order_and_template(tmp_path):
    path = _store(tmp_path)
    with pytest.raises(SupportDraftError, match="space_id"):
        create_draft(space_id=" ", channel="", customer="",
                     message="", path=path)
    with pytest.raises(SupportDraftError, match="客户消息为空"):
        create_draft(space_id="s1", channel="", customer="",
                     message="  ", path=path)
    draft = create_draft(space_id="s1", channel="", customer="阿明",
                         message="想问价格", path=path)
    assert draft["tier"] == "template"
    assert draft["status"] == "pending_approval"
    assert draft["channel"] == "manual"
    assert "想问价格" in draft["draft"]
    assert list_drafts(space_id="s1", path=path)[0]["id"] == draft["id"]
    assert list_drafts(space_id="other", path=path) == []
    assert list_drafts(space_id="s1", status="approved",
                       path=path) == []


def test_model_draft_and_empty_model(tmp_path):
    path = _store(tmp_path)
    draft = create_draft(
        space_id="s1", channel="whatsapp", customer="c",
        message="hi", model_draft=lambda msg: "您好，已收到",
        path=path)
    assert draft["tier"] == "model-gateway"
    assert draft["draft"] == "您好，已收到"
    with pytest.raises(SupportDraftError, match="模型草稿为空"):
        create_draft(space_id="s1", channel="", customer="",
                     message="hi", model_draft=lambda msg: "  ",
                     path=path)


def test_approve_reject_send_flow(tmp_path):
    path = _store(tmp_path)
    draft = create_draft(space_id="s1", channel="mail",
                         customer="c1", message="问题", path=path)
    sent = []
    with pytest.raises(SupportDraftError, match="未批准禁止发送"):
        send_draft(draft["id"], space_id="s1",
                   sender=lambda *a: sent.append(a), path=path)
    approved = approve_draft(draft["id"], space_id="s1",
                             edited_text="改后草稿", path=path)
    assert approved["status"] == "approved"
    assert approved["draft"] == "改后草稿"
    with pytest.raises(SupportDraftError, match="不能转"):
        approve_draft(draft["id"], space_id="s1", path=path)
    done = send_draft(draft["id"], space_id="s1",
                      sender=lambda *a: sent.append(a), path=path)
    assert done["status"] == "sent"
    assert sent == [("mail", "c1", "改后草稿")]

    other = create_draft(space_id="s1", channel="", customer="",
                         message="二", path=path)
    rejected = reject_draft(other["id"], space_id="s1", path=path)
    assert rejected["status"] == "rejected"
    with pytest.raises(SupportDraftError, match="不存在"):
        reject_draft("nope", space_id="s1", path=path)
    with pytest.raises(SupportDraftError, match="不存在"):
        reject_draft(other["id"], space_id="other", path=path)


def test_send_gate_sender_before_space(tmp_path):
    with pytest.raises(SupportDraftError, match="无渠道发送器"):
        send_draft("x", space_id="", sender=None,
                   path=_store(tmp_path))
    with pytest.raises(SupportDraftError, match="space_id"):
        send_draft("x", space_id=" ", sender=lambda *a: None,
                   path=_store(tmp_path))


def test_corrupt_ledger_fail_closed(tmp_path):
    path = _store(tmp_path)
    path.write_text("{bad json", encoding="utf-8")
    with pytest.raises(SupportDraftError, match="JSON 无法解析"):
        list_drafts(space_id="s1", path=path)
    path.write_text(json.dumps({"drafts": {}}), encoding="utf-8")
    with pytest.raises(SupportDraftError, match="形状非法"):
        list_drafts(space_id="s1", path=path)
    path.write_text(json.dumps([1]), encoding="utf-8")
    with pytest.raises(SupportDraftError, match="根节点不是对象"):
        list_drafts(space_id="s1", path=path)
