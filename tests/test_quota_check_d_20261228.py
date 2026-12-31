"""quota-check-d guard: huge per-type limit, env log echo,
usage snapshot secret echo, metadata split-secret/sensitive keys."""
import logging
import math
from datetime import datetime

import pytest

import src.common.money_amount as ma
from src.common.limit_value import judged_quota_metadata
from src.kernels.resource import (
    Quota, ResourceQuotaManager, ResourceScope, ResourceType,
    default_system_cost_quota)

SECRET = "sk-" + "A" * 40
SPLIT = "s.k-" + "A" * 40


@pytest.fixture(autouse=True)
def _money_stub(monkeypatch):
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
        try:
            v = float(v)
        except OverflowError:
            return None
        return v if math.isfinite(v) and v >= 0 else None
    monkeypatch.setattr(ma, "finite_nonnegative", fn)


def test_huge_limit_per_type_refused():
    m = ResourceQuotaManager()
    for rtype in ResourceType:
        with pytest.raises(ValueError):
            m.create_quota(ResourceScope.L1, "alice", rtype, 1e308)
        with pytest.raises(ValueError):
            Quota(rtype, ResourceScope.L1, "alice", 1e308)
    # defaults and generous real limits keep
    assert m.create_quota(
        ResourceScope.L1, "alice", ResourceType.MEMORY,
        32 * 1024**3).limit == 32 * 1024**3
    assert m.create_quota(
        ResourceScope.L1, "alice", ResourceType.COST, 100).limit == 100
    # mutated huge stored limit reads exhausted, never unlimited
    q = m.get_quota(ResourceScope.L1, "alice", ResourceType.COST)
    q.limit = 1e308
    assert q.available == 0.0
    assert q.utilization == 1.0


def test_env_warning_never_echoes_raw(monkeypatch, caplog):
    monkeypatch.setenv("JARVIS_DEFAULT_COST_QUOTA", SECRET)
    with caplog.at_level(logging.WARNING):
        assert default_system_cost_quota() == 100.0
    assert SECRET not in caplog.text
    monkeypatch.setenv("JARVIS_DEFAULT_COST_QUOTA", "x" * 100000)
    caplog.clear()
    with caplog.at_level(logging.WARNING):
        assert default_system_cost_quota() == 100.0
    assert "x" * 1000 not in caplog.text


def test_usage_snapshot_judges_alloc_id_and_timestamps():
    m = ResourceQuotaManager()
    m.create_quota(ResourceScope.L1, "bob", ResourceType.TOKEN, 100)
    alloc = m.allocate(ResourceType.TOKEN, 10, ResourceScope.L1, "bob")
    alloc.id = SECRET
    alloc.created_at = SECRET
    alloc.expires_at = {"k": SECRET}
    usage = m.get_usage(owner="bob")
    snap = usage[0].allocations[0]
    assert snap.id == ""
    assert type(snap.created_at) is datetime
    assert snap.expires_at is None
    assert snap.quota_id == "L1:bob:token"


def test_metadata_split_secret_and_sensitive_keys_dropped():
    assert judged_quota_metadata({"note": SPLIT}) == {}
    assert judged_quota_metadata({"csrf": "x"}) == {}
    assert judged_quota_metadata({"jwt": "x"}) == {}
    assert judged_quota_metadata(
        {"nested": {"note": SPLIT, "team": "ops"}}) == {
            "nested": {"team": "ops"}}
    assert judged_quota_metadata({"author": "alice"}) == {
        "author": "alice"}
    assert judged_quota_metadata({"team": "ops"}) == {"team": "ops"}


def test_quota_timestamps_judged():
    with pytest.raises(ValueError):
        Quota(ResourceType.COST, ResourceScope.L1, "carol", 10,
              created_at=SECRET)
    q = Quota(ResourceType.COST, ResourceScope.L1, "carol", 10)
    assert type(q.created_at) is datetime
