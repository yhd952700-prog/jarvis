"""限流配额扫查（2026-12-26）：真缺陷先红后绿。

1. 全局限流被 API key scope 桶覆盖：limit_per_minute=2 时 admin
   scope 桶 1000/10s 直接绕过配置的全局预算。
2. 桶 scope 降级不生效：已建 admin 桶在 scope 变 readonly 后仍按
   admin 容量放行（活跃桶永不 idle 清扫）。
3. TOTP 尝试限流 check/record 分离：并发突发全部先过 check 再
   逐个记账，5 次上限在并发下失效（与登录节流 reserve 同类）。
4. 预算/放行/Key spend_cap 的 NaN/Inf：NaN 比较恒 False 穿过
   负数检查，落盘后上限永不触发（fail-open）；存量坏 policy
   _safe_policy 未校验 base 值，坏值不退默认。
5. integrations check/mark 分离：并发线程全部过 check 后才
   mark，每分钟上限在并发下失效。
"""

import math
import threading

import pytest


# ---------------------------------------------------------------- gateway
def _request(path="/v1/chat"):
    from starlette.requests import Request

    scope = {"type": "http", "path": path, "headers": [],
             "client": ("127.0.0.1", 1)}
    return Request(scope)


class _Key:
    def __init__(self, scopes):
        self.id = "k1"
        self.scopes = scopes


def test_global_limit_not_overridden_by_api_key_scope():
    from src.gateway.rate_limiter import GlobalRateLimitMiddleware

    async def app(scope, receive, send):  # pragma: no cover
        pass

    mw = GlobalRateLimitMiddleware(app, limit_per_minute=2)
    identity = ("key:k1", _Key(["admin"]))
    results = [mw._limiter.check_rate_limit(_request(), identity=identity)[0]
               for _ in range(3)]
    assert results == [True, True, False]


def test_bucket_scope_downgrade_takes_effect():
    from src.gateway.rate_limiter import RateLimiter

    limiter = RateLimiter(default_capacity=100, default_rate=1.0)
    identity_admin = ("key:k1", _Key(["admin"]))
    allowed, info = limiter.check_rate_limit(_request(), identity=identity_admin)
    assert allowed and info["limit"] == 1000
    identity_ro = ("key:k1", _Key(["readonly"]))
    allowed, info = limiter.check_rate_limit(_request(), identity=identity_ro)
    assert info["limit"] == 100


def test_bucket_scope_priority_is_highest_not_first():
    from src.gateway.rate_limiter import RateLimiter

    limiter = RateLimiter(default_capacity=100, default_rate=1.0)
    identity = ("key:k2", _Key(["readonly", "admin"]))
    _allowed, info = limiter.check_rate_limit(_request(), identity=identity)
    assert info["limit"] == 1000


