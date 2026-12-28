from src.common.callback_value import (
    attempts_cap_or_default, backoff_or_default,
    callback_timeout_or_default, delivery_counts_or_empty,
    form_params_or_none, webhook_payload_text_or_none,
    webhook_url_or_none,
)


def test_garbage_defaults_never_ride_or_crash():
    assert attempts_cap_or_default("x", default="y") == 3
    assert attempts_cap_or_default("x", default=99) == 10
    assert backoff_or_default("x", default="y") == 0.5
    assert backoff_or_default("x", default=float("inf")) == 0.5
    assert callback_timeout_or_default(5, cap="y") == 5.0
    assert callback_timeout_or_default("x", default=float("inf")) == 10.0
    assert callback_timeout_or_default(999, cap=float("nan")) == 10.0


def test_nested_payload_shadow_and_bidi_rejected():
    assert webhook_payload_text_or_none(
        {"a": {"api_key": "x", "ａpi_key": "y"}}) is None
    assert webhook_payload_text_or_none({"a": {"\u202ek": "v"}}) is None
    assert webhook_payload_text_or_none({"a": -0.0}) == '{"a": 0.0}'
    assert webhook_payload_text_or_none({"a": {"b": -0.0}}) == \
        '{"a": {"b": 0.0}}'


def test_form_value_bidi_stripped():
    assert form_params_or_none([("Body", "hi\u202ethere")]) == \
        {"Body": "hithere"}


def test_counts_shadow_rows_sum_not_overwrite():
    counts = delivery_counts_or_empty(
        [("pending", 5), ("ｐｅｎｄｉｎｇ", 7)])
    assert counts["pending"] == 12


def test_url_scheme_host_canonical():
    assert webhook_url_or_none("HTTPS://EXAMPLE.COM/X") == \
        "https://example.com/X"
