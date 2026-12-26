"""Hermes B3 负测：should_fallback/should_rotate 进 Failover、熔断记账。"""
import pytest

from src.ai import providers as P
from src.ai.providers import ProviderHTTPError


def err(kind, reason, retryable=False, rotate=False, fallback=False,
        status=None):
    return ProviderHTTPError(
        "m", status_code=status, upstream_kind=kind,
        upstream_reason=reason,
        upstream_hints={"retryable": retryable, "should_compress": False,
                        "should_rotate_credential": rotate,
                        "should_fallback": fallback})


class _Provider(P.BaseProvider):
    def __init__(self, outcomes, key="k1", config="c1"):
        super().__init__("stub", "stub-model", timeout=120.0)
        self.outcomes = list(outcomes)
        self.api_key = key
        self.model_config_id = config
        self.base_url = "https://example.invalid"
        self.calls = 0

    def generate(self, prompt, **kwargs):
        self.calls += 1
        out = self.outcomes.pop(0)
        if isinstance(out, Exception):
            raise out
        return out

    def chat_stream(self, messages, **kwargs):
        self.calls += 1
        out = self.outcomes.pop(0)
        if isinstance(out, Exception):
            raise out
        yield out


class _Health:
    def __init__(self):
        self.failures = []
        self.successes = []

    def in_cooldown(self, key):
        return False

    def record_failure(self, key):
        self.failures.append(key)

    def record_success(self, key):
        self.successes.append(key)


def chain(providers):
    health = _Health()
    return P.FailoverProvider(providers, labels=[f"m{i}" for i in
                                                range(len(providers))],
                              health_registry=health), health


def test_billing_fallback_skips_same_fingerprint_no_health():
    p1 = _Provider([err("quota_exhausted", "billing", rotate=True,
                        fallback=True, status=402)])
    p2 = _Provider(["same-key"], key="k1", config="c1")
    p3 = _Provider(["ok"], key="k2", config="c2")
    fp, health = chain([p1, p2, p3])
    assert fp.generate("hi") == "ok"
    assert p2.calls == 0  # rotate: same fingerprint skipped
    assert health.failures == []  # billing not circuit-counted


def test_policy_fallback_no_rotate_same_key_may_try():
    p1 = _Provider([err("provider_policy_blocked",
                        "provider_policy_blocked", fallback=True,
                        status=403)])
    p2 = _Provider(["ok"], key="k1", config="c1")
    fp, health = chain([p1, p2])
    assert fp.generate("hi") == "ok"
    assert p2.calls == 1  # rotate=False: never abandon key on hints
    assert health.failures == []


def test_content_policy_no_fallback_raises():
    p1 = _Provider([err("content_policy_blocked",
                        "content_policy_blocked", status=400)])
    p2 = _Provider(["ok"], key="k2", config="c2")
    fp, _ = chain([p1, p2])
    with pytest.raises(ProviderHTTPError):
        fp.generate("hi")
    assert p2.calls == 0


def test_rate_retryable_fallback_and_health_recorded():
    p1 = _Provider([err("rate_limited", "rate_limit", retryable=True,
                        status=429)])
    p2 = _Provider(["ok"], key="k1", config="c1")
    fp, health = chain([p1, p2])
    assert fp.generate("hi") == "ok"
    assert len(health.failures) == 1


def test_unknown_auth_old_fallover_preserved():
    p1 = _Provider([err("invalid_key", "unknown", status=401)])
    p2 = _Provider(["ok"], key="k2", config="c2")
    fp, health = chain([p1, p2])
    assert fp.generate("hi") == "ok"
    assert health.failures == []


def test_all_fail_chain_attempts_carry_upstream_reason():
    p1 = _Provider([err("quota_exhausted", "billing", rotate=True,
                        fallback=True, status=402)])
    p2 = _Provider([err("model_not_found", "model_not_found",
                        fallback=True, status=404)], key="k2", config="c2")
    fp, _ = chain([p1, p2])
    with pytest.raises(P.ProviderChainError) as caught:
        fp.generate("hi")
    reasons = [a.get("upstream_reason") for a in caught.value.attempts]
    assert reasons == ["billing", "model_not_found"]


def test_stream_billing_fallback_notice():
    p1 = _Provider([err("quota_exhausted", "billing", rotate=True,
                        fallback=True, status=402)])
    p2 = _Provider(["ok"], key="k2", config="c2")
    fp, health = chain([p1, p2])
    events = list(fp.chat_stream([]))
    assert events[-1] == "ok"
    assert any(isinstance(e, dict) and e.get("code") == "failover"
               for e in events)
    assert health.failures == []


def test_local_unreachable_500_falls_back_and_chains():
    # 本机目标 5xx 覆写为 local_unreachable（reason=unknown、hints 全清）：
    # 换候选可能成功，必须回落；全败进 chain 汇总，绝不 raw 抛
    # ProviderHTTPError（CI 51980080355 test_all_failures 同面）。
    p1 = _Provider([err("local_unreachable", "unknown", status=500)])
    p2 = _Provider(["ok"], key="k2", config="c2")
    fp, health = chain([p1, p2])
    assert fp.generate("hi") == "ok"
    assert health.failures  # 瞬态类计熔断

    p1 = _Provider([err("local_unreachable", "unknown", status=500)])
    p2 = _Provider([err("server_error", "server_error", retryable=True,
                        fallback=True, status=500)], key="k2", config="c2")
    fp, _ = chain([p1, p2])
    with pytest.raises(P.ProviderChainError) as caught:
        fp.generate("hi")
    message = str(caught.value)
    assert "m0" in message and "m1" in message
    assert "连不上本地服务" in message
