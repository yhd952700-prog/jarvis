"""Refresh residual guards: health snapshot refresh, allowlist cache,
external-request flag refresh. Garbage shapes fail closed, never crash,
never read as fresh, never stick single-flight, never ride repr."""
import asyncio
import math
import time

import pytest

from src.gateway import health as h


@pytest.fixture(autouse=True)
def _reset_health():
    saved = (
        h._provider_snapshot, h._provider_snapshot_at,
        h._provider_refresh_in_flight, h._dependency_snapshot,
        h._dependency_snapshot_at, h._dependency_refresh_in_flight,
        h._dependency_refresh_failed_at, h._build_info_snapshot,
        h._build_info_refresh_in_flight, h._build_info_refresh_failed_at,
        h._build_info,
    )
    yield
    (h._provider_snapshot, h._provider_snapshot_at,
     h._provider_refresh_in_flight, h._dependency_snapshot,
     h._dependency_snapshot_at, h._dependency_refresh_in_flight,
     h._dependency_refresh_failed_at, h._build_info_snapshot,
     h._build_info_refresh_in_flight, h._build_info_refresh_failed_at,
     h._build_info) = saved


def test_provider_snapshot_garbage_never_crashes_or_fake_fresh(monkeypatch):
    import src.ai.providers as prov
    monkeypatch.setattr(prov, "ai_provider_status",
                        lambda: {"type": "real", "mode": "live"})
    for at in [float("inf"), float("nan"), ["x"], "now", True, -5,
               time.time() + 3600]:
        h._provider_snapshot = {"type": "stale"}
        h._provider_snapshot_at = at
        h._provider_refresh_in_flight = False
        assert h._provider_snapshot_for_probe()["type"] == "real"
    # "false" in-flight must not block refresh forever
    h._provider_snapshot = {}
    h._provider_snapshot_at = 0
    h._provider_refresh_in_flight = "false"
    assert h._provider_snapshot_for_probe()["type"] == "real"
    # non-dict snapshot / non-dict status: no crash, flight not stuck
    h._provider_snapshot = ["junk"]
    h._provider_snapshot_at = time.time()
    h._provider_refresh_in_flight = False
    assert h._provider_snapshot_for_probe()["type"] == "real"
    monkeypatch.setattr(prov, "ai_provider_status", lambda: ["junk"])
    h._provider_snapshot = {}
    h._provider_snapshot_at = 0
    h._provider_refresh_in_flight = False
    assert h._provider_snapshot_for_probe()["type"] == "unknown"
    assert h._provider_refresh_in_flight is False


def test_dependency_snapshot_garbage_never_crashes_or_backs_off_forever(
        monkeypatch):
    import src.common.dependency_probe as dp
    monkeypatch.setattr(dp, "dependency_health_check",
                        lambda: {"missing": [{"name": "x"}, "junk", 3]})
    for failed in [float("inf"), ["x"], "then"]:
        h._dependency_snapshot = None
        h._dependency_snapshot_at = 0
        h._dependency_refresh_in_flight = False
        h._dependency_refresh_failed_at = failed
        check, stale, _age = h._dependency_snapshot_for_probe()
        assert check == {"missing": [{"name": "x"}]}
        assert stale is False
    # tampered stored snapshot / stamps: memory + peek never crash
    h._dependency_snapshot = "junk"
    h._dependency_snapshot_at = ["x"]
    h._dependency_refresh_in_flight = "false"
    h._dependency_refresh_failed_at = float("inf")
    check, stale, age = h._dependency_snapshot_memory()
    assert check is None and stale is True and age is None
    check, stale, age = h._dependency_snapshot_peek()
    assert check is None and stale is True
    # non-dict check result: fail closed, flight not stuck
    monkeypatch.setattr(dp, "dependency_health_check", lambda: "junk")
    h._dependency_snapshot = None
    h._dependency_snapshot_at = 0
    h._dependency_refresh_in_flight = False
    h._dependency_refresh_failed_at = 0
    check, stale, _age = h._dependency_snapshot_for_probe()
    assert check is None and stale is True
    assert h._dependency_refresh_in_flight is False


