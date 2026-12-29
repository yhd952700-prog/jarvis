"""permission-check-l: synonym namespace / labelled bank-pin /
bare email / CJK-bracket protective vocabulary."""
from src.common.permission_value import (
    actor_or_none, declared_operation_texts, evaluation_or_none,
    grants_or_empty, id_or_none, name_or_none, operation_or_none,
    rules_or_empty, title_or_none, detail_or_none,
    tool_name_or_none)

SYN = ["account:alice", "person:alice", "identity:alice",
       "contact:alice", "operator:alice", "sender:alice",
       "author:alice", "creator:alice", "approver:alice",
       "reviewer:alice", "manager:alice", "leader:alice",
       "staff:alice", "worker:alice", "account密alice",
       "worker😀alice", "4ccount:alice", "human密alice",
       "role😀alice"]
LAB = ["bank_account-123456", "account_number-123456",
       "national_id-123456", "ssh_key-abc123", "my pin is 1234",
       "pin code 1234", "credit-score-750", "信用分 750",
       "magic.link.abc123", "magic/link/abc123",
       "credit.sc0re.750", "magic_1ink-abc123",
       "身份证号-110101199001011234", "alarm_code-1234",
       "voter-id-1234"]


def test_synonym_namespace_second_identity_refused():
    for value in SYN:
        assert tool_name_or_none(value) is None, value
        assert operation_or_none(value) is None, value
        assert id_or_none(value) is None, value
        assert actor_or_none(value) is None, value
        assert name_or_none(value) is None, value
    for value in ["nu11", "n0ne", "undef1ned", "gl0bal_legacy"]:
        assert tool_name_or_none(value) is None, value
        assert operation_or_none(value) is None, value
    # Resource / model shapes keep.
    assert tool_name_or_none("file:read") == "file:read"
    assert tool_name_or_none("llama3:8b") == "llama3:8b"
    assert operation_or_none("read:docs") == "read:docs"
    assert name_or_none("Alice Smith") == "Alice Smith"


def test_labelled_bank_pin_pii_refused_text_faces():
    for value in LAB:
        assert title_or_none(value) is None, value
        assert detail_or_none(value) is None, value
        assert actor_or_none(value) is None, value
        assert name_or_none(value) is None, value
    for value in ["pin count is 3", "bank account explained",
                  "password manager notes", "token count 5",
                  "credit score explained"]:
        assert title_or_none(value) == value, value


def test_bare_email_identity_kept():
    assert id_or_none("alice@example.com") == "alice@example.com"
    assert actor_or_none("alice@example.com") == "alice@example.com"
    assert id_or_none("alice") == "alice"
    assert id_or_none("mary-ann") == "mary-ann"


def test_cjk_bracket_and_dot_protective_vocabulary():
    assert rules_or_empty({"delete": "【deny】"},
                          reserved=["delete"]) == {"delete": "deny"}
    assert rules_or_empty({"【delete】": "deny"},
                          reserved=["delete"]) == {"delete": "deny"}
    assert rules_or_empty({"delete": "d.eny"},
                          reserved=["delete"]) == {"delete": "deny"}
    assert rules_or_empty({"d.elete": "deny"},
                          reserved=["delete"]) == {"delete": "deny"}
    # Shadow auto never permissively rides.
    assert rules_or_empty({"delete": "【auto】"},
                          reserved=["delete"]) == {}
    for value in ["pay.ment", "pay/ment", "【payment】"]:
        assert "payment" in declared_operation_texts(value), value


def test_synonym_namespace_shadow_rows_still_deny():
    cats = {"file": ["read"]}
    grants = {"account:file": {"read": "denied"},
              "file": {"read": "granted"}}
    assert grants_or_empty(grants, cats) == {
        "file": {"read": "denied"}}
    assert evaluation_or_none(
        {"allowed": True, "account:allowed": False}) is None
