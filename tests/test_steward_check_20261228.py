"""steward-check: residual steward shapes (giant-int crash,
tampered lock/client, contract envelope/unwrap/sidecar garbage,
activity symlink touch, non-finite weight, shadow backup decision).
"""
import os
import time

import pytest

from src.common.pressure_value import (
    judged_cache_fresh, judged_pressure_result, judged_sample_pct,
    judged_stamp_or_none)

SECRET = "sk-" + "b" * 40


def test_giant_int_never_crashes_judgement():
    assert judged_sample_pct(10**400) is None
    assert judged_stamp_or_none(10**400) is None
    assert judged_cache_fresh(10**400, 100.0, 3.0) is False
    assert judged_cache_fresh(100.0, 100.0, 0.0) is False
    assert judged_cache_fresh(100.0, 100.0, 3.0) is True
    out = judged_pressure_result(
        {"level": "normal", "cpu_pct": 10**400, "mem_pct": 1,
         "owner_active": True, "reason": "x"})
    assert out["cpu_pct"] is None


def test_pressure_tampered_cache_and_lock_never_throw(monkeypatch):
    from src.ai import resource_steward as rs
    rs._reset_for_tests()
    rs._cache = {"level": "normal", "cpu_pct": 10**400, "mem_pct": 1,
                 "owner_active": True, "reason": "x"}
    rs._cache_at = time.monotonic()
    assert rs.pressure()["cpu_pct"] is None
    rs._reset_for_tests()

    class EvilLock:
        def __enter__(self):
            raise RuntimeError("evil lock")

        def __exit__(self, *a):
            return False

    monkeypatch.setattr(rs, "_lock", EvilLock())
    monkeypatch.setattr(rs, "_core_call", lambda m, p: (_ for _ in ()).throw(
        RuntimeError("core down")))
    monkeypatch.setattr(rs, "_sample_system", lambda: (1.0, 1.0, "psutil"))
    assert rs.pressure()["level"] == "strained"
    rs.set_activity_file(None)  # never raises
    rs.note_owner_activity()
    rs._reset_for_tests()


def test_weight_non_finite_reads_other():
    from src.ai import resource_steward as rs
    assert rs._weight_facts(float("nan")) == {"weight_kind": "other"}
    assert rs._weight_facts(float("inf")) == {"weight_kind": "other"}
    assert rs._weight_facts(2)["weight_number"] == 2.0


def test_activity_symlink_touch_refused(tmp_path):
    from src.ai import resource_steward as rs
    target = tmp_path / "target.txt"
    target.write_text("x")
    os.utime(target, (1000, 1000))
    link = tmp_path / "link.txt"
    link.symlink_to(target)
    rs._reset_for_tests()
    rs.set_activity_file(str(link))
    rs.note_owner_activity()
    assert target.stat().st_mtime == 1000
    rs._reset_for_tests()


def test_contract_envelope_build_unwrap_judged():
    from src.dual_engine import resource_steward as de

    class EvilStr(str):
        def strip(self):
            return "mallory"

    assert de.envelope_space_id(EvilStr(" alice ")) == de.GLOBAL_SPACE
    assert de.envelope_space_id(SECRET) == de.GLOBAL_SPACE
    assert de.envelope_space_id("ｇｌｏｂａｌ＿ｌｅｇａｃｙ") == de.GLOBAL_SPACE
    assert de.envelope_space_id("alice") == "alice"
    with pytest.raises(de.ResourceStewardContractError):
        de.build_request(EvilStr("evaluate_pressure"), "global_legacy", {})
    with pytest.raises(de.ResourceStewardContractError):
        de.build_request("evaluate_pressure", "global_legacy",
                         {str(i): i for i in range(200000)})
    with pytest.raises(Exception) as exc:
        de.unwrap_response(
            {"ok": False, "error": {"name": "X", "message": SECRET}})
    assert SECRET not in str(exc.value)

    class EvilResp(dict):
        def get(self, k, d=None):
            raise RuntimeError("evil get")

    with pytest.raises(de.ResourceStewardContractError):
        de.unwrap_response(EvilResp())
    with pytest.raises(de.ResourceStewardContractError):
        de.unwrap_response({"ok": False, "error": "garbage"})


def test_sidecar_outcome_and_default_client_judged(monkeypatch):
    from src.dual_engine import resource_steward as de
    from src.dual_engine.computer import SidecarUnavailableError

    for outcome in ({}, "garbage", None):
        sidecar = type("S", (), {"call": lambda s, *a, **k: outcome})()
        transport = de.sidecar_transport(sidecar)
        with pytest.raises(SidecarUnavailableError):
            transport({"method": "evaluate_pressure",
                       "space_id": "global_legacy", "params": {}})

    class FakeClient:
        def call(self, *a, **k):
            return {"level": "normal"}

    monkeypatch.setattr(de, "_default_client", FakeClient())
    assert type(de.default_client()) is de.ResourceStewardClient
    monkeypatch.setattr(de, "_default_client", None)


def test_backup_shadow_decision_folds(monkeypatch):
    import src.backup.auto_backup as ab
    # Shadow defer/slow from a tampered steward must still yield;
    # garbage keeps documented backup-priority run.
    assert ab._judged_backup_decision("ｄｅｆｅｒ") == "defer"
    assert ab._judged_backup_decision("DEFER") == "defer"
    assert ab._judged_backup_decision("ｓｌｏｗ") == "slow"
    assert ab._judged_backup_decision("garbage") == "run"
    assert ab._judged_backup_decision(None) == "run"
