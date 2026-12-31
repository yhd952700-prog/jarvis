"""Failover-check guards (20261226): failover shapes judged via
``src.common.failover_value`` sole authority. ``"false"`` hints never
open fallback/rotate/circuit recording, garbage hints never crash
the decision, health bookkeeping never duplicates a served answer,
and load-balancer endpoint/config/lifecycle shapes are judged.
"""


class _Err(Exception):
    pass


def test_hints_and_error_shapes_judged():
    from src.ai.providers import (ProviderHTTPError, _failover_decision,
                                  _is_retryable_failure)

    e = _Err("x")
    e.upstream_reason = "rate_limit"
    e.upstream_hints = {"should_fallback": "false",
                        "should_rotate_credential": "false",
                        "retryable": "false"}
    assert _failover_decision(e) == (False, False, False)
    assert _is_retryable_failure(e) is False
    e.upstream_hints = ["retryable"]  # garbage: no crash, no fallback
    assert _failover_decision(e) == (False, False, False)
    assert _is_retryable_failure(e) is False
    e.upstream_hints = {"should_fallback": True, "retryable": True}
    assert _failover_decision(e) == (True, False, True)

    pe = ProviderHTTPError(
        "m", status_code="401", retry_after=float("nan"),
        upstream_reason=["rate_limit"],
        upstream_hints={"retryable": "false"})
    assert pe.status_code is None
    assert pe.retry_after is None
    assert pe.upstream_reason == "unknown"
    assert pe.upstream_hints["retryable"] is False
    pe2 = ProviderHTTPError("m", upstream_hints=["retryable"])
    assert pe2.upstream_hints["retryable"] is False


def test_served_marking_and_health_bookkeeping():
    from src.ai.providers import FailoverProvider, MockProvider

    p1 = MockProvider("mock", model="m1")
    p2 = MockProvider("mock", model="m2")
    p2.model = ["evil"]
    p2.owner_principal = ["alice"]
    p2.model_config_id = {"x": 1}

    def boom(prompt, **k):
        raise _Err("down")

    p1.generate = boom
    chain = FailoverProvider([p1, p2])
    chain.generate("hi")
    assert isinstance(chain.last_served_model, str)
    assert "[" not in chain.last_served_model
    assert chain.last_served_owner == ""
    assert chain.last_served_config_id == ""
    assert "[" not in chain.last_failover_notice

    # Health bookkeeping failure after a served answer must not
    # re-run the chain (duplicate generation / billing).
    calls = []

    class BadHealth:
        def in_cooldown(self, k):
            return "false"  # garbage: not cooling

        def record_success(self, k):
            raise RuntimeError("health down")

        def record_failure(self, k, reason="unknown", hints=None):
            raise RuntimeError("health down")

    q1 = MockProvider("mock", model="q1")
    q2 = MockProvider("mock", model="q2")
    q1.generate = lambda prompt, **k: calls.append("q1") or "one"
    q2.generate = lambda prompt, **k: calls.append("q2") or "two"
    chain2 = FailoverProvider([q1, q2])
    chain2._health = BadHealth()
    assert chain2.generate("hi") == "one"
    assert calls == ["q1"]
    assert chain2._attempt_plan() == [0, 1]


def test_stream_cancel_token_shapes():
    from src.ai.providers import FailoverProvider, MockProvider

    class Tok:
        cancelled = "false"
        mode = ["x"]

        def raise_if_cancelled(self):
            pass

    a = MockProvider("mock", model="a")
    b = MockProvider("mock", model="b")

    def boom(messages, **k):
        raise RuntimeError("down")
        yield

    a.chat_stream = boom
    chain = FailoverProvider([a, b])
    out = list(chain.chat_stream([], cancel_token=Tok()))
    assert out  # fell over to b, not TurnCancelled


