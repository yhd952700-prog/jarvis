"""quota-check-c guard: namespace/alias owner, reserved alloc id,
giant cost crash, aware expiry crash, metadata shadow keys."""
import math
from datetime import datetime, timedelta, timezone

import pytest

import src.common.money_amount as ma
from src.common.limit_value import (
    judged_allocation_id, judged_quota_cost, judged_quota_expiry,
    judged_quota_metadata, judged_quota_owner)
from src.kernels.resource import (
    ResourceQuotaManager, ResourceScope, ResourceType)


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
        v = float(v)
        return v if math.isfinite(v) and v >= 0 else None
    monkeypatch.setattr(ma, "finite_nonnegative", fn)


def test_namespace_alias_reserved_owner_refused():
    for bad in ("agent:alice", "bot:alice", "space:ops",
                "human/alice", "CON", "con.txt", "nul", "COM1",
                "alice.", "alice:ads", "a/b", "../alice", "null",
                "undefined"):
        assert judged_quota_owner(bad) is None, bad
    for good in ("alice", "system", "café", "中文", "con artist"):
        assert judged_quota_owner(good) == good, good
    m = ResourceQuotaManager()
    with pytest.raises(ValueError):
        m.create_quota(ResourceScope.L1, "agent:alice",
                       ResourceType.COST, 100)
    assert m.allocate(ResourceType.COST, 1, ResourceScope.L1,
                      "agent:alice") is None


def test_reserved_punctuation_allocation_id_refused():
    for bad in ("null", "undefined", "global_legacy", "..",
                "...", "---", "___", "CON"):
        assert judged_allocation_id(bad) is None, bad
    assert judged_allocation_id("a1b2-c3_d4.e5") == "a1b2-c3_d4.e5"


def test_giant_cost_no_crash():
    assert judged_quota_cost(10 ** 400) is None
    assert judged_quota_cost(-(10 ** 400)) is None
    assert judged_quota_cost(5) == 5.0


def test_aware_expiry_no_crash():
    now = datetime.now(timezone.utc)
    out = judged_quota_expiry(now + timedelta(days=1), now)
    assert out is not False and out is not None
    naive = datetime.now()
    out = judged_quota_expiry(
        datetime.now(timezone.utc) + timedelta(days=1), naive)
    assert out is not False and out is not None
    assert judged_quota_expiry(now - timedelta(days=1), now) is False


def test_metadata_shadow_duplicate_keys_refused():
    assert judged_quota_metadata({"Name": "a", "name": "b"}) == {}
    assert judged_quota_metadata({"ｎame": "a", "name": "b"}) == {}
    assert judged_quota_metadata({"team": "ops"}) == {"team": "ops"}
