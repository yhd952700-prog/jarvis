"""Usage residual g: synonym/non-ASCII namespace, leet reserved,
variant/wrapped identity, labelled PII, bare email, wrapped vocab,
leet shadow id dup (2026-12-28)."""
import copy

from src.common import usage_value as u

BAD_ID = [
    "account:alice", "person:alice", "identity:alice",
    "contact:alice", "operator:alice", "sender:alice",
    "author:alice", "creator:alice", "approver:alice",
    "reviewer:alice", "manager:alice", "leader:alice",
    "staff:alice", "worker:alice", "human密alice",
    "role😀alice", "nu11", "n0ne", "undef1ned",
    "gl0bal_legacy", "alice•bob", "alice⁄bob", "[alice]",
    "alice•", "alice。",
]
LABELLED = [
    "身份证号-110101199001011234", "magic_link-abc123xyz",
    "bank_account-6222021234567890", "pin code 1234",
    "my pin is 1234", "credit-score-750", "信用分 750",
    "passw0rd", "s3cret", "t0ken", "invite_code-abc123",
]
KEEP_ID = ["alice", "café", "llama3:8b", "read:docs", "gpt-4",
           "openai/gpt-4", "key1", "AT&T", "mary-ann",
           "alice密bob", "Москва", "my space", "token_count",
           "password-manager", "magic_link", "author",
           "alice@example.com"]


def test_identity_second_spellings_refuse():
    for name in BAD_ID:
        assert u.usage_model_or_none(name) is None, name
        assert u.usage_space_or_none(name) is None, name
        assert u.usage_id_set_or_none([name]) == [], name
    for name in KEEP_ID:
        assert u.usage_model_or_none(name) == name, name


def test_labelled_pii_refuses_label_and_summary():
    for text in LABELLED:
        assert u.usage_label_or_none(text, 512) is None, text
        assert u.usage_model_or_none(text) is None, text
    for text in ("token count 5", "password manager",
                 "credit score explained", "magic_link",
                 "author", "alice@example.com"):
        assert u.usage_label_or_none(text, 512) == text, text
    base = {"calls": 1, "tokens_in": 10, "tokens_out": 5,
            "cost": 1.0, "cost_complete": True,
            "unknown_models": [], "cost_message": "",
            "budget_note": "",
            "by_model": [{"model": "gpt-4", "tokens_in": 10,
                          "tokens_out": 5,
                          "tokens_cache_read": 0,
                          "tokens_cache_write": 0,
                          "total_tokens": 15, "cost": 1.0,
                          "pricing_status": "priced",
                          "message": ""}]}
    for text in LABELLED:
        view = copy.deepcopy(base)
        view["cost_message"] = text
        assert u.usage_summary_view_or_none(view) is None, text
    assert u.usage_summary_view_or_none(base) is not None


def test_wrapped_leet_vocab_reads_true_word():
    assert u._word("[priced]", ("priced", "unknown")) == "priced"
    assert u._word("pr1ced", ("priced", "unknown")) == "priced"
    assert u._word("[unknown]", ("priced", "unknown")) == "unknown"
    assert u._word("[stable]", ("stable", "increasing")) == "stable"
    assert u._word("st4ble", ("stable", "increasing")) == "stable"
    assert u._word("[ok]", ("ok", "warning", "paused")) == "ok"
    assert u._word("0k", ("ok", "warning", "paused")) == "ok"
    assert u._word("garbage", ("ok", "warning")) is None
    gate = u.usage_spend_gate_view_or_none({
        "employees": [{"employee": "alice", "state": "[ok]",
                       "warnings": [], "violations": []}],
        "tasks": []})
    assert gate["employees"][0]["state"] == "ok"


def test_leet_shadow_id_one_identity():
    assert u.usage_id_set_or_none(["alice", "4lice"]) == ["alice"]
    assert u.usage_id_set_or_none(["4lice", "alice"]) == ["4lice"]
    assert u.usage_id_set_or_none(
        ["mary-ann", "maryann"]) == ["mary-ann", "maryann"]
    gate = u.usage_spend_gate_view_or_none({
        "employees": [
            {"employee": "alice", "state": "ok",
             "warnings": [], "violations": []},
            {"employee": "4lice", "state": "ok",
             "warnings": [], "violations": []}],
        "tasks": []})
    assert gate is None
