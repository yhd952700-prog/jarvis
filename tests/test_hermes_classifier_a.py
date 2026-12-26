"""Hermes A 分类扩面负测：billing≠rate、403 WAF/region 不误杀 Key、
content policy 不重试、ssl fail-fast、image 分流、overloaded、
model_entitlement、byte-size 400、旧 kind 兼容。"""
from src.ai.providers import (
    classify_upstream_error,
    classify_upstream_error_detailed,
)


def test_soft_quota_with_reset_signal_is_rate_not_billing():
    v = classify_upstream_error_detailed(
        status=429, text="quota exceeded, resets in 60 seconds")
    assert v["kind"] == "rate_limited"
    assert v["reason"] == "rate_limit"


def test_hard_billing_never_downgrades():
    v = classify_upstream_error_detailed(
        status=429, text="insufficient_quota, try again later")
    assert v["kind"] == "quota_exhausted"
    assert v["reason"] == "billing"
    assert v["hints"]["should_rotate_credential"] is True


def test_403_waf_and_region_do_not_kill_key():
    for text, reason in (
        ("cloudflare challenge required", "upstream_blocked"),
        ("not available in your region", "region_blocked"),
    ):
        v = classify_upstream_error_detailed(status=403, text=text)
        assert v["reason"] == reason
        assert v["hints"]["should_rotate_credential"] is False
        assert v["hints"]["should_fallback"] is True


def test_content_policy_not_retryable():
    v = classify_upstream_error_detailed(
        status=400, text="content_policy violation")
    assert v["reason"] == "content_policy_blocked"
    assert v["hints"]["retryable"] is False
    assert v["hints"]["should_rotate_credential"] is False


def test_ssl_fail_fast_and_image_split_and_payload():
    assert classify_upstream_error(
        text="certificate verify failed") == "ssl_cert_verification"
    assert classify_upstream_error_detailed(
        status=400, text="could not decode image")["reason"] == "image_corrupt"
    v = classify_upstream_error_detailed(
        status=400, text="image too large")
    assert v["reason"] == "image_too_large"
    assert v["hints"]["should_compress"] is True
    assert classify_upstream_error(status=413, text="") == "payload_too_large"
    assert classify_upstream_error_detailed(
        status=400, text="request body too large")["reason"] == "payload_too_large"


def test_overloaded_and_upstream_rate_and_entitlement():
    v = classify_upstream_error_detailed(status=529, text="overloaded")
    assert v["kind"] == "server_error" and v["reason"] == "overloaded"
    assert v["hints"]["should_rotate_credential"] is False
    v = classify_upstream_error_detailed(
        status=429, text="upstream_rate_limit")
    assert v["reason"] == "upstream_rate_limit"
    assert v["hints"]["should_rotate_credential"] is False
    v = classify_upstream_error_detailed(
        status=403, text="not entitled to this model")
    assert v["reason"] == "model_entitlement"


def test_old_kinds_compatible():
    assert classify_upstream_error(status=402, text="") == "quota_exhausted"
    assert classify_upstream_error(status=403, text="nope") == "invalid_key"
    assert classify_upstream_error(status=429, text="") == "rate_limited"
    assert classify_upstream_error(status=418, text="") == "upstream_error"
