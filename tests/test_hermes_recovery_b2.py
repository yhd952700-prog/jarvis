"""Hermes B2 负测：hints.retryable 唯一判定、压缩一次、unknown 回落。"""
import pytest

from src.ai import providers as P
from src.ai.providers import ProviderHTTPError, _is_retryable_failure


def err(kind, reason, retryable=False, compress=False, status=None):
    return ProviderHTTPError(
        "m", status_code=status, upstream_kind=kind,
        upstream_reason=reason,
        upstream_hints={"retryable": retryable, "should_compress": compress,
                        "should_rotate_credential": False,
                        "should_fallback": False})


def test_hints_override_status_branches():
    # billing 429 不原地重试；policy 500 不重试；overloaded 503 重试
    assert _is_retryable_failure(
        err("quota_exhausted", "billing", status=429)) is False
    assert _is_retryable_failure(
        err("provider_policy_blocked", "provider_policy_blocked",
            status=500)) is False
    assert _is_retryable_failure(
        err("server_error", "overloaded", retryable=True,
            status=503)) is True
    # payload 413 hints 可重试（压缩路），旧 status 分支会拒
    assert _is_retryable_failure(
        err("payload_too_large", "payload_too_large", retryable=True,
            compress=True, status=413)) is True


def test_unknown_reason_falls_back_to_kinds():
    assert _is_retryable_failure(
        err("rate_limited", "unknown", status=429)) is True
    assert _is_retryable_failure(
        err("context_length_exceeded", "unknown", status=500)) is False
    assert _is_retryable_failure(
        err("invalid_key", "unknown", status=401)) is False


def test_hard_guards_beat_hints():
    assert _is_retryable_failure(TypeError("bug")) is False
    assert _is_retryable_failure(
        err("server_error", "server_error", retryable=True,
            status=500)) is True


class _Provider(P.BaseProvider):
    def __init__(self, outcomes):
        super().__init__("stub", "stub-model", timeout=120.0,
                         retry_base_delay=0.0)
        self.outcomes = list(outcomes)
        self.prompts = []

    def generate(self, prompt, **kwargs):
        self.prompts.append(prompt)
        out = self.outcomes.pop(0)
        if isinstance(out, Exception):
            raise out
        return out


def _compress_err():
    return err("context_length_exceeded", "context_overflow",
               retryable=True, compress=True, status=400)


def test_compress_once_shorter_resends(monkeypatch):
    monkeypatch.setattr(P, "_compress_prompt_for_retry",
                        lambda prompt: "short")
    provider = _Provider([_compress_err(), "ok"])
    assert provider.generate_with_retry("a very long prompt") == "ok"
    assert provider.prompts == ["a very long prompt", "short"]


def test_compress_not_shorter_raises_original(monkeypatch):
    monkeypatch.setattr(P, "_compress_prompt_for_retry", lambda prompt: None)
    provider = _Provider([_compress_err(), "ok"])
    with pytest.raises(ProviderHTTPError):
        provider.generate_with_retry("a very long prompt")
    assert provider.prompts == ["a very long prompt"]


def test_compress_only_once_no_loop(monkeypatch):
    monkeypatch.setattr(P, "_compress_prompt_for_retry",
                        lambda prompt: prompt[:-1])
    provider = _Provider([_compress_err(), _compress_err(), "ok"])
    with pytest.raises(ProviderHTTPError):
        provider.generate_with_retry("long prompt")
    assert len(provider.prompts) == 2


def test_retrieve_marker_prompt_never_compressed():
    assert P._compress_prompt_for_retry(
        "x jarvis-retrieve:abc " + "y" * 5000) is None
