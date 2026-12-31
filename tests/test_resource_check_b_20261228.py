"""resource-check-b 20261228 guard: residual resource shapes."""
from __future__ import annotations

import math

from src.ai import resource_steward as steward
from src.kernels.resource import (
    ResourceQuotaManager, ResourceScope, ResourceType)

_BASE = {"owner_active": False, "sampling_unavailable": False,
         "raw_level": "strained", "level": "strained",
         "pending_level": None, "pending_count": 0}


def _pressure(monkeypatch, sample, verdict):
    steward._reset_for_tests()
    monkeypatch.setattr(steward, "CACHE_TTL_SEC", 0.0)
    if isinstance(sample, Exception):
        def boom():
            raise sample
        monkeypatch.setattr(steward, "_sample_system", boom)
    else:
        monkeypatch.setattr(steward, "_sample_system", lambda: sample)
    monkeypatch.setattr(steward, "_core_call",
                        lambda method, params: verdict)
    return steward.pressure()


def test_pressure_verdict_values_fail_closed(monkeypatch):
    # A string "false" sampling flag read truthy and returned
    # conservatively-normal on a 99% machine (fail-open).
    info = _pressure(monkeypatch, (99.0, 99.0, "psutil"),
                     {**_BASE, "sampling_unavailable": "false",
                      "level": "normal", "raw_level": "normal"})
    assert info["level"] == "strained"
    # Garbage level/pending values were returned and stored;
    # downstream reads an unknown level as normal.
    info = _pressure(monkeypatch, (99.0, 99.0, "psutil"),
                     {**_BASE, "level": "sk-" + "a" * 24,
                      "raw_level": "sk-" + "b" * 24,
                      "pending_level": "x" * 5000,
                      "pending_count": "lots",
                      "owner_active": "false"})
    assert info["level"] == "strained"
    assert "sk-" not in info["reason"]
    assert steward._level == "normal"  # garbage never stored
    assert steward._pending_level is None
    # Sample failed but verdict claims sampling available:
    # pressure() raised TypeError despite never-throw contract.
    info = _pressure(monkeypatch, RuntimeError("no psutil"), dict(_BASE))
    assert info["level"] == "strained" and info["cpu_pct"] is None
    steward._reset_for_tests()


def test_throttle_garbage_decision_defers(monkeypatch):
    steward._reset_for_tests()
    monkeypatch.setattr(steward, "_core_call",
                        lambda method, params: {"decision": "RUN!!"})
    assert steward.throttle_decision("heavy") == "defer"

    def core(method, params):
        if params.get("level") is None:
            return {"decision": None}
        return {"decision": "ｄｅｆｅｒ"}

    monkeypatch.setattr(steward, "_core_call", core)
    monkeypatch.setattr(steward, "pressure",
                        lambda: {"level": "strained",
                                 "owner_active": False})
    # Fullwidth shadow decision is not "defer" downstream;
    # unknown decisions fail closed here.
    assert steward.throttle_decision("heavy") == "defer"
    steward._reset_for_tests()


def test_account_spend_saturates_finite():
    m = ResourceQuotaManager()
    m.create_quota(ResourceScope.L3, "big", ResourceType.CPU, 1_000_000.0)
    assert m.account_spend(ResourceType.CPU, 1e308, "big") == 1
    assert m.account_spend(ResourceType.CPU, 1e308, "big") == 1
    quota = m.get_quota(ResourceScope.L3, "big", ResourceType.CPU)
    assert math.isfinite(quota.used)
    assert m.release(ResourceType.CPU, 1.0, ResourceScope.L3, "big")
