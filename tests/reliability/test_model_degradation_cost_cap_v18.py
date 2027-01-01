"""Route I/J v18: model-API degradation honesty + cost-cap hard stop.

True-run against the real FailoverProvider / ProviderHealthRegistry /
budget store, probed 2026-12-31 before writing:

- degradation is disclosed, never masqueraded: primary 5xx falls over
  to the backup with last_served_model / fell_back_from / a user notice
  naming the backup (streaming yields the notice first); falling over
  to MockProvider returns the not-configured notice, never a fabricated
  reply, and provider_mode_for stays "mock" for mock/unknown types;
- quota-exhausted (real classifier shape: billing + rotate + fallback
  hints) skips same-fingerprint siblings and serves from an independent
  backup; auth failure falls over only to a different configuration,
  same-configuration auth raises without touching the backup;
- circuit breaker: 3 retryable failures open the cooldown, the primary
  is skipped and disclosed in last_skipped_cooling; when every
  candidate is cooling the chain still tries in order (never a total
  lockout masquerading as protection);
- a stream that already produced tokens never replays on the backup;
  all-candidates-fail raises ProviderChainError listing attempts in
  order with sanitized reasons (upstream detail / secrets never leak
  into the user-visible text);
- cost caps are hard stops in dollars, not just call counts: priced
  usage crossing the employee day limit / task limit makes the next
  require_* raise BudgetExceeded, warn_ratio warns before the cap, an
  explicit release restores headroom, defaults are $5/day + $1/task,
  and unpriced usage is honestly cost_complete=False with a note,
  never silently counted as $0-complete.
"""
from __future__ import annotations

import pytest

from src.ai import budget
from src.ai.providers import (
    BaseProvider,
    FailoverProvider,
    MockProvider,
    ProviderChainError,
    ProviderHealthRegistry,
    ProviderHTTPError,
    classify_upstream_error_detailed,
    provider_health_key,
    provider_mode_for,
)


class _Stub(BaseProvider):
    def __init__(self, name, model, exc=None, reply="ok", cfg=""):
        super().__init__(name, model, None)
        self.exc, self.reply, self.calls = exc, reply, 0
        if cfg:
            self.model_config_id = cfg

    def generate(self, prompt, **kwargs):
        self.calls += 1
        if self.exc:
            raise self.exc
        return self.reply

    def chat_stream(self, messages, **kwargs):
        self.calls += 1
        if self.exc:
            raise self.exc
        yield {"type": "token", "text": self.reply}


def _classified(status, text):
    verdict = classify_upstream_error_detailed(status=status, text=text)
    return ProviderHTTPError(
        f"上游返回 HTTP {status}（详情见服务端日志）",
        status_code=status,
        upstream_kind=verdict["kind"],
        upstream_reason=verdict["reason"],
        upstream_hints=verdict["hints"],
    )


def _registry():
    return ProviderHealthRegistry(
        failure_threshold=3, base_cooldown_seconds=60)


def test_degradation_disclosed_never_masqueraded():
    primary = _Stub("a", "model-a", exc=_classified(500, "internal error"))
    backup = _Stub("b", "model-b", reply="real-b")
    chain = FailoverProvider([primary, backup], health_registry=_registry())
    assert chain.generate("hi") == "real-b"
    assert chain.last_served_model == "model-b"
    assert chain.last_fell_back_from == ["model-a"]
    assert "model-b" in chain.last_failover_notice

    # Streaming: the failover notice is the first frame, before tokens.
    primary = _Stub("a", "model-a", exc=_classified(503, "internal error"))
    backup = _Stub("b", "model-b", reply="b-stream")
    chain = FailoverProvider([primary, backup], health_registry=_registry())
    frames = list(chain.chat_stream([{"role": "user", "content": "hi"}]))
    assert frames[0]["type"] == "notice"
    assert "model-b" in frames[0]["message"]
    assert frames[-1] == {"type": "token", "text": "b-stream"}

    # Falling over to mock: not-configured notice, no fabricated reply.
    primary = _Stub("a", "model-a", exc=_classified(500, "internal error"))
    chain = FailoverProvider(
        [primary, MockProvider("mock", "mock-model")],
        health_registry=_registry())
    out = chain.generate("write a poem about revenue")
    assert "还没有配置模型" in out
    assert chain.last_served_model == "mock-model"
    assert provider_mode_for("mock") == "mock"
    assert provider_mode_for("garbage-xyz") == "mock"
    assert provider_mode_for(None) == "mock"
    assert provider_mode_for("openai") == "real"