# ------------------------------------------------------------------- totp
def test_totp_concurrent_burst_respects_attempt_limit(monkeypatch):
    from src.gateway import totp

    totp.reset_rate_limit()
    record = totp._empty_record()
    record["enabled"] = True
    monkeypatch.setattr(totp, "_get_record", lambda p: dict(record))
    monkeypatch.setattr(totp, "_put_record", lambda p, r: None)
    monkeypatch.setattr(totp, "_decrypt_secret", lambda p, s: "JBSWY3DPEHPK3PXP")

    def _slow_verify(s, c, now=None):
        import time as _t
        _t.sleep(0.05)
        return None
    monkeypatch.setattr(totp, "verify_totp_code", _slow_verify)

    outcomes = []
    barrier = threading.Barrier(12)

    def attempt():
        barrier.wait()
        try:
            totp.verify_login_second_factor("alice", "000000")
            outcomes.append("ok")
        except totp.TotpError:
            outcomes.append("invalid")
        except Exception as exc:  # deny(429) 不是 TotpError
            outcomes.append(getattr(exc, "status_code", type(exc).__name__))

    threads = [threading.Thread(target=attempt) for _ in range(12)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    # 5 次真校验失败，其余 7 次必须被限流拦下（429），不得 12 次全校验
    assert outcomes.count("invalid") == totp.ATTEMPT_LIMIT
    assert outcomes.count(429) == 12 - totp.ATTEMPT_LIMIT
    totp.reset_rate_limit()


# ----------------------------------------------------------------- budget
def test_budget_cost_nan_inf_rejected():
    from src.ai.budget import BudgetError, _optional_cost

    for bad in (float("nan"), float("inf"), "nan", "inf"):
        with pytest.raises(BudgetError):
            _optional_cost(bad)


def test_budget_int_nonfinite_rejected():
    from src.ai.budget import BudgetError, _optional_int

    for bad in (float("inf"), float("nan"), 1.5):
        with pytest.raises(BudgetError):
            _optional_int(bad, "上限", maximum=1000)


def test_budget_stored_bad_policy_falls_back_to_default():
    from src.ai.budget import _empty_policy, _safe_policy

    for bad in ({"cost_limit": float("nan")}, {"cost_limit": "abc"},
                {"cost_limit": -5}, {"calls_limit": -1},
                {"period": "year"}, {"warn_ratio": 7}):
        policy = _safe_policy(bad)
        assert policy == _empty_policy(), bad


def test_budget_release_nan_inf_rejected(monkeypatch, tmp_path):
    from src.ai import budget

    monkeypatch.setattr(budget, "default_path",
                        lambda: str(tmp_path / "budgets.json"))
    monkeypatch.setattr(budget, "legacy_default_path",
                        lambda: str(tmp_path / "legacy.json"))
    for kwargs in ({"extra_cost": float("nan")},
                   {"extra_cost": float("inf")},
                   {"extra_cost": 1.0, "hours": float("nan")}):
        with pytest.raises(budget.BudgetError):
            budget.grant_employee_budget_release("alice", **kwargs)


def test_key_limits_spend_cap_nan_inf_rejected(tmp_path):
    from src.ai.key_limits import KeyLimitStore

    store = KeyLimitStore(db_path=str(tmp_path / "key_limits.sqlite3"))
    for bad in (float("nan"), float("inf")):
        with pytest.raises(ValueError):
            store.set_limits("cfg1", spend_cap=bad)
    with pytest.raises(ValueError):
        store.set_limits("cfg1", period_days=float("inf"))


# ------------------------------------------------------------ integrations
def test_adapter_concurrent_check_mark_respects_minute_limit():
    from src.integrations.base_adapter import (
        BaseIntegrationAdapter,
        IntegrationConfig,
        RateLimitError,
    )

    class _Adapter(BaseIntegrationAdapter):
        def connect(self):
            return True

        def disconnect(self):
            return True

        def test_connection(self):
            return True

        def get_status(self):
            return None

    config = IntegrationConfig(
        name="t", base_url="https://example.invalid",
        rate_limit_per_minute=3, rate_limit_per_hour=1000)
    adapter = _Adapter(config)
    # 窗口锚定到当前分钟尾部：超限等待 >30s 走 raise 分支，不真睡
    import time as _time

    adapter._rate_limit.minute_window_start = _time.time()
    adapter._rate_limit.hour_window_start = _time.time()

    _orig_mark = adapter._mark_request

    def _slow_mark():
        import time as _t
        _t.sleep(0.05)
        _orig_mark()
    adapter._mark_request = _slow_mark
    outcomes = []
    barrier = threading.Barrier(10)

    def call():
        barrier.wait()
        try:
            adapter._check_rate_limit()
            adapter._mark_request()
            outcomes.append("ok")
        except RateLimitError:
            outcomes.append("limited")

    threads = [threading.Thread(target=call) for _ in range(10)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert outcomes.count("ok") == 3
    assert outcomes.count("limited") == 7
    assert math.isfinite(adapter._rate_limit.retry_after)
