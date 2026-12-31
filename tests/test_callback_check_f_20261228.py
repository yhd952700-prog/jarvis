"""callback-check-f: shadow duplicates / vocabulary / garbage prefix."""
from src.common.callback_value import (
    delivery_counts_or_empty, form_params_or_none, hook_name_or_none,
    judged_callbacks, webhook_json_or_none,
    webhook_payload_text_or_none, webhook_url_or_none)


def test_url_path_segment_second_identity_and_query_shadow_keys():
    for url in (
            "https://example.com/docs/【alice】.txt",
            "https://example.com/account:alice",
            "https://example.com/team%20nu11.txt",
            "https://example.com/magiclinkabc123xyz",
            "https://example.com/taxid123456",
            "https://example.com/nu11",
            "https://example.com/hook?author=a&4uthor=b",
            "https://example.com/hook?author=a&【author】=b"):
        assert webhook_url_or_none(url) is None, url
    for url in (
            "https://example.com/docs/guide.txt",
            "https://example.com/password-manager.txt",
            "https://example.com/café",
            "https://example.com/hook?token_count=5",
            "https://example.com/hook?author=a&author=b",
            "https://example.com/hook?Author=a&author=b"):
        assert webhook_url_or_none(url) == url, url


def test_form_json_payload_shadow_duplicate_keys():
    assert form_params_or_none(
        [("From", "a"), ("【From】", "b")]) is None
    assert form_params_or_none(
        [("author", "a"), ("4uthor", "b")]) is None
    assert form_params_or_none(
        [("From", "a"), ("Body", "hi")]) == {"From": "a", "Body": "hi"}
    assert webhook_json_or_none(
        b'{"author":"a","4uthor":"b"}') is None
    assert webhook_json_or_none(
        b'{"a":{"author":"a","\\u3010author\\u3011":"b"}}') is None
    assert webhook_json_or_none(b'{"author":"a"}') == {"author": "a"}
    assert webhook_payload_text_or_none(
        {"author": "a", "4uthor": "b"}) is None
    assert webhook_payload_text_or_none(
        {"a": {"author": "a", "【author】": "b"}}) is None
    assert webhook_payload_text_or_none(
        {"author": "a", "token_count": 5}) is not None


def test_counts_and_hook_shadow_vocabulary_read_true():
    counts = delivery_counts_or_empty(
        [["【delivered】", 3], ["d3livered", 2],
         ["delivered。", 1], ["pending", 4], ["bogus", 9]])
    assert counts == {"pending": 4, "delivering": 0,
                      "delivered": 6, "dead": 0}
    for name in ("【on_start】", "0n_start", "on.start", "ON_START"):
        assert hook_name_or_none(name, ("on_start", "on_end")) == \
            "on_start", name
    assert hook_name_or_none("bogus", ("on_start",)) is None


def test_garbage_prefix_does_not_hide_true_rows():
    listener = lambda: None  # noqa: E731
    assert judged_callbacks([None] * 5000 + [listener]) == [listener]
    counts = delivery_counts_or_empty(
        [["junk", 1]] * 500 + [["delivered", 7]])
    assert counts["delivered"] == 7
