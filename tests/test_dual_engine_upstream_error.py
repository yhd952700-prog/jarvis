"""Upstream error classification: TS sole authority (dual130 A)."""
from __future__ import annotations

import pytest

from src.ai.providers import classify_upstream_error
from src.dual_engine import upstream_error as contract


def test_contract_methods_and_envelope():
    assert frozenset({"classify"}) == contract.METHODS
    assert contract.envelope_space_id("") == "global_legacy"
    assert contract.envelope_space_id(" sp ") == "sp"


def test_keyword_priority_over_status():
    assert classify_upstream_error(
        status=429, text="maximum context length exceeded"
    ) == "context_length_exceeded"
    assert classify_upstream_error(
        status=429, text="insufficient_quota"
    ) == "quota_exhausted"
    assert classify_upstream_error(status=402, text="") == "quota_exhausted"


def test_status_branches():
    assert classify_upstream_error(status=407, text="") == "proxy_auth"
    assert classify_upstream_error(status=302, text="") == "redirect_blocked"
    assert classify_upstream_error(status=503, text="") == "server_error"
    assert classify_upstream_error(
        status=400, text="supported api model names are x"
    ) == "model_not_found"
    assert classify_upstream_error(status=400, text="bad") == "bad_request"
    assert classify_upstream_error(
        status=401, text="api key disabled"
    ) == "key_revoked"
    assert classify_upstream_error(status=403, text="nope") == "invalid_key"
    assert classify_upstream_error(
        status=404, text="model 'x' not found"
    ) == "model_not_found"
    assert classify_upstream_error(
        status=404, text="nope"
    ) == "endpoint_not_found"
    assert classify_upstream_error(status=429, text="") == "rate_limited"
    assert classify_upstream_error(status=418, text="") == "upstream_error"


def test_fake_200_keyword_branches():
    assert classify_upstream_error(
        status=200, text="<html>unauthorized</html>"
    ) == "redirect_blocked"
    assert classify_upstream_error(text="rate limit hit") == "rate_limited"
    assert classify_upstream_error(text="key expired") == "key_revoked"
    assert classify_upstream_error(
        text="invalid api key"
    ) == "invalid_key"
    assert classify_upstream_error(
        text="unknown model"
    ) == "model_not_found"
    assert classify_upstream_error(text="whatever") == "upstream_error"


def test_existing_label_refilled_locally():
    exc = RuntimeError("HTTP 429 neutral text")
    exc.upstream_kind = "quota_exhausted"  # type: ignore[attr-defined]
    assert classify_upstream_error(exc, status=429) == "quota_exhausted"


def test_exc_status_attr_fallback_order():
    exc = RuntimeError("boom")
    exc.status = 503  # type: ignore[attr-defined]
    assert classify_upstream_error(exc) == "server_error"
    exc2 = RuntimeError("boom")
    exc2.code = 407  # type: ignore[attr-defined]
    assert classify_upstream_error(exc2) == "proxy_auth"


def test_core_unavailable_fails_closed(monkeypatch):
    def boom():
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", boom)
    with pytest.raises(RuntimeError):
        classify_upstream_error(status=503, text="")
