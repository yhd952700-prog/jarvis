"""quota-check-b guard: allocation release/commit/expiry defects."""
import math
from datetime import datetime, timedelta, timezone

import pytest

import src.common.money_amount as ma
from src.kernels.resource import (
    ResourceQuotaManager, ResourceScope, ResourceType,
    default_system_cost_quota,
)


@pytest.fixture(autouse=True)
def _money_stub(monkeypatch):
    # Sparse tree has no sidecar; stub with the authority's
    # documented semantics (exact types, finite, >= 0).
    def fn(v):
        if type(v) is bool or v is None:
            return None
        if type(v) is str:
            try:
                v = float(v)
            except ValueError:
                return None
        if type(v) not in (int, float):
            return None
        v = float(v)
        return v if math.isfinite(v) and v >= 0 else None
    monkeypatch.setattr(ma, "finite_nonnegative", fn)


def _mgr():
    m = ResourceQuotaManager()
    m.create_quota(ResourceScope.L3, "alice", ResourceType.COST, 100)
    return m


def test_release_capped_to_allocation_and_matched():
    m = _mgr()
    a = m.allocate(ResourceType.COST, 10, ResourceScope.L3, "alice", "x")
    b = m.allocate(ResourceType.COST, 10, ResourceScope.L3, "alice", "y")
    q = m.get_quota(ResourceScope.L3, "alice", ResourceType.COST)
    # mismatch owner/scope/type must not release alice's allocation
    assert m.release(ResourceType.TOKEN, 5, ResourceScope.L0,
                     "mallory", a.id) is False
    assert q.reserved == 20
    # over-release frees only this allocation, never b's reserve
    assert m.release(ResourceType.COST, 20, ResourceScope.L3,
                     "alice", a.id) is True
    assert q.reserved == 10
    assert m.get_allocation(b.id) is not None


def test_expired_allocation_rejected_and_uncommittable():
    m = _mgr()
    past = datetime.now(timezone.utc) - timedelta(days=1)
    assert m.allocate(ResourceType.COST, 10, ResourceScope.L3,
                      "alice", "exp", expires_at=past) is None
    assert m.allocate(ResourceType.COST, 10, ResourceScope.L3,
                      "alice", "bad", expires_at="tomorrow") is None
    a = m.allocate(ResourceType.COST, 10, ResourceScope.L3, "alice", "ok",
                   expires_at=datetime.now(timezone.utc)
                   + timedelta(hours=1))
    assert a is not None
    a.expires_at = past  # mutated stored row
    assert m.commit(a.id) is False


def test_commit_string_bucket_and_evil_id():
    m = _mgr()
    a = m.allocate(ResourceType.COST, 10, ResourceScope.L3, "alice", "s")
    q = m.get_quota(ResourceScope.L3, "alice", ResourceType.COST)
    q.reserved = "50"  # mutated stored bucket: judge, never crash
    assert m.commit(a.id) is True
    assert q.reserved == 40 and q.used == 10

    class Evil(str):
        def __hash__(self):
            raise AssertionError("evil hook ran")
    b = m.allocate(ResourceType.COST, 5, ResourceScope.L3, "alice", "e")
    assert m.commit(Evil(b.id)) is False
    assert m.get_allocation(Evil(b.id)) is None


def test_parent_quota_skips_insufficient(monkeypatch):
    m = ResourceQuotaManager()
    m.create_quota(ResourceScope.L4, "bob", ResourceType.COST, 5)
    m.create_quota(ResourceScope.L5, "bob", ResourceType.COST, 1000)
    a = m.allocate(ResourceType.COST, 100, ResourceScope.L3, "bob", "p")
    assert a is not None
    assert a.quota_id.startswith("L5:")


def test_env_cost_quota_bounded_and_reserved_violation(monkeypatch):
    monkeypatch.setenv("JARVIS_DEFAULT_COST_QUOTA", "1e308")
    assert default_system_cost_quota() == 100.0
    monkeypatch.setenv("JARVIS_DEFAULT_COST_QUOTA", "250")
    assert default_system_cost_quota() == 250.0
    m = _mgr()
    q = m.get_quota(ResourceScope.L3, "alice", ResourceType.COST)
    q.reserved = 999
    assert m.enforce_limits() != []


def test_parent_allocation_releasable_from_requested_scope():
    m = ResourceQuotaManager()
    m.create_quota(ResourceScope.L5, "bob", ResourceType.COST, 1000)
    a = m.allocate(ResourceType.COST, 100, ResourceScope.L3, "bob", "p")
    assert a is not None
    assert m.release(ResourceType.COST, 100, ResourceScope.L3,
                     "bob", a.id) is True
