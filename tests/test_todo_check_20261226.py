"""待办核查 2026-12-26：docs/TODO-CHECK-20261226.md。"""
import sqlite3

import pytest


def _store(tmp_path):
    from src.integrations.task_drafts import TaskDraftStore
    return TaskDraftStore(str(tmp_path / "drafts.db"))


def test_duplicate_external_ref_not_recreated(tmp_path):
    store = _store(tmp_path)
    first = store.create(source="gmail", title="RFQ", external_ref="gmail:1",
                         account_id="owner")
    again = store.create(source="gmail", title="RFQ", external_ref="gmail:1",
                         account_id="owner")
    assert again["draft_id"] == first["draft_id"]
    assert len(store.list(account_ids=["owner"])) == 1
    # dismissed must not resurrect on re-sync
    store.dismiss(first["draft_id"], account_ids=["owner"])
    third = store.create(source="gmail", title="RFQ", external_ref="gmail:1",
                         account_id="owner")
    assert third["draft_id"] == first["draft_id"]
    assert third["status"] == "dismissed"
    assert store.list(account_ids=["owner"]) == []
    # different account / empty ref are distinct drafts
    other = store.create(source="gmail", title="RFQ", external_ref="gmail:1",
                         account_id="other")
    assert other["draft_id"] != first["draft_id"]
    a = store.create(source="gmail", title="x", account_id="owner")
    b = store.create(source="gmail", title="x", account_id="owner")
    assert a["draft_id"] != b["draft_id"]


def test_list_empty_accounts_and_bad_status(tmp_path):
    store = _store(tmp_path)
    store.create(source="gmail", title="t", account_id="owner")
    assert store.list(account_ids=[]) == []
    assert store.list(account_ids=[["owner"], None, 3]) == []
    with pytest.raises(ValueError):
        store.list(account_ids=["owner"], status="bogus")
    with pytest.raises(ValueError):
        store.list(status=None)


def test_list_bounded_and_many_accounts(tmp_path):
    store = _store(tmp_path)
    for i in range(5):
        store.create(source="gmail", title=f"t{i}", account_id="owner")
    assert len(store.list(account_ids=["owner"], limit=2)) == 2
    assert len(store.list(account_ids=["owner"], limit=10**9)) == 5
    assert len(store.list(account_ids=["owner"], limit="junk")) == 5
    many = [f"acct-{i}" for i in range(1500)] + ["owner"]
    assert len(store.list(account_ids=many)) == 5


def test_bad_draft_id_never_crashes(tmp_path):
    store = _store(tmp_path)
    for bad in (["x"], None, 3, b"x", "y" * 10000):
        assert store.get(bad) is None
        assert store.confirm(bad, account_ids=["owner"]) is None
        assert store.dismiss(bad, account_ids=["owner"]) is None
        assert store.revert_confirm(bad) is False


def test_garbage_status_dismissable_not_confirmable(tmp_path):
    store = _store(tmp_path)
    draft = store.create(source="gmail", title="t", account_id="owner")
    conn = sqlite3.connect(store.path)
    conn.execute("UPDATE task_drafts SET status='weird' WHERE draft_id=?",
                 (draft["draft_id"],))
    conn.commit()
    conn.close()
    out = store.confirm(draft["draft_id"], account_ids=["owner"])
    assert out["_transitioned"] is False and out["status"] == "weird"
    out = store.dismiss(draft["draft_id"], account_ids=["owner"])
    assert out["_transitioned"] is True and out["status"] == "dismissed"


def test_draft_out_bad_stored_types(tmp_path):
    from src.integrations.task_drafts import draft_out
    out = draft_out({"draft_id": b"x", "source": 3, "title": ["t"],
                     "detail": None, "external_ref": b"r",
                     "from_label": "Alice", "status": "draft",
                     "created_at": "yesterday"})
    assert out["draft_id"] == "" and out["source"] == ""
    assert out["title"] == "" and out["external_ref"] == ""
    assert out["from_label"] == "Alice"
    assert out["created_at"] is None
    import json
    json.dumps(out)
    ok = draft_out({"draft_id": "d", "title": "t", "status": "draft",
                    "created_at": 123.5})
    assert ok["created_at"] == 123.5
