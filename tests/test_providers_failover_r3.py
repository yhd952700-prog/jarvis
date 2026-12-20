"""R3 FI F1/F2/F3/F4 回归：厂商故障分类、回落链、熔断计数、超时文案。

根因（FI-REPORT）：Moonshot/DeepSeek 的 _post 把全部传输异常
包成 kind=unreachable 且 _is_retryable_failure 只认 rate_limited，
断连/超时既不回落也不计熔断、全链皆败丢 ProviderChainError 清单；
invalid_response 同样不回落；401/403 跨厂商（独立 Key）也不回落；
ReadTimeout 被 user_facing_failure 误报成「连不上」。
"""
from __future__ import annotations

import httpx
import pytest

from src.common import http_client
from src.ai.providers import (
    BaseProvider,
    DeepSeekProvider,
    FailoverProvider,
    MoonshotProvider,
    ProviderChainError,
    ProviderHealthRegistry,
    ProviderHTTPError,
    _is_retryable_failure,
    provider_health_key,
    user_facing_failure,
)

LOCAL = "http://127.0.0.1:8000/v1"


# ─── F1：_post 异常分类 ────────────────────────────────────────────


def _raise(exc):
    def fake_post(*args, **kwargs):
        raise exc

    return fake_post


@pytest.mark.parametrize("provider_cls", [MoonshotProvider, DeepSeekProvider])
@pytest.mark.parametrize(
    "exc, kind",
    [
        (httpx.ConnectError("down", request=httpx.Request("POST", LOCAL)), "unreachable"),
        (httpx.ReadTimeout("slow", request=httpx.Request("POST", LOCAL)), "timeout"),
        (httpx.ConnectTimeout("slow", request=httpx.Request("POST", LOCAL)), "timeout"),
    ],
)
def test_post_classifies_transport_exceptions(monkeypatch, provider_cls, exc, kind):
    monkeypatch.setattr(http_client, "http_request", _raise(exc))
    provider = provider_cls("p", "m", api_key="sk-test")
    with pytest.raises(ProviderHTTPError) as caught:
        provider.chat([{"role": "user", "content": "hi"}], base_url=LOCAL)
    assert caught.value.upstream_kind == kind


# ─── F1/F3：可重试集合 ────────────────────────────────────────────


@pytest.mark.parametrize(
    "kind", ["rate_limited", "timeout", "unreachable", "invalid_response"]
)
def test_retryable_kinds(kind):
    err = ProviderHTTPError("x", upstream_kind=kind)
    assert _is_retryable_failure(err) is True


@pytest.mark.parametrize("kind", ["key_revoked", "invalid_key", "quota_exhausted"])
def test_non_retryable_kinds_stay_non_retryable(kind):
    err = ProviderHTTPError("x", status_code=401, upstream_kind=kind)
    assert _is_retryable_failure(err) is False


# ─── 回落链假 provider ────────────────────────────────────────────


class _Fake(BaseProvider):
    PROVIDER_KEY = "fake"

    def __init__(self, name, exc=None, *, key="sk-a", url="https://a.example/v1"):
        super().__init__(name, f"{name}-model", api_key=key)
        self._exc = exc
        self.base_url = url
        self.calls = 0

    def generate(self, prompt, **kwargs):
        self.calls += 1
        if self._exc is not None:
            raise self._exc
        return f"来自 {self.name} 的回复"

    def chat(self, messages, **kwargs):
        return self.generate("x")

    def chat_stream(self, messages, **kwargs):
        yield self.generate("x")


class _FakeOther(_Fake):
    PROVIDER_KEY = "fake-other"


def _chain(providers, registry=None):
    return FailoverProvider(
        providers,
        labels=[p.name for p in providers],
        health_registry=registry or ProviderHealthRegistry(),
    )


@pytest.mark.parametrize(
    "kind", ["unreachable", "timeout", "invalid_response", "rate_limited"]
)
def test_failover_switches_on_retryable_kinds(kind):
    primary = _Fake("primary", ProviderHTTPError("x", upstream_kind=kind))
    backup = _FakeOther("backup", key="sk-b", url="https://b.example/v1")
    chain = _chain([primary, backup])
    assert chain.generate("hi") == "来自 backup 的回复"
    assert chain.last_fell_back_from == ["primary"]


