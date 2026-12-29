"""Chat check g: space-token/labelled labels, shadow vocab,
namespace principal/thread, attachment segments/shadow keys,
garbage-prefix stored attachments."""
import json

from src.common.chat_value import (
    chat_attachments_or_none, chat_client_request_id_or_none,
    chat_label_or_none, chat_principal_or_none, chat_role_or_none,
    shared_thread_id_or_none, stored_attachments,
    stored_shared_message, stored_status)


def test_label_space_token_and_labelled_refused():
    for bad in ("teacher account:alice", "team nu11",
                "lead human密alice", "my pin is 1234",
                "magiclinkabcdef123456", "credit score750",
                "信用分750", "bank_account-123456"):
        assert chat_label_or_none(bad, 200) is None, bad
        assert chat_client_request_id_or_none(bad) is None, bad
    for good in ("token count 5", "bank account explained",
                 "password manager notes", "Alice Smith",
                 "docs/guide", "café chat", "中文标题"):
        assert chat_label_or_none(good, 200) == good, good


def test_shadow_vocab_reads_true_word():
    assert stored_status("err0r") == "error"
    assert stored_status("【error】") == "error"
    assert stored_status("e.rror") == "error"
    assert stored_status("error。") == "error"
    assert stored_status("int3rrupted") == "interrupted"
    assert stored_status("garbage") == "completed"
    assert chat_role_or_none("us3r") == "user"
    assert chat_role_or_none("【assistant】") == "assistant"
    assert chat_role_or_none("syst3m") is None
    assert chat_role_or_none("system") is None
    msg = stored_shared_message((1, "alice", "b0t", "ev3nt", "hi", 0))
    assert msg["role"] == "bot" and msg["kind"] == "event"


def test_namespace_principal_and_thread_refused():
    for bad in ("tenant.alice", "speaker:alice", "tenant/alice"):
        assert chat_principal_or_none(bad) is None, bad
        assert shared_thread_id_or_none(bad) is None, bad
    for good in ("alice", "alice@example.com", "llama3:8b",
                 "café"):
        assert chat_principal_or_none(good) == good, good
    assert shared_thread_id_or_none("shared-abc123") == "shared-abc123"


def test_attachment_segments_and_shadow_keys():
    for bad in ("team nu11.txt", "magiclinkabcdef123456.txt",
                "docs/【alice】.txt", "nu11.txt",
                "my pin is 1234.txt"):
        assert chat_attachments_or_none([{"path": bad}]) is None, bad
    assert chat_attachments_or_none(
        [{"path": "a.txt", "name": "a.txt",
          "【name】": "evil.txt"}]) is None
    assert chat_attachments_or_none(
        [{"path": "a.txt", "Path": "b.txt"}]) is None
    assert chat_attachments_or_none(
        [{"path": "docs/guide.txt"}]) == [{"path": "docs/guide.txt"}]
    assert chat_attachments_or_none(
        [{"path": "password-manager.txt"}]) == [
            {"path": "password-manager.txt"}]


def test_stored_attachments_garbage_prefix():
    raw = json.dumps([{"path": "../x"}] * 50
                     + [{"path": "real.txt"}])
    assert stored_attachments(raw) == [{"path": "real.txt"}]
