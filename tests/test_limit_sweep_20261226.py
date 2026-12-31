"""Limit sweep: caps must never become unlimited/crash on bad values."""
import math

import pytest


def test_delegation_caps_clamped():
    from src.ai.delegation_registry import DelegationRegistry
    r = DelegationRegistry(recent_cap=math.inf, max_depth=10**9)
    assert r._recent_cap == 200
    assert r._max_depth == 32
    r2 = DelegationRegistry(recent_cap=True, max_depth=math.nan)
    assert r2._recent_cap == 200 and r2._max_depth == 8


def test_decomposer_and_goal_graph_caps():
    from src.ai.goal_task_graph import GoalTaskGraph
    from src.ai.llm_decomposer import LLMTaskDecomposer
    d = LLMTaskDecomposer(inner=object(), max_tasks=math.inf)
    assert d._max_tasks == 8
    g = GoalTaskGraph(provider=object(), max_decomposition_depth=-5,
                      max_tasks_per_goal=10**9, enable_observability=False)
    assert g.max_decomposition_depth == 1
    assert g.max_tasks_per_goal == 200


def test_ttl_cache_cap_validated():
    from src.common.ttl_cache import BoundedTtlDict
    for bad in (math.inf, math.nan, True, 10**9, 0, -1):
        with pytest.raises(ValueError):
            BoundedTtlDict(max_entries=bad)


def test_env_caps_clamped(monkeypatch):
    monkeypatch.setenv("JARVIS_CHAT_MAX_SESSIONS", "999999999")
    from src.gateway.chat import _max_sessions
    assert _max_sessions() == 10000
    monkeypatch.setenv("JARVIS_CHAT_MAX_SESSIONS", "-3")
    assert _max_sessions() == 1


def test_overload_guard_cap_clamped():
    from src.gateway.main import OverloadGuardMiddleware
    m = OverloadGuardMiddleware(app=None, max_in_flight=10**9, shedder=object())
    assert m.max_in_flight == 10000
    m2 = OverloadGuardMiddleware(app=None, max_in_flight=math.inf, shedder=object())
    assert m2.max_in_flight == 150


def test_fence_cap_clamped():
    from src.kernels.execution.fence import (
        ExecutorFence, InMemoryExecutorLease)
    f = ExecutorFence(InMemoryExecutorLease(), max_executors=10**9)
    assert f.max_executors == 10000
    f2 = ExecutorFence(InMemoryExecutorLease(), max_executors=math.inf)
    assert f2.max_executors == 1
