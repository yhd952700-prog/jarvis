"""voice-check-e guards: exact facts/verdicts, judged default,
evil-eq identity and filename class-name spoof refusal."""
from pathlib import Path

import pytest

from src.common import voice_shape_value as vs
from src.common import voice_value as vv


class EvilFloat(float):
    def __float__(self):
        return 999999.0


class EvilInt(int):
    def __float__(self):
        return 4242.0


class EvilStr(str):
    def strip(self):
        return "12345"


class EvilEq:
    def __eq__(self, other):
        return True

    __hash__ = object.__hash__


def test_fact_exact_types_only():
    assert vv._fact(EvilFloat(1.0))["kind"] == "invalid"
    assert vv._fact(EvilInt(1))["kind"] == "invalid"
    assert vv._fact(EvilStr("garbage"))["kind"] == "invalid"
    assert vv._fact("9" * 100000)["kind"] == "invalid"
    assert vv._fact(10 ** 400)["kind"] == "invalid"
    assert vv._fact("5000") == {"kind": "digit_str", "value": "5000.0"}
    assert vv._fact(1.5) == {"kind": "value", "value": "1.5"}


def test_verdict_refill_bounded(monkeypatch):
    monkeypatch.setattr(vv, "_judge", lambda m, p: {"value": "inf"})
    assert vv.budget_ms_or_default(100, 5000) == 5000
    assert vv.spend_usd_or_zero(1) == 0.0
    assert vv.timing_ms_or_none(1) is None
    monkeypatch.setattr(
        vv, "_judge", lambda m, p: {"value": "-999999999"})
    assert vv.spend_usd_or_zero(1) == 0.0
    assert vv.char_count_or_zero(1) == 0
    assert vv.timing_ms_or_none(1) is None
    assert vv.transcribe_budget_ms_value(1, None) == 2000
    monkeypatch.setattr(
        vv, "_judge", lambda m, p: {"value": "999999999"})
    assert vv.budget_ms_or_default(100, 5000) == 5000
    assert vv.char_count_or_zero(1) == 0
    assert vv.timing_ms_or_none(1) is None

    class EvilDict(dict):
        def get(self, key, default=None):
            return "4242"

    monkeypatch.setattr(vv, "_judge", lambda m, p: EvilDict())
    assert vv.budget_ms_or_default("junk", 5000) == 5000
    monkeypatch.setattr(
        vv, "_judge", lambda m, p: {"value": EvilStr("4242")})
    assert vv.budget_ms_or_default("junk", 5000) == 5000


def test_budget_default_judged(monkeypatch):
    monkeypatch.setattr(vv, "_judge", lambda m, p: None)
    for bad in (EvilEq(), -5, 0, 10 ** 30, "5000", None, True):
        out = vv.budget_ms_or_default("junk", bad)
        assert type(out) is int and 1 <= out <= vv.MAX_BUDGET_MS
    assert vv.budget_ms_or_default("junk", 5000) == 5000


def test_evil_eq_identity_refused():
    assert vs.gateway_space_or_none(EvilEq()) is None
    assert vs.gateway_space_or_none("") == ""
    assert vs.gateway_space_or_none("global") == ""
    with pytest.raises(ValueError):
        vs.language_input_or_raise(EvilEq())
    assert vs.language_input_or_raise("") == "zh"
    with pytest.raises(ValueError):
        vs.recording_filename_or_default(EvilEq())
    assert vs.recording_filename_or_default("") == "recording.wav"
    assert vs.voice_path_or_none(EvilEq()) is None


def test_filename_class_name_spoof_refused():
    class PosixPath:
        def __fspath__(self):
            return "/etc/passwd"

    with pytest.raises(ValueError):
        vs.recording_filename_or_default(PosixPath())
    assert vs.recording_filename_or_default(Path("a.wav")) == "a.wav"
    assert vs.recording_filename_or_default("a.wav") == "a.wav"
