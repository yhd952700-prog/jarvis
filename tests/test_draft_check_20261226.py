"""Draft check 2026-12-26: draft text judgement surfaces.

登记: docs/DRAFT-CHECK-20261226.md
"""
from __future__ import annotations

import pytest


def test_draft_value_authority():
    from src.common.draft_value import (
        draft_body_or_none, draft_label_or_none)

    assert draft_label_or_none(" email ") == "email"
    assert draft_label_or_none(None) == ""
    assert draft_label_or_none("  ") == ""
    for bad in (["x"], 123, True, "a\nBcc: x", "a\x00b",
                "a\ud800b", "a\u202eb"):
        assert draft_label_or_none(bad) is None, repr(bad)
    assert draft_body_or_none("line1\r\nline2\tend") == \
        "line1\nline2\tend"
    assert draft_body_or_none(None) == ""
    for bad in (["x"], 123, "a\x00b", "a\x1b[31mb",
                "a\ud800b", "a\u202eb"):
        assert draft_body_or_none(bad) is None, repr(bad)


def test_support_draft_rejects_unsafe_and_scrubs_model(tmp_path):
    from src.ai.support_draft import SupportDraftError, create_draft

    path = tmp_path / "support.json"
    draft = create_draft(
        space_id="s1", channel="email", customer="Alice",
        message="where is my order?",
        model_draft=lambda _m: "reply api_key=sk-1234567890abcdef ok",
        path=path)
    assert "sk-1234567890abcdef" not in draft["draft"]
    for kwargs in (
            dict(channel="email\nBcc: x", customer="Alice",
                 message="hi"),
            dict(channel=["email"], customer="Alice", message="hi"),
            dict(channel="email", customer="Alice\nBcc: x",
                 message="hi"),
            dict(channel="email", customer="Alice",
                 message=["hi"]),
            dict(channel="email", customer="Alice",
                 message="hi\x00there")):
        with pytest.raises(SupportDraftError):
            create_draft(space_id="s1", path=path, **kwargs)
    with pytest.raises(SupportDraftError):
        create_draft(
            space_id="s1", channel="email", customer="Alice",
            message="hi", model_draft=lambda _m: "bad\x00reply",
            path=path)


def test_support_approve_edit_judged_and_scrubbed(tmp_path):
    from src.ai.support_draft import (
        SupportDraftError, approve_draft, create_draft)

    path = tmp_path / "support.json"
    draft = create_draft(
        space_id="s1", channel="email", customer="Alice",
        message="hi", path=path)
    with pytest.raises(SupportDraftError):
        approve_draft(draft["id"], space_id="s1",
                      edited_text="bad\ud800edit", path=path)
    approved = approve_draft(
        draft["id"], space_id="s1",
        edited_text="ok api_key=sk-1234567890abcdef", path=path)
    assert approved["status"] == "approved"
    assert "sk-1234567890abcdef" not in approved["draft"]


def test_social_draft_rejects_unsafe_text(tmp_path):
    from src.ai.social_queue import SocialQueueError, add_draft

    path = tmp_path / "social.json"
    draft = add_draft(
        space_id="s1", platform="x", text="hello\nworld",
        scheduled_at="2026-12-27T10:00:00+08:00", path=path)
    assert draft["text"] == "hello\nworld"
    for bad in (["hello"], "hello\x00world", "hello\ud800"):
        with pytest.raises(SocialQueueError):
            add_draft(
                space_id="s1", platform="x", text=bad,
                scheduled_at="2026-12-27T10:00:00+08:00",
                path=path)


def test_task_draft_create_bounded_clean(tmp_path):
    from src.integrations.task_drafts import TaskDraftStore, draft_out

    store = TaskDraftStore(str(tmp_path / "drafts.db"))
    draft = store.create(
        source="gmail", title="RFQ\nBcc: x " + "y" * 600,
        detail="line1\x00line2 " + "d" * 6000,
        external_ref="gmail:1", from_label="Alice\nSmith",
        account_id="owner")
    assert "\n" not in draft["title"]
    assert len(draft["title"]) <= 500
    assert "\x00" not in draft["detail"]
    assert len(draft["detail"]) <= 5000
    assert draft["from_label"] == "Alice Smith"
    for kwargs in (dict(source="gmail", title=""),
                   dict(source="gmail", title="   "),
                   dict(source=["gmail"], title="t"),
                   dict(source="gmail", title=["t"]),
                   dict(source="", title="t")):
        with pytest.raises(ValueError):
            store.create(**kwargs)
    # legacy row missing keys reads empty, never KeyError
    out = draft_out({"draft_id": "d1", "source": "gmail",
                     "title": "t", "status": "draft"})
    assert out["detail"] == "" and out["external_ref"] == ""
