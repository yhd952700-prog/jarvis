"""presentation-check-d guards: space-token/wrapped/labelled
second identity and shadow/sensitive params refused."""
from src.common.metrics_value import (
    groups_or_empty, judged_metric_params,
    judged_presentation_params, label, metric_error_parts,
    presentation_error_parts, presentation_refill_text,
    text_or_empty)

BAD = ["teacher account:alice", "team nu11",
       "lead human密alice", "【alice】", "《alice》",
       "alice•bob", "alice·bob",
       "bank_account-12345678", "my pin is 1234",
       "magic link abc123xyz", "credit score 750",
       "信用分750", "actor:alice", "account:alice",
       "nu11", "gl0bal_legacy", "magiclinkabc123xyz",
       "taxid123456789", "team gl0bal_legacy"]
KEEP = ["Alice Smith", "alice@example.com",
        "read:docs guide", "café ★", "token count 5",
        "bank account explained", "llama3:8b",
        "password manager notes", "credit score explained"]


def test_label_second_identity_refused():
    for bad in BAD:
        assert label(bad, default="") == "", bad
    for keep in KEEP:
        assert label(keep, default="") == keep, keep
    assert groups_or_empty(
        ["alice", "【alice】", "team nu11"]) == ["alice"]


def test_text_labelled_refused_prose_keeps():
    for bad in BAD:
        assert text_or_empty(bad) == "", bad
        assert presentation_refill_text(bad) == "", bad
    for keep in KEEP:
        assert text_or_empty(keep) == keep, keep


def test_params_shadow_sensitive_dropped():
    params = {"author": "alice", "4uthor": "bob",
              "bank_account": "123", "pin_code": "1234",
              "token_count": 5, "account:author": "eve",
              "note": "credit score 750",
              "nested": {"ssh_key": "x", "keep": 1}}
    expected = {"author": "alice", "token_count": 5,
                "nested": {"keep": 1}}
    assert judged_presentation_params(params) == expected
    assert judged_metric_params(params) == expected


def test_error_parts_params_and_message_cleaned():
    err = {"name": "ValueError", "message": "my pin is 1234",
           "params": {"author": "alice", "bank_account": "123",
                      "4uthor": "bob"}}
    parts = presentation_error_parts(err)
    assert parts["message"] == \
        "forecast presentation core refused"
    assert parts["params"] == {"author": "alice"}
    parts = metric_error_parts(err, "metrics core refused")
    assert parts["message"] == "metrics core refused"
    assert parts["params"] == {"author": "alice"}