def test_failover_all_fail_raises_chain_error_with_attempts():
    first = _Fake(
        "first", ProviderHTTPError("x", upstream_kind="unreachable")
    )
    second = _FakeOther(
        "second",
        ProviderHTTPError("y", upstream_kind="timeout"),
        key="sk-b",
        url="https://b.example/v1",
    )
    chain = _chain([first, second])
    with pytest.raises(ProviderChainError) as caught:
        chain.generate("hi")
    attempts = caught.value.attempts
    assert [a["model"] for a in attempts] == ["first", "second"]
    assert [a["kind"] for a in attempts] == ["unreachable", "timeout"]
    assert "按以下顺序尝试过" in str(caught.value)


def test_failover_failures_count_toward_circuit_breaker():
    registry = ProviderHealthRegistry(
        failure_threshold=3, base_cooldown_seconds=60.0
    )
    primary = _Fake(
        "primary", ProviderHTTPError("x", upstream_kind="unreachable")
    )
    backup = _FakeOther("backup", key="sk-b", url="https://b.example/v1")
    chain = _chain([primary, backup], registry=registry)
    for _ in range(3):
        assert chain.generate("hi") == "来自 backup 的回复"
    snapshot = {item["key"]: item for item in registry.snapshot()}
    entry = snapshot[provider_health_key(primary)]
    assert entry["consecutive_failures"] == 3
    assert entry["cooling_down"] is True


def test_stream_invalid_response_fails_over_before_tokens():
    primary = _Fake(
        "primary", ProviderHTTPError("x", upstream_kind="invalid_response")
    )
    backup = _FakeOther("backup", key="sk-b", url="https://b.example/v1")
    chain = _chain([primary, backup])
    tokens = [
        t for t in chain.chat_stream([{"role": "user", "content": "hi"}])
        if isinstance(t, str)
    ]
    assert tokens == ["来自 backup 的回复"]


# ─── F2：Key 吊销回落口径 ─────────────────────────────────────────


def _revoked():
    return ProviderHTTPError(
        "模型服务返回 HTTP 401，详情已记录到服务端日志。",
        status_code=401,
        upstream_kind="key_revoked",
    )


def test_revoked_key_fails_over_to_distinct_vendor():
    primary = _Fake("primary", _revoked())
    backup = _FakeOther("backup", key="sk-b", url="https://b.example/v1")
    chain = _chain([primary, backup])
    assert chain.generate("hi") == "来自 backup 的回复"
    assert chain.last_fell_back_from == ["primary"]


def test_revoked_key_same_config_raises_directly():
    primary = _Fake("primary", _revoked())
    backup = _Fake("backup", _revoked())  # 同厂商同 Key 同端点：换了也一样
    chain = _chain([primary, backup])
    with pytest.raises(ProviderHTTPError) as caught:
        chain.generate("hi")
    assert caught.value.upstream_kind == "key_revoked"
    assert backup.calls == 0


def test_revoked_key_all_distinct_fail_chain_error_lists_each():
    primary = _Fake("primary", _revoked())
    backup = _FakeOther(
        "backup", _revoked(), key="sk-b", url="https://b.example/v1"
    )
    chain = _chain([primary, backup])
    with pytest.raises(ProviderChainError) as caught:
        chain.generate("hi")
    attempts = caught.value.attempts
    assert [a["model"] for a in attempts] == ["primary", "backup"]
    assert all(a["kind"] == "key_revoked" for a in attempts)
    assert "已被停用或吊销" in str(caught.value)


# ─── F4：超时文案 ─────────────────────────────────────────────────


def test_user_facing_read_timeout_is_timeout_wording():
    message = user_facing_failure(httpx.ReadTimeout("slow", request=httpx.Request("POST", LOCAL)))
    assert "加载较慢" in message or "超时" in message
    assert "连不上" not in message


def test_user_facing_timeout_kind_is_timeout_wording():
    err = ProviderHTTPError("x", upstream_kind="timeout")
    message = user_facing_failure(err)
    assert "加载较慢" in message or "超时" in message
    assert "连不上" not in message


def test_user_facing_unreachable_kind_stays_connection_wording():
    err = ProviderHTTPError("x", upstream_kind="unreachable")
    assert "连不上" in user_facing_failure(err)
