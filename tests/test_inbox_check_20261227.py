"""inbox-check 20261227 guards: inbox/store/triage residual shapes."""
import json
import pytest
from src.gateway import inbox, inbox_store, inbox_triage

S = {"api_key": "SECRET123"}

@pytest.fixture()
def store(tmp_path, monkeypatch):
    p = tmp_path / "ext.json"
    monkeypatch.setenv("JARVIS_INBOX_EXTERNAL_FILE", str(p))
    return p

def test_persist_garbage_rejected_zero_write(store):
    for rec in [
        {"channel": S, "id": "x:1"}, {"channel": "evil", "id": "x:1"},
        {"channel": "telegram", "id": S}, {"channel": "telegram", "id": "x:1", "sender": S},
        {"channel": "telegram", "id": "x:1", "text": "y" * 200001},
        {"channel": "telegram", "id": "x:1", "title": "y" * 5000},
        {"channel": "telegram", "id": "x:1", "read": "false"},
        {"channel": "telegram", "id": "x:1", "created_at": S},
        {"channel": "telegram", "id": "x:1", "owner_account_id": S},
        {"channel": "telegram", "id": "x:1", "source": "evil"},
        "not-a-dict",
    ]:
        with pytest.raises(ValueError):
            inbox_store.persist_external_message(rec)
    assert inbox_store.load_external_messages() == []
    assert inbox_store.persist_external_message(
        {"channel": "telegram", "id": "telegram:1", "text": "hi", "read": False}) is True

def test_update_only_triage_read(store):
    assert inbox_store.persist_external_message(
        {"channel": "email", "id": "gmail:1", "source": "gmail", "text": "hi"})
    for fields in [{"owner_account_id": "victim"}, {"space_id": "s2"},
                   {"channel": "telegram"}, {"triage": {"api_key": "SECRET123"}},
                   {"triage": {"draft_reply": "y" * 100001}}, {"read": "false"},
                   {"triage": "x"}, "x"]:
        with pytest.raises(ValueError):
            inbox_store.update_external_message("gmail:1", fields)
    row = inbox_store.load_external_messages()[0]
    assert "owner_account_id" not in row and row["channel"] == "email"
    saved = inbox_store.update_external_message(
        "gmail:1", {"triage": {"status": "triaged", "category": "inquiry"}, "read": True})
    assert saved["read"] is True and saved["triage"]["status"] == "triaged"
    assert inbox_store.update_external_message(S, {"read": True}) is None

def test_load_strict_and_clean(store):
    store.write_text('{"messages":[{"id":"a","read":false,"read":true}],"dedupe":[]}')
    assert inbox_store.load_external_messages() == []
    store.write_text(json.dumps({"messages": [
        {"id": "gmail:1", "channel": "email", "source": "gmail", "title": S,
         "sender": "a@b.c", "text": "hi", "read": "false", "created_at": S,
         "api_key": "SECRET123", "owner_account_id": S},
        {"id": "x:2", "channel": "evil", "text": "hi"},
        {"id": S, "channel": "email"}], "dedupe": []}))
    rows = inbox_store.load_external_messages()
    assert len(rows) == 1 and rows[0]["read"] is False
    assert "SECRET123" not in json.dumps(rows) and rows[0]["created_at"] is None

def test_collect_pending_external_and_fake_root(store, monkeypatch):
    store.write_text(json.dumps({"messages": [
        {"id": "gmail:1", "channel": "email", "source": "gmail", "title": S,
         "sender": S, "text": S, "read": "false", "created_at": S,
         "space_id": "s2"}], "dedupe": []}))
    monkeypatch.setattr(inbox, "_load_state", lambda: {
        "notifications": [{"id": "n1", "title": "t", "body": "b", "acked": "false"}],
        "pending_confirmations": [{"id": "p1", "source_account_id": "",
            "title": S, "detail": S, "kind": S, "bot_name": S, "created_at": S}],
        "inbox_read": [S]})
    class V:
        principal = "alice"; is_root = "false"; standalone = "false"
        def sees(self, row): return True
    monkeypatch.setattr(inbox, "_real_viewer", lambda v: V())
    monkeypatch.setattr(inbox, "_member_space_ids", lambda real: set())
    items = inbox._collect_messages(object())
    blob = json.dumps(items)
    assert "SECRET123" not in blob
    # ownerless notice + space-bound external hidden from fake root
    assert [i["id"] for i in items] == ["p1"]
    assert items[0]["read"] is False and items[0]["created_at"] is None

def test_dedupe_key_and_legacy_bare(store):
    assert inbox_store.persist_external_message(
        {"channel": "telegram", "id": "telegram:100", "text": "hi",
         "created_at": "2999-01-01T00:00:00+00:00"})
    # bare string is ONE legacy id, not per-char
    assert inbox_store.claim_dedupe("k1", legacy_ids="telegram:100") == "duplicate"
    with pytest.raises(ValueError):
        inbox_store.claim_dedupe(S)
    assert inbox_store.commit_dedupe(S) is False
    assert inbox_store.release_dedupe(S) is False
    assert inbox_store.remove_external_message(S) is False
    assert inbox_store.mark_external_read(S) is False

def test_triage_item_clean():
    item = inbox_triage._item({
        "id": "gmail:1", "channel": "email", "source": "gmail", "title": S,
        "sender": S, "text": S, "read": "false", "created_at": S, "space_id": S,
        "triage": {"category": S, "priority": "urgent!!", "reasons": "bare",
                   "points": [S, "ok"], "draft_reply": S, "todo": S,
                   "method": S, "needs_owner_attention": "false",
                   "status": "evil", "approval_id": S, "send_receipt": S}})
    blob = json.dumps(item)
    assert "SECRET123" not in blob
    assert item["read"] is False and item["needs_owner_attention"] is False
    assert item["category"] == "other" and item["status"] == "new"
    assert item["reasons"] == [] and item["points"] == ["ok"]
