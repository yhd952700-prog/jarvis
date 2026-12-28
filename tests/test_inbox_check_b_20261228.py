"""inbox-check-b 20261228 guards: residual shadow/secret shapes."""
import pytest

from src.common.inbox_value import (
    clean_dedupe_row, clean_external_row, clean_triage,
    inbox_created_or_none, inbox_id_or_none, inbox_label_or_empty,
    judged_external_record, legacy_id_set,
)

TOK = "A" * 24


def _synth(*_a):
    return "id1"


def test_id_second_identities_refused_legit_kept():
    for bad in ("agent:alice", "human/alice", "alice:ads", "alice::$DATA",
                "alice%3aads", "CON", "con.txt", "../alice", "alice.",
                "alice\ue000", "\u0301alice", f"sk-{TOK}"):
        assert inbox_id_or_none(bad) is None, bad
    for good in ("msg-123", "telegram:123:456",
                 "whatsapp:852123@s.whatsapp.net:ABC123",
                 "email:fp-abc123", "llama3:8b", "中文", "café",
                 "<abc@mail.example.com>"):
        assert inbox_id_or_none(good), good
    assert legacy_id_set(["a", "agent:b", "CON"]) == {"a"}


def test_label_shadow_split_secret_refused():
    assert inbox_label_or_empty(f"s.k-{TOK}") == ""
    assert inbox_label_or_empty(f"sk-{TOK}") == ""
    assert inbox_label_or_empty("hi\ue000") == ""
    assert inbox_label_or_empty("\u0301hi") == ""
    assert inbox_label_or_empty("café 中文") == "café 中文"
    assert inbox_label_or_empty("docs/guide: intro") == "docs/guide: intro"
    with pytest.raises(ValueError):
        judged_external_record(
            {"channel": "email", "sender": "a", "text": "hi",
             "title": f"s.k-{TOK}"}, synthesize=_synth)
    with pytest.raises(ValueError):
        judged_external_record(
            {"channel": "email", "sender": "a", "text": "hi",
             "space_id": "agent:alice"}, synthesize=_synth)
    with pytest.raises(ValueError):
        judged_external_record(
            {"channel": "email", "sender": "a", "text": "hi",
             "owner_account_id": "alice:ads"}, synthesize=_synth)
    row = clean_external_row(
        {"id": "m1", "channel": "email", "space_id": "agent:alice",
         "owner_account_id": "alice:ads", "bot": "CON",
         "sender": f"s.k-{TOK}", "title": "hi\ue000"})
    assert row is not None
    assert "space_id" not in row and "owner_account_id" not in row
    assert "bot" not in row and row["sender"] == "" and row["title"] == ""


def test_created_future_negative_zero():
    assert inbox_created_or_none(253402300799) is None
    assert inbox_created_or_none(-999999999) is None
    assert inbox_created_or_none(-0.0) == 0.0
    assert str(inbox_created_or_none(-0.0)) == "0.0"
    assert inbox_created_or_none(1700000000) == 1700000000


def test_dedupe_row_judged():
    row = clean_dedupe_row({"key": "telegram:1:2",
                            "seen_at": {"x": f"sk-{TOK}"},
                            "ttl": f"sk-{TOK}", "state": "committed"})
    assert row == {"key": "telegram:1:2", "seen_at": None,
                   "state": "committed", "ttl": None}
    row = clean_dedupe_row({"key": "k1", "seen_at": 1700000000.0,
                            "ttl": 3600, "state": "claimed"})
    assert row["seen_at"] == 1700000000.0 and row["ttl"] == 3600
    assert clean_dedupe_row({"key": "agent:alice"}) is None


def test_triage_receipt_and_labels_secret():
    tri = clean_triage({"reasons": [f"s.k-{TOK}", "ok"],
                        "todo": f"sk-{TOK}",
                        "send_receipt": {"note": f"s.k-{TOK}"}})
    assert tri["reasons"] == ["ok"] and tri["todo"] == ""
    assert tri["send_receipt"] is None
    tri = clean_triage({"send_receipt": {"id": "r1", "ok": True}})
    assert tri["send_receipt"] == {"id": "r1", "ok": True}
