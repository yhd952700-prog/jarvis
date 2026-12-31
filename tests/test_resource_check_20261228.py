"""resource-check 20261228 guard: residual resource shapes."""
from __future__ import annotations

import math

from src.ai import resource_steward as steward
from src.kernels.resource import (
    Quota, ResourceQuotaManager, ResourceScope, ResourceType)


def test_allocation_id_full_and_unique():
    m = ResourceQuotaManager()
    a = m.allocate(ResourceType.CPU, 1.0, ResourceScope.L3, "system", "x")
    b = m.allocate(ResourceType.CPU, 1.0, ResourceScope.L3, "system", "y")
    assert a is not None and b is not None
    assert len(a.id) >= 32 and a.id != b.id
    assert m.get_allocation(a.id) is a


def test_utilization_and_stats_finite():
    q = Quota(ResourceType.CPU, ResourceScope.L3, "u", 1_000_000.0,
              used=1e308, reserved=1e308)
    assert math.isfinite(q.utilization) and q.utilization >= 2.0
    m = ResourceQuotaManager()
    # ci38: quota ceiling (quota-check-d) refuses 1e308 limits;
    # saturation is judged at the ceiling, direct Quota above
    # still covers the astronomical utilization shape.
    m.create_quota(ResourceScope.L3, "big1", ResourceType.CPU, 1_000_000.0)
    m.create_quota(ResourceScope.L3, "big2", ResourceType.CPU, 1_000_000.0)
    cpu = m.stats()["by_type"]["cpu"]
    assert math.isfinite(cpu["total_limit"])
    assert math.isfinite(cpu["total_used"])


def test_get_usage_sanitizes_mutated_allocation():
    m = ResourceQuotaManager()
    al = m.allocate(ResourceType.CPU, 1.0, ResourceScope.L3, "system", "ok")
    assert al is not None
    al.purpose = "sk-" + "a" * 24
    al.owner = "ｓｙｓｔｅｍ"
    al.metadata = {"api_key": "sk-" + "b" * 24}
    usage = [u for u in m.get_usage(owner="system") if u.allocations]
    assert usage and usage[0].owner == "system"
    shown = usage[0].allocations[0]
    assert "sk-" not in shown.purpose
    assert shown.owner == "system"
    assert "sk-" not in str(shown.metadata)


def test_weight_facts_exact_bounded():
    ran = []

    class EvilFloat(float):
        def __float__(self):
            ran.append(1)
            return 99.0

    class EvilStr(str):
        pass

    assert steward._weight_facts(EvilFloat(1)) == {"weight_kind": "other"}
    assert steward._weight_facts(EvilStr("heavy")) == {"weight_kind": "other"}
    assert ran == []
    giant = steward._weight_facts(10 ** 400)
    assert giant["weight_kind"] == "number"
    assert math.isfinite(giant["weight_number"]) and giant["weight_number"] >= 3
    assert steward._weight_facts("x" * 100000) == {"weight_kind": "other"}
    assert steward._weight_facts("heavy")["weight_text"] == "heavy"
    assert steward._weight_facts(2)["weight_number"] == 2.0


def test_pressure_never_throws(monkeypatch):
    steward._reset_for_tests()
    monkeypatch.setattr(steward, "CACHE_TTL_SEC", 0.0)
    monkeypatch.setattr(steward, "_sample_system",
                        lambda: (10.0, 10.0, "psutil"))
    monkeypatch.setattr(steward, "_core_call",
                        lambda method, params: {"owner_active": False})
    info = steward.pressure()
    assert info["level"] == "strained"  # malformed verdict fails closed
    steward._reset_for_tests()
    monkeypatch.setattr(steward, "_sample_system",
                        lambda: (10 ** 400, 10.0, "psutil"))
    monkeypatch.setattr(steward, "_core_call", lambda method, params: {
        "owner_active": False, "sampling_unavailable": True,
        "raw_level": None, "level": "normal",
        "pending_level": None, "pending_count": 0})
    info = steward.pressure()
    assert info["cpu_pct"] is None and info["level"] == "normal"
    steward._reset_for_tests()