def test_quota_rotates_and_auth_needs_different_config():
    # Quota exhausted on the primary key: same-fingerprint sibling is
    # skipped (same dead balance), independent backup serves.
    primary = _Stub("a", "model-a", cfg="cfg-1",
                    exc=_classified(429, "insufficient_quota"))
    sibling = _Stub("a2", "model-a2", reply="same-key", cfg="cfg-1")
    backup = _Stub("b", "model-b", reply="backup", cfg="cfg-2")
    chain = FailoverProvider([primary, sibling, backup],
                             health_registry=_registry())
    assert chain.generate("hi") == "backup"
    assert (primary.calls, sibling.calls, backup.calls) == (1, 0, 1)

    # Auth failure, different configuration: fall over.
    primary = _Stub("a", "model-a", cfg="cfg-1",
                    exc=_classified(401, "invalid api key"))
    backup = _Stub("b", "model-b", reply="b", cfg="cfg-2")
    chain = FailoverProvider([primary, backup], health_registry=_registry())
    assert chain.generate("hi") == "b"

    # Auth failure, same configuration: raise, backup never touched.
    primary = _Stub("a", "model-a", cfg="cfg-1",
                    exc=_classified(401, "invalid api key"))
    backup = _Stub("b", "model-b", reply="b", cfg="cfg-1")
    chain = FailoverProvider([primary, backup], health_registry=_registry())
    # Rotate skips the same-fingerprint backup, leaving no candidate:
    # chain error surfaces, backup is never called with the dead key.
    with pytest.raises(ProviderChainError):
        chain.generate("hi")
    assert backup.calls == 0


def test_circuit_opens_skips_disclosed_all_cooling_still_tries():
    registry = _registry()
    for _ in range(3):
        FailoverProvider(
            [_Stub("a", "model-a", exc=_classified(500, "internal")),
             _Stub("b", "model-b", reply="b")],
            health_registry=registry).generate("hi")
    primary = _Stub("a", "model-a", exc=_classified(500, "internal"))
    backup = _Stub("b", "model-b", reply="b")
    chain = FailoverProvider([primary, backup], health_registry=registry)
    assert chain.generate("hi") == "b"
    assert primary.calls == 0
    assert chain.last_skipped_cooling == ["model-a"]

    # Every candidate cooling: full order is still tried, no lockout.
    registry = _registry()
    for stub in (_Stub("a", "model-a"), _Stub("b", "model-b")):
        for _ in range(3):
            registry.record_failure(provider_health_key(stub))
    primary = _Stub("a", "model-a", reply="a-back")
    backup = _Stub("b", "model-b", reply="b")
    chain = FailoverProvider([primary, backup], health_registry=registry)
    assert chain.generate("hi") == "a-back"
    assert primary.calls == 1


