"""Wave 3 P1(a)：高负载身份校验超时致写操作 503、无重试。

验收（改动面最小的一种：后端同一解析任务再等一个预算，重试一次）：
- 身份解析第一次超时、第二次预算内完成 → 请求成功，不 503；
- 第一次超时不记连续超时（只是慢，不是死了）；
- 两次预算都超时 → 仍按原口径 503（IdentityCheckTimeout），不多等；
- 重试不重复提交解析任务、不重复弃置 lane（每请求最多弃置一条）。
"""

from __future__ import annotations

import asyncio
import time

import pytest
from fastapi import Request

from src.gateway import rate_limiter as rl


def _request():
    scope = {
        "type": "http",
        "path": "/v1/workbench/bots",
        "headers": [],
        "client": ("127.0.0.1", 1),
        "query_string": b"",
    }
    return Request(scope)


def test_identity_timeout_retried_once_then_succeeds(monkeypatch):
    """0.08s 解析、单预算 0.05s：第一次超时后重试一次，在第二预算内完成。"""
    monkeypatch.setenv("JARVIS_IDENTITY_TIMEOUT_SECONDS", "0.05")
    limiter = rl.RateLimiter()
    calls = {"n": 0}

    def slow_then_done(_request, _trusted=()):
        calls["n"] += 1
        time.sleep(0.08)
        return "ip:127.0.0.1", None

    monkeypatch.setattr(limiter, "_identity", slow_then_done)
    before = rl._consecutive_identity_timeouts
    t0 = time.monotonic()
    identity = asyncio.run(rl.resolve_identity_off_loop(limiter, _request(), ()))
    elapsed = time.monotonic() - t0
    assert identity == ("ip:127.0.0.1", None)
    # 同一任务再等一个预算：只提交一次（不重复读撤销库、不重复弃置 lane）。
    assert calls["n"] == 1, f"重试不应重复提交解析任务，实际 {calls['n']} 次"
    # 第一预算 0.05s 已耗尽才成功：不是一次就过的快路径。
    assert elapsed >= 0.05, f"应在第一预算超时后才成功，实际 {elapsed:.3f}s"
    assert elapsed < 0.5, f"不应多等，实际 {elapsed:.3f}s"
    assert rl._consecutive_identity_timeouts == before, (
        "第一次超时不应记连续超时（成功后计数不变）"
    )


def test_identity_timeout_twice_still_503s(monkeypatch):
    """0.4s 解析、单预算 0.05s：两预算都超时 → 仍按原口径 503，不多等。"""
    monkeypatch.setenv("JARVIS_IDENTITY_TIMEOUT_SECONDS", "0.05")
    limiter = rl.RateLimiter()
    calls = {"n": 0}

    def always_slow(_request, _trusted=()):
        calls["n"] += 1
        time.sleep(0.4)
        return "ip:127.0.0.1", None

    monkeypatch.setattr(limiter, "_identity", always_slow)
    t0 = time.monotonic()
    with pytest.raises(rl.IdentityCheckTimeout):
        asyncio.run(rl.resolve_identity_off_loop(limiter, _request(), ()))
    elapsed = time.monotonic() - t0
    assert calls["n"] == 1, f"重试不应重复提交解析任务，实际 {calls['n']} 次"
    assert elapsed >= 0.09, f"应等满两预算再 503，实际 {elapsed:.3f}s"
    assert elapsed < 1.0, f"不应超过两预算太多，实际 {elapsed:.3f}s"
