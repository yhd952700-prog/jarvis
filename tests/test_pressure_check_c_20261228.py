"""pressure-check-c: cache/tamper/shadow pressure fail-open."""
import time

from src.ai import resource_steward as rs
from src.ai.resident_pump import ResidentPump
from src.common.pressure_value import (
    judged_heavy, judged_pressure_level, judged_pressure_result)


class EvilStr(str):
    def __eq__(self, other):
        return True

    __hash__ = str.__hash__


class EvilDict(dict):
    def get(self, key, default=None):
        return "normal"


def _pump(fn):
    pump = ResidentPump.__new__(ResidentPump)
    pump.steward_fn = fn
    return pump


def test_shadow_strained_never_reads_normal():
    for level in ("STRAINED", " strained ", "ｓｔｒａｉｎｅｄ",
                  "strained\u200b", "busy "):
        assert judged_pressure_level(level) in ("strained", "busy")
        assert _pump(lambda lv=level: {"level": lv})._pressure_level() \
            in ("strained", "busy")
    # garbage / evil / missing level fail closed, never normal
    for level in ("whatever", None, 123, EvilStr("normal")):
        assert judged_pressure_level(level) == "strained"
        assert _pump(lambda lv=level: {"level": lv})._pressure_level() \
            == "strained"
    assert _pump(lambda: EvilDict(level="strained"))._pressure_level() \
        == "strained"
    assert _pump(lambda: (_ for _ in ()).throw(
        RuntimeError("boom")))._pressure_level() == "strained"
    assert _pump("not-callable")._pressure_level() == "strained"


def test_pressure_result_canonical_no_secret_riding():
    out = judged_pressure_result({
        "level": "STRAINED", "cpu_pct": 9999.0, "mem_pct": -0.0,
        "owner_active": "false",
        "reason": "api_key=sk-" + "1234567890abcdef",
        "extra_secret": "sk-" + "1234567890abcdef"})
    assert out["level"] == "strained"
    assert out["cpu_pct"] is None and out["mem_pct"] == 0.0
    assert out["owner_active"] is False
    assert "extra_secret" not in out
    assert "sk-" not in str(out["reason"])


def test_tampered_cache_and_timestamps_never_pin_or_crash(monkeypatch):
    rs._reset_for_tests()
    monkeypatch.setattr(rs, "_sample_system", lambda: (95.0, 95.0, "psutil"))
    monkeypatch.setattr(rs, "_core_call", lambda m, p: {
        "owner_active": False, "sampling_unavailable": False,
        "raw_level": "strained", "level": "strained",
        "pending_level": None, "pending_count": 0})
    # future cache stamp pinned a fabricated normal forever
    rs._cache = {"level": "normal", "cpu_pct": 1, "mem_pct": 1,
                 "owner_active": False, "reason": "x"}
    rs._cache_at = time.monotonic() + 1e9
    assert rs.pressure()["level"] == "strained"
    # garbage stamps crashed the never-throw contract
    rs._reset_for_tests()
    rs._last_owner_activity = "garbage"
    assert rs.pressure()["level"] == "strained"
    rs._reset_for_tests()
    rs._cache = {"level": "normal"}
    rs._cache_at = "x"
    assert rs.pressure()["level"] == "strained"
    rs._reset_for_tests()


def test_sample_range_source_and_evil_verdict(monkeypatch):
    rs._reset_for_tests()
    monkeypatch.setattr(rs, "_sample_system", lambda: (
        9999.0, -50.0, "api_key=sk-" + "1234567890abcdef \u202eevil"))
    monkeypatch.setattr(rs, "_core_call", lambda m, p: {
        "owner_active": False, "sampling_unavailable": True,
        "raw_level": None, "level": "normal",
        "pending_level": None, "pending_count": 0})
    out = rs.pressure()  # out-of-range sample = unavailable, no echo
    assert out["cpu_pct"] is None and "sk-" not in out["reason"]
    # evil level/decision hooks never stored or returned
    rs._reset_for_tests()
    monkeypatch.setattr(rs, "_sample_system", lambda: (10.0, 10.0, "psutil"))
    evil = EvilStr("normal")
    monkeypatch.setattr(rs, "_core_call", lambda m, p: {
        "owner_active": False, "sampling_unavailable": False,
        "raw_level": evil, "level": evil,
        "pending_level": None, "pending_count": 0})
    assert rs.pressure()["level"] == "strained"
    assert type(rs._level) is str
    monkeypatch.setattr(rs, "_core_call",
                        lambda m, p: {"decision": EvilStr("defer")})
    decision = rs.throttle_decision("heavy")
    assert decision == "defer" and type(decision) is str
    rs._reset_for_tests()


def test_activity_file_and_heavy_judged():
    rs.set_activity_file({"x": 1})  # garbage: no crash, no path
    assert rs._activity_file is None
    rs.set_activity_file("/tmp/api_key=sk-" + "1234567890abcdef")
    assert rs._activity_file is None
    rs.set_activity_file("/tmp/ok-activity")
    assert str(rs._activity_file) == "/tmp/ok-activity"
    rs._reset_for_tests()
    assert judged_heavy(True) is True
    assert judged_heavy("heavy") is True
    assert judged_heavy("ＨＥＡＶＹ") is True
    assert judged_heavy("false") is False
    assert judged_heavy("light") is False
    assert judged_heavy(1) is False
