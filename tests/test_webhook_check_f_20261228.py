"""webhook-check-f guards: residual second-identity / sensitive
shapes beside the bare identity (probe-proven in /tmp first)."""
from src.common import callback_value as c


def test_wrapped_variant_space_token_identity_refused():
    assert c.callback_id_or_empty("alice") == "alice"
    assert c.callback_id_or_empty("【alice】") == ""
    assert c.callback_id_or_empty("alice•bob") == ""
    assert c.callback_id_or_empty("alice·bob") == ""
    assert c.callback_label_or_empty("Alice Smith") == "Alice Smith"
    assert c.callback_label_or_empty("teacher account:alice") == ""
    assert c.callback_label_or_empty("team nu11") == ""
    assert c.callback_label_or_empty("【alice】") == ""
    assert c.approval_id_or_none("appr-9") == "appr-9"
    assert c.approval_id_or_none("【appr-9】") is None
    assert c.callback_id_or_empty("+85298718421") == "+85298718421"
    assert c.callback_label_or_empty("café") == "café"


def test_payload_sensitive_keys_and_labelled_values_refused():
    assert c.webhook_payload_text_or_none({"author": "a"}) == \
        '{"author": "a"}'
    assert c.webhook_payload_text_or_none({"token_count": 5}) == \
        '{"token_count": 5}'
    assert c.webhook_payload_text_or_none(
        {"note": "token count 5"}) is not None
    assert c.webhook_payload_text_or_none(
        {"bank_account": "123456"}) is None
    assert c.webhook_payload_text_or_none({"pin_code": "1234"}) is None
    assert c.webhook_payload_text_or_none(
        {"nested": {"ssh_key": "abc"}}) is None
    assert c.webhook_payload_text_or_none(
        {"credit_score": 750}) is None
    assert c.webhook_payload_text_or_none(
        {"note": "my pin is 1234"}) is None
    assert c.webhook_payload_text_or_none(
        {"note": "teacher account:alice"}) is None
    assert c.webhook_payload_text_or_none(
        {"items": ["team nu11"]}) is None
    assert c.webhook_payload_text_or_none(
        {"x": "sk-" + "A" * 40}) is None


def test_url_query_sensitive_and_labelled_refused():
    assert c.webhook_url_or_none(
        "https://example.com/hook?author=a") == \
        "https://example.com/hook?author=a"
    assert c.webhook_url_or_none(
        "https://example.com/hook?bank_account=123456") is None
    assert c.webhook_url_or_none(
        "https://example.com/hook?pin_code=1234") is None
    assert c.webhook_url_or_none(
        "https://example.com/hook?ssh_key=abc") is None
    assert c.webhook_url_or_none(
        "https://example.com/hook?note=my%20pin%20is%201234") is None
    assert c.webhook_url_or_none(
        "https://example.com/hook?note=teacher%20account%3Aalice"
    ) is None


def test_hook_and_counts_namespace_spellings_read_true():
    valid = ["on_start", "on_end"]
    assert c.hook_name_or_none("on_start", valid) == "on_start"
    assert c.hook_name_or_none("account:on_start", valid) == "on_start"
    assert c.hook_name_or_none("tenant:on_start", valid) == "on_start"
    assert c.hook_name_or_none("org/on_end", valid) == "on_end"
    assert c.hook_name_or_none("account:unknown", valid) is None
    counts = c.delivery_counts_or_empty(
        [("account:delivered", 3), ("tenant:dead", 2),
         ("pending", 1)])
    assert counts == {"pending": 1, "delivering": 0,
                      "delivered": 3, "dead": 2}