def test_build_info_snapshot_garbage_never_crashes_or_backs_off_forever():
    h._build_info = lambda: {"commit": "abc"}
    for failed in [float("inf"), ["x"], "then"]:
        h._build_info_snapshot = None
        h._build_info_refresh_in_flight = False
        h._build_info_refresh_failed_at = failed
        assert h._build_info_snapshot_for_probe() == {"commit": "abc"}
    h._build_info_snapshot = ["junk"]
    h._build_info_refresh_in_flight = False
    h._build_info_refresh_failed_at = 0
    assert h._build_info_snapshot_memory() == {}
    assert h._build_info_snapshot_for_probe() == {"commit": "abc"}
    # non-dict info: unknown, flight not stuck
    h._build_info = lambda: ["junk"]
    h._build_info_snapshot = None
    h._build_info_refresh_in_flight = False
    h._build_info_refresh_failed_at = 0
    assert h._build_info_snapshot_for_probe() == {}
    assert h._build_info_refresh_in_flight is False


def test_run_refresh_garbage_timeout_judged():
    for timeout in ["false", ["x"], math.nan, math.inf, True, -1, 0,
                    10 ** 9]:
        out = asyncio.run(asyncio.wait_for(
            h._run_refresh(lambda: 42, timeout=timeout), 5))
        assert out == 42


def test_allowlist_cache_garbage_never_splits_bare_string(monkeypatch,
                                                         tmp_path):
    from src.ai import net_guard as ng
    missing = tmp_path / "allowlist.json"
    monkeypatch.setattr(ng, "allowlist_path", lambda: str(missing))
    saved = dict(ng._ALLOWLIST_CACHE)
    try:
        ng._ALLOWLIST_CACHE.update({
            "path": str(missing), "mtime": None, "size": None,
            "hosts": "evil.example", "entries": "junk"})
        hosts, entries = ng.load_owner_allowlist()
        assert hosts == set() and entries == []
        ng._ALLOWLIST_CACHE.update({
            "path": str(missing), "mtime": None, "size": None,
            "hosts": {"ok.example", 3, None, ""},
            "entries": [{"host": "ok.example"}, "junk"]})
        hosts, entries = ng.load_owner_allowlist()
        assert hosts == {"ok.example"}
        assert entries == [{"host": "ok.example"}]
    finally:
        ng._ALLOWLIST_CACHE.clear()
        ng._ALLOWLIST_CACHE.update(saved)


def test_refresh_flags_garbage_fail_closed_no_repr():
    from src.ai.external_requests import _refresh_flags
    cases = [
        ({"floor_margin": ["x"], "catalog": []}, {"lines": []}),
        ({"floor_margin": "0.25", "catalog": []}, {"lines": "abc"}),
        ({"floor_margin": "0.25",
          "catalog": [{"sku": "A", "moq": 10}]},
         {"lines": [{"sku": "A", "name": "n", "qty": ["x"]}]}),
        ({"floor_margin": "0.25",
          "catalog": [{"sku": "A", "moq": 1}]},
         {"lines": [{"sku": "A", "name": "n", "qty": 5,
                     "margin": {"secret": 1}}]}),
        ({"floor_margin": "0.25",
          "catalog": ["junk", {"sku": "A", "moq": 1}]},
         {"lines": []}),
        ({"floor_margin": "0.25",
          "catalog": [{"sku": "A", "moq": 1}]},
         {"lines": [{"sku": "A", "name": "n", "qty": 5,
                     "target_currency": {"secret": 1}}]}),
        ({"floor_margin": "nan", "catalog": []}, {"lines": []}),
        ({"floor_margin": "0.25", "catalog": "junk"},
         {"lines": [{"sku": "A", "name": "n", "qty": 5}]}),
    ]
    for profile, req in cases:
        _refresh_flags(profile, req)
        assert req["below_floor"] is True
        assert all("secret" not in flag for flag in req["flags"])
    # healthy line still passes clean
    profile = {"floor_margin": "0.25",
               "catalog": [{"sku": "A", "moq": 1}]}
    req = {"lines": [{"sku": "A", "name": "n", "qty": 5,
                      "margin": "0.50"}]}
    _refresh_flags(profile, req)
    assert req["below_floor"] is False
