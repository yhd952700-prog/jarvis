"""forecast-check-e guards: params sensitive/shadow keys,
space-token second identity in params/error, long-text
labelled riding, variant-separator space identity."""
from src.common.forecast_value import (
    forecast_error_parts, judged_forecast_params,
    judged_forecast_space)


def test_params_sensitive_shadow_keys_dropped():
    cleaned = judged_forecast_params({
        "bank_account": "123456789012", "pin_code": "1234",
        "magic_link": "x", "credit_score": 750,
        "nested": {"ssh_key": "x", "steps": 3},
        "author": "a", "4uthor": "b", "token_count": 5})
    assert cleaned == {"nested": {"steps": 3},
                       "author": "a", "token_count": 5}


def test_space_token_identity_never_rides_params_error():
    for text in ("teacher account:alice", "lead human密alice",
                 "team nu11"):
        assert judged_forecast_params({"note": text}) == {}
        parts = forecast_error_parts(
            {"name": "E", "message": text,
             "params": {"bank_account": "1"}})
        assert parts["message"] == "series forecast core refused"
        assert parts["params"] == {}
    assert judged_forecast_params(
        {"note": "token count 5"}) == {"note": "token count 5"}
    assert judged_forecast_params(
        {"author": "alice@example.com"}) == {
            "author": "alice@example.com"}


def test_long_text_labelled_never_rides_params():
    long_text = "word " * 5000 + "my pin is 1234"
    assert judged_forecast_params({"note": long_text}) == {}
    clean = "word " * 5000 + "bank account explained"
    assert judged_forecast_params({"note": clean}) == {
        "note": clean}


def test_variant_separator_space_second_identity():
    for space in ("alice•bob", "alice·bob", "alice⁄bob"):
        assert judged_forecast_space(space) is None
    assert judged_forecast_space("alice@example.com") == \
        "alice@example.com"
    assert judged_forecast_space("read:docs") == "read:docs"
