"""Quota-sweep-b 2026-12-26: quotas must never fail open.

A quota limit/used/amount supplied as NaN/Inf/bool/negative/string
used to become "unlimited", grant capacity, poison totals, or crash
arithmetic. Invalid quota values raise, refuse, or read exhausted --
never unlimited.
"""
import math

import pytest

NAN = float("nan")
INF = float("inf")


def test_quota_direct_bad_fields_raise_and_mutated_bad_reads_exhausted():
    from src.kernels.resource import Quota, ResourceScope, ResourceType

    for kwargs in (
        {"limit": NAN}, {"limit": INF}, {"limit": -1.0}, {"limit": True},
        {"limit": 10.0, "used": -5.0}, {"limit": 10.0, "used": NAN},
        {"limit": 10.0, "reserved": -1.0}, {"limit": 10.0, "reserved": INF},
    ):
        with pytest.raises(ValueError):
            Quota(ResourceType.COST, ResourceScope.L3, "o", **kwargs)
    q = Quota(ResourceType.COST, ResourceScope.L3, "o", limit=10.0, used=4.0)
    assert q.available == 6.0
    q.used = -100.0  # mutated stored value must not grant beyond limit
    assert q.available == 0.0  # fail closed, never grants
    q.used = NAN
    assert q.available == 0.0
    assert q.is_exhausted is True
    assert q.can_allocate(0.01) is False
    assert math.isfinite(q.utilization)


def test_allocate_and_check_bad_amounts_refused_bool_not_one():
    from src.kernels.resource import (
        ResourceQuotaManager, ResourceScope, ResourceType)

    mgr = ResourceQuotaManager()
    mgr.create_quota(ResourceScope.L3, "o", ResourceType.COST, 10.0)
    for bad in (NAN, INF, -1.0, 0.0, True, "junk", None):
        assert mgr.allocate(ResourceType.COST, bad, ResourceScope.L3, "o") is None
        assert mgr.check_availability(
            ResourceType.COST, bad, ResourceScope.L3, "o") is False
    quota = mgr.get_quota(ResourceScope.L3, "o", ResourceType.COST)
    assert quota.reserved == 0.0
    alloc = mgr.allocate(ResourceType.COST, "2.5", ResourceScope.L3, "o")
    assert alloc is not None and alloc.amount == 2.5
    assert quota.reserved == 2.5


def test_create_account_release_store_normalized_numbers():
    from src.kernels.resource import (
        ResourceQuotaManager, ResourceScope, ResourceType)

    mgr = ResourceQuotaManager()
    quota = mgr.create_quota(ResourceScope.L3, "o", ResourceType.COST, "10")
    assert quota.limit == 10.0 and isinstance(quota.limit, float)
    assert mgr.account_spend(ResourceType.COST, "1.5", "o") == 1
    assert quota.used == 1.5
    assert mgr.account_spend(ResourceType.COST, True, "o") == 0
    assert mgr.release(ResourceType.COST, "0.5", ResourceScope.L3, "o") is True
    assert quota.used == 1.0
    # Updating an existing quota with a bad limit keeps the old limit.
    with pytest.raises(ValueError):
        mgr.create_quota(ResourceScope.L3, "o", ResourceType.COST, NAN)
    assert quota.limit == 10.0


def test_commit_bad_allocation_amount_does_not_poison_quota():
    from src.kernels.resource import (
        ResourceQuotaManager, ResourceScope, ResourceType)

    mgr = ResourceQuotaManager()
    quota = mgr.create_quota(ResourceScope.L3, "o", ResourceType.COST, 10.0)
    alloc = mgr.allocate(ResourceType.COST, 3.0, ResourceScope.L3, "o")
    alloc.amount = NAN
    assert mgr.commit(alloc.id) is False
    assert quota.reserved == 3.0 and quota.used == 0.0
    assert mgr.enforce_limits() == []
    quota.used = NAN
    assert mgr.enforce_limits() != []


def test_scan_budget_bad_max_or_consume_never_unlimited():
    from src.intel.models import ScanBudget

    for kwargs in (
        {"max_repos": NAN}, {"max_api_calls": INF}, {"max_tokens": -1},
        {"max_repos": True}, {"max_tokens": 1.5}, {"api_calls_used": -1},
        {"tokens_used": NAN},
    ):
        with pytest.raises(ValueError):
            ScanBudget(**kwargs)
    budget = ScanBudget(max_repos=1, max_api_calls=1, max_tokens=10)
    for bad in (NAN, INF, True, 1.5, "3"):
        with pytest.raises(ValueError):
            budget.consume_tokens(bad)
    assert budget.tokens_used == 0
    budget.consume_tokens(10)
    assert budget.tokens_used == 10
