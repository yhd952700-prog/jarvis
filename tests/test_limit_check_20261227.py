"""Limit-check 2026-12-27: resource quota identity/metadata shapes.

Numeric quota judgement was covered 2026-12-26. Residual: container
owner partially wrote a quota then crashed unhashable, secret
metadata/purpose rode along verbatim, garbage scope/type crashed,
unhashable ids crashed commit/release, and mutated buckets crashed
account_spend/release while usage echoed the container back.
"""
import pytest

SECRET = {"api_key": "SECRET"}


def _mgr():
    from src.kernels.resource import ResourceQuotaManager
    return ResourceQuotaManager()


def test_container_owner_rejected_no_partial_write():
    from src.kernels.resource import ResourceScope, ResourceType
    mgr = _mgr()
    before = len(mgr.get_all_quotas())
    for bad in (SECRET, ["x"], "", "  ", "x" * 300, None, 7):
        with pytest.raises(ValueError):
            mgr.create_quota(ResourceScope.L3, bad, ResourceType.COST, 10)
    assert len(mgr.get_all_quotas()) == before
    assert "SECRET" not in repr(mgr.get_usage())


def test_garbage_scope_and_type_rejected_not_crash():
    from src.kernels.resource import ResourceScope, ResourceType
    mgr = _mgr()
    with pytest.raises(ValueError):
        mgr.create_quota("L3", "o", ResourceType.COST, 10)
    with pytest.raises(ValueError):
        mgr.create_quota(ResourceScope.L3, "o", "cost", 10)
    assert mgr.get_quota("L3", "o", ResourceType.COST) is None
    assert mgr.get_quota(ResourceScope.L3, ["o"], ResourceType.COST) is None
    assert mgr.allocate("cost", 1, ResourceScope.L3, "o") is None
    assert mgr.check_availability(
        ResourceType.COST, 1, "L3", "o") is False


def test_secret_metadata_and_purpose_never_ride():
    from src.kernels.resource import ResourceScope, ResourceType
    mgr = _mgr()
    quota = mgr.create_quota(ResourceScope.L3, "o", ResourceType.COST, 10,
                             metadata=SECRET)
    assert "SECRET" not in repr(quota.metadata)
    alloc = mgr.allocate(ResourceType.COST, 1, ResourceScope.L3, "o",
                         purpose=SECRET, metadata=SECRET)
    assert alloc is not None
    assert "SECRET" not in repr(alloc.purpose)
    assert "SECRET" not in repr(alloc.metadata)


def test_unhashable_ids_and_owners_do_not_crash():
    from src.kernels.resource import ResourceScope, ResourceType
    mgr = _mgr()
    mgr.create_quota(ResourceScope.L3, "o", ResourceType.COST, 10)
    assert mgr.commit(["x"]) is False
    assert mgr.release(ResourceType.COST, 1, ResourceScope.L3, "o",
                       allocation_id=["x"]) is False
    assert mgr.get_all_quotas(["x"]) == []
    assert mgr.get_allocations_by_owner(SECRET) == []
    assert mgr.get_allocation(["x"]) is None
    assert mgr.account_spend(ResourceType.COST, 1, SECRET) == 0


def test_mutated_buckets_fail_closed_no_echo():
    from src.kernels.resource import ResourceScope, ResourceType
    mgr = _mgr()
    quota = mgr.create_quota(ResourceScope.L3, "o", ResourceType.COST, 10)
    quota.used = SECRET
    assert mgr.account_spend(ResourceType.COST, 1, "o") == 0
    assert mgr.release(ResourceType.COST, 1, ResourceScope.L3, "o") is False
    usage = mgr.get_usage(owner="o")
    assert usage and "SECRET" not in repr(usage)
    assert usage[0].used == 0.0 and usage[0].available == 0.0
    assert mgr.stats()["violations"] >= 1


def test_good_path_unchanged():
    from src.kernels.resource import ResourceScope, ResourceType
    mgr = _mgr()
    mgr.create_quota(ResourceScope.L3, "o", ResourceType.COST, 10,
                     metadata={"note": "ok"})
    alloc = mgr.allocate(ResourceType.COST, 2, ResourceScope.L3, "o",
                         purpose="work")
    assert alloc is not None and alloc.purpose == "work"
    assert mgr.commit(alloc.id) is True
    assert mgr.account_spend(ResourceType.COST, 1, "o") == 1
    usage = mgr.get_usage(owner="o")
    assert usage[0].used == 3.0
