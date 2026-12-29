"""report-check-l guards: space synonym-namespace identity,
dot/slash pin-is and space-leet labelled text, params
sensitive/shadow keys, error message/params labelled ride."""
from src.common import report_value as R


def test_space_namespace_identity_refused():
    bad = ["teacher account:alice", "lead human密alice",
           "team nu11"]
    for item in bad:
        assert R.judged_report_identity(item) == "", item
    assert R.report_text_list(["alice", *bad]) == ["alice"]
    row = R.clean_seo_report_row(
        {"id": "teacher account:alice", "space_id": "s1",
         "engine": "e", "title": "Weekly", "word_count": 1,
         "score": 1, "issues": []}, "s1")
    assert row["id"] == ""
    for keep in ("Alice Smith", "read:docs guide", "café ★",
                 "alice@example.com"):
        assert R.judged_report_identity(keep) == keep, keep


def test_dot_slash_space_leet_labelled_never_rides():
    bad = ["my.pin.is.1234", "my/pin/is/1234",
           "magic_1ink abc123xyz", "credit sc0re 750"]
    for item in bad:
        assert R.report_text(item) == "", item
        assert R.judged_report_title(item) == "", item
        assert R.judged_report_cell(item) == "", item
    assert R.judged_report_columns(["name", bad[0]]) is None
    assert R.judged_report_verdict(
        {"action": "raise", "source": bad[0]}) is None
    for keep in ("token count 5", "bank account explained",
                 "password manager notes", "version 1.2.3",
                 "docs/guide", "Weekly report"):
        assert R.report_text(keep) == keep, keep


def test_params_sensitive_shadow_keys_dropped():
    params = {
        "bank_account": "6222021234567890",
        "pin_code": "1234",
        "magic_link": "abc123xyz",
        "credit_score": 750,
        "nested": {"ssh_key": "abc", "author": "alice"},
        "author": "alice",
        "account:author": "mallory",
        "4uthor": "mallory",
        "token_count": 5,
        "country_code": "US",
        "email": "alice@example.com",
        "note": "my.pin.is.1234",
    }
    assert R.judged_report_params(params) == {
        "nested": {"author": "alice"},
        "author": "alice",
        "token_count": 5,
        "country_code": "US",
        "email": "alice@example.com",
    }


def test_error_parts_labelled_message_params_cleaned():
    parts = R.report_error_parts(
        {"name": "Error", "message": "my.pin.is.1234",
         "params": {"bank_account": "6222", "author": "alice"}},
        "fallback")
    assert parts["message"] == "fallback"
    assert parts["params"] == {"author": "alice"}