def test_half_stream_no_replay_and_chain_error_sanitized():
    class _Half(_Stub):
        def chat_stream(self, messages, **kwargs):
            yield {"type": "token", "text": "partial-"}
            raise _classified(500, "internal error")

    backup = _Stub("b", "model-b", reply="b-stream")
    chain = FailoverProvider([_Half("a", "model-a"), backup],
                             health_registry=_registry())
    frames = []

    def _drain():
        for frame in chain.chat_stream([{"role": "user", "content": "x"}]):
            frames.append(frame)

    with pytest.raises(ProviderHTTPError):
        _drain()
    assert frames == [{"type": "token", "text": "partial-"}]
    assert backup.calls == 0

    leaky = ProviderHTTPError(
        "上游返回 HTTP 500（详情见服务端日志）", status_code=500,
        upstream_kind="server_error",
        upstream_detail="internal-host-xyz sk-secret123456")
    chain = FailoverProvider(
        [_Stub("a", "model-a", exc=leaky),
         _Stub("b", "model-b", exc=_classified(503, "internal"))],
        health_registry=_registry())
    with pytest.raises(ProviderChainError) as caught:
        chain.generate("hi")
    text = str(caught.value)
    assert "internal-host-xyz" not in text
    assert "sk-secret" not in text
    assert [a["model"] for a in caught.value.attempts] == [
        "model-a", "model-b"]


def _priced_model():
    from src.models.registry import get_model_registry

    registry = get_model_registry()
    for metadata in registry.list_models():
        price = metadata.estimated_cost_per_1k
        if price and price > 0:
            return metadata.model_id, price
    raise AssertionError("no priced model in registry; cost cap untestable")


def _usage_for_dollars(model, price, dollars):
    tokens = int(dollars / price * 1000) + 1
    return {"calls": 1, "model": model, "tokens_in": tokens,
            "tokens_out": 0}


def test_cost_cap_dollars_hard_stop_warn_release(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path))
    model, price = _priced_model()

    # Defaults: $5/day employee, $1/task (Hughes-approved).
    view = budget.get_employee_budget("bob")
    assert view["policy"]["cost_limit"] == 5.0
    assert view["policy"]["task_cost_limit"] == 1.0
    assert budget.get_task_budget("t-default")["policy"]["cost_limit"] == 1.0

    budget.set_employee_budget("alice", {"cost_limit": 0.50,
                                         "period": "day"})
    view = budget.record_goal_usage(
        "alice", _usage_for_dollars(model, price, 0.30))
    assert view["exceeded"] is False
    assert view["usage"]["cost"] == pytest.approx(0.30, abs=0.02)
    view = budget.record_goal_usage(
        "alice", _usage_for_dollars(model, price, 0.30))
    assert view["exceeded"] is True
    assert view["violations"][0]["kind"] == "cost"
    with pytest.raises(budget.BudgetExceeded):
        budget.require_employee_budget("alice")

    # Explicit release restores headroom; the cap itself is unchanged.
    budget.grant_employee_budget_release("alice", extra_cost=1.0)
    assert budget.require_employee_budget("alice")["exceeded"] is False

    # Warn ratio fires before the cap.
    budget.set_employee_budget("warn", {"cost_limit": 1.0,
                                        "warn_ratio": 0.8})
    view = budget.record_goal_usage(
        "warn", _usage_for_dollars(model, price, 0.85))
    assert view["exceeded"] is False
    assert view["warnings"]
    assert view["warnings"][0]["kind"] == "cost"

    # Task dollar cap hard-stops independently.
    budget.set_task_budget("t1", {"cost_limit": 0.10})
    view = budget.record_task_usage(
        "t1", _usage_for_dollars(model, price, 0.20))
    assert view["exceeded"] is True
    with pytest.raises(budget.BudgetExceeded):
        budget.require_task_budget("t1")


def test_unpriced_usage_honestly_incomplete(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path))
    budget.set_employee_budget("carol", {"cost_limit": 0.01})
    view = budget.record_goal_usage("carol", {
        "calls": 1, "model": "unknown-xyz",
        "tokens_in": 100000, "tokens_out": 100000})
    # Never silently $0-complete: unknown cost is flagged with a note.
    assert view["usage"]["cost_complete"] is False
    assert view["usage"]["cost_unknown_calls"] >= 1
    assert view["notes"]
