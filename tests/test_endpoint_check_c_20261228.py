"""Endpoint-check c: residual host/query/header/poster shapes."""
import base64
import time

from src.common.notify_value import (
    canonical_push_endpoint_or_none as canon,
    judged_push_headers_or_none as headers,
    judged_push_row,
    push_post_url_or_none as post_url,
    push_subscription_keys_or_none,
)


def _b64(raw):
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


_GX = bytes.fromhex(
    "6b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c296")
_GY = bytes.fromhex(
    "4fe342e2fe1a7f9b8ee7eb4a7c0f9e162bce33576b315ececbb6406837bf51f5")
_KEYS = {"p256dh": _b64(b"\x04" + _GX + _GY),
         "auth": _b64(bytes(range(1, 17)))}


def test_private_and_shadow_hosts_refuse():
    for bad in (
            "https://127.0.0.1/abc", "https://10.0.0.5/abc",
            "https://192.168.1.1/abc", "https://169.254.169.254/latest",
            "https://[::1]/abc", "https://[::ffff:127.0.0.1]/abc",
            "https://[v1.fe80]/abc", "https://localhost/abc",
            "https://push.localhost/abc", "https://push_example.com/abc",
            "https://push/abc", "https://com/abc"):
        assert canon(bad) is None, bad
    for good in (
            "https://fcm.googleapis.com/fcm/send/abc",
            "https://updates.push.services.mozilla.com/wpush/v2/abc",
            "https://web.push.apple.com/abc",
            "https://db5p.notify.windows.com/?token=abc"):
        assert canon(good) == good, good


def test_query_spellings_are_one_identity():
    base = canon("https://push.example.com/abc?a=1&b=2")
    assert canon("https://push.example.com/abc?b=2&a=1") == base
    assert canon("https://push.example.com/abc?a&b=2") == \
        canon("https://push.example.com/abc?a=&b=2")
    assert canon("https://push.example.com/abc?a=1&a=1") == \
        canon("https://push.example.com/abc?a=1")
    # Distinct values stay distinct subscriptions.
    assert canon("https://push.example.com/abc?token=x&token=y") != \
        canon("https://push.example.com/abc?token=x")


def test_percent_control_and_invalid_utf8_refuse():
    for bad in ("https://push.example.com/abc%00def",
                "https://push.example.com/abc%0adef",
                "https://push.example.com/%ff",
                "https://push.example.com/abc?x=%1f"):
        assert canon(bad) is None, bad
    assert canon("https://push.example.com/caf%C3%A9") is not None


def test_headers_case_duplicate_and_dirty_values_refuse():
    assert headers({"Authorization": "a", "authorization": "b"}) is None
    assert headers({"X-Test": " lead"}) is None
    assert headers({"X-Test": "trail "}) is None
    assert headers({"X-Test": "café"}) is None
    assert headers({"Authorization": "vapid t=x, k=y",
                    "TTL": "86400"}) == {
        "Authorization": "vapid t=x, k=y", "TTL": "86400"}


def test_post_url_aligns_with_canonical_endpoint():
    assert post_url("https://127.0.0.1:8443/admin") is None
    assert post_url("https://localhost/x") is None
    assert post_url("https://push.example.com:8443/x") is None
    assert post_url("https://PUSH.EXAMPLE.COM./abc") == \
        "https://push.example.com/abc"
    assert post_url("https://push.invalid/") == "https://push.invalid/"


def test_row_future_created_and_zero_auth_do_not_ride():
    row = {"account": "alice",
           "endpoint": "https://push.example.com/abc",
           "keys": dict(_KEYS), "created_at": 4102444800}
    clean = judged_push_row(row)
    assert clean is not None and "created_at" not in clean
    row["created_at"] = int(time.time())
    assert judged_push_row(row)["created_at"] == row["created_at"]
    zero = dict(_KEYS, auth=_b64(bytes(16)))
    assert push_subscription_keys_or_none(zero) is None
    assert push_subscription_keys_or_none(_KEYS) is not None
