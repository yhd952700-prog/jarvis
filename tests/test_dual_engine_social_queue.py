"""Dual-engine 303rd batch A: social queue
judgement sole authority is the TS core
(social.queue)."""
import pytest

from src.ai import social_queue as sq

WHEN = "2026-12-26T09:00:00+08:00"


def test_contract_registered():
    from src.dual_engine import social_queue_judgement as contract
    from src.dual_engine.protocol import METHOD_SCHEMAS

    assert "social.queue" in METHOD_SCHEMAS
    assert frozenset({"social_queue"}) == contract.METHODS


def test_add_gates_in_old_order(tmp_path):
    path = tmp_path / "q.json"
    with pytest.raises(sq.SocialQueueError, match="space_id"):
        sq.add_draft(space_id=" ", platform="nope", text="",
                     scheduled_at="bad", path=path)
    with pytest.raises(sq.SocialQueueError, match="不支持的平台"):
        sq.add_draft(space_id="space-a", platform="nope", text="",
                     scheduled_at="bad", path=path)
    with pytest.raises(sq.SocialQueueError, match="正文不能为空"):
        sq.add_draft(space_id="space-a", platform=" X ", text=" ",
                     scheduled_at="bad", path=path)
    with pytest.raises(sq.SocialQueueError, match="时间格式非法"):
        sq.add_draft(space_id="space-a", platform="x", text="hi",
                     scheduled_at="bad", path=path)
    with pytest.raises(sq.SocialQueueError, match="必须带时区"):
        sq.add_draft(space_id="space-a", platform="x", text="hi",
                     scheduled_at="2026-12-26T09:00:00", path=path)
    draft = sq.add_draft(space_id=" space-a ", platform=" X ",
                         text=" hi " + "y" * 6000,
                         scheduled_at=WHEN, path=path)
    assert draft["space_id"] == "space-a"
    assert draft["platform"] == "x"
    assert len(draft["text"]) == 5000
    assert draft["status"] == "scheduled"


def test_list_due_space_isolation(tmp_path):
    path = tmp_path / "q.json"
    a = sq.add_draft(space_id="space-a", platform="x", text="a",
                     scheduled_at=WHEN, path=path)
    sq.add_draft(space_id="space-b", platform="x", text="b",
                 scheduled_at=WHEN, path=path)
    assert [d["id"] for d in sq.list_drafts(
        space_id="space-a", path=path)] == [a["id"]]
    assert sq.due_drafts(space_id="space-a",
                         now="2026-12-26T08:59:59+08:00",
                         path=path) == []
    due = sq.due_drafts(space_id="space-a", now=WHEN, path=path)
    assert [d["id"] for d in due] == [a["id"]]
    assert sq.due_drafts(space_id="space-b", now=WHEN,
                         path=path)[0]["text"] == "b"


def test_request_and_cancel_transitions(tmp_path):
    path = tmp_path / "q.json"
    a = sq.add_draft(space_id="space-a", platform="x", text="a",
                     scheduled_at=WHEN, path=path)
    with pytest.raises(sq.SocialQueueError, match="不存在"):
        sq.request_publish(space_id="space-b", draft_id=a["id"],
                           path=path)
    payload = sq.request_publish(space_id="space-a",
                                 draft_id=a["id"], path=path)
    assert payload["requires_approval"] is True
    assert payload["platform"] == "x"
    with pytest.raises(sq.SocialQueueError, match="不可申请发布"):
        sq.request_publish(space_id="space-a", draft_id=a["id"],
                           path=path)
    assert sq.cancel_draft(a["id"], space_id="space-b",
                           path=path) is False
    assert sq.cancel_draft(a["id"], space_id="space-a",
                           path=path) is True
    assert sq.cancel_draft(a["id"], space_id="space-a",
                           path=path) is False
    assert sq.cancel_draft("missing", space_id="space-a",
                           path=path) is False


def test_corrupt_ledger_fail_closed(tmp_path):
    path = tmp_path / "q.json"
    path.write_text("{bad json", encoding="utf-8")
    with pytest.raises(sq.SocialQueueError, match="已损坏"):
        sq.list_drafts(space_id="space-a", path=path)
    path.write_text('{"drafts": {}}', encoding="utf-8")
    with pytest.raises(sq.SocialQueueError, match="drafts 形状非法"):
        sq.list_drafts(space_id="space-a", path=path)
    path.write_text('[1]', encoding="utf-8")
    with pytest.raises(sq.SocialQueueError, match="根节点不是对象"):
        sq.list_drafts(space_id="space-a", path=path)
