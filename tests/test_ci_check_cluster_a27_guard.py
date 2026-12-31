"""ci-check-cluster-a27: broken tzinfo hooks crashed judgement
faces instead of reading garbage, and orjson segfaulted on a
tzinfo whose utcoffset raises (garbage offsets for non-timedelta
or out-of-range returns).  Aware stamps with a broken tzinfo
now read each face's garbage form; dumps refuses TypeError;
benign aware/naive stamps are unchanged."""
import dataclasses
import datetime

import pytest

BASE = datetime.datetime(2026, 6, 15, 12, 0, 0)
UTC = datetime.timezone.utc


class BoomTZ(datetime.tzinfo):
    def utcoffset(self, dt):
        raise RuntimeError("boom-tz")

    def dst(self, dt):
        raise RuntimeError("boom-tz")

    def tzname(self, dt):
        raise RuntimeError("boom-tz")


class EvilTZ(datetime.tzinfo):
    def utcoffset(self, dt):
        return datetime.timedelta(days=999999)

    def dst(self, dt):
        return datetime.timedelta(days=-999999)

    def tzname(self, dt):
        return "EVIL"


class StrTZ(datetime.tzinfo):
    def utcoffset(self, dt):
        return "not-a-timedelta"

    def dst(self, dt):
        return None

    def tzname(self, dt):
        return 42


BROKEN = [BoomTZ(), EvilTZ(), StrTZ()]


def _faces():
    from src.common import (device_value, diagnostics_value,
                            enterprise_value, event_value,
                            executor_value, expiry_value,
                            memory_value, network_value,
                            perception_value, policy_value,
                            report_value, trash_value)
    return [
        (device_value.dt_text_or_none, None),
        (enterprise_value.ent_plain, None),
        (event_value.timestamp_or_none, None),
        (executor_value.datetime_or_none, None),
        (expiry_value.expiry_moment_or_none, None),
        (memory_value.judged_recall_moment, None),
        (network_value.judged_timestamp, None),
        (report_value.judged_report_cell, ""),
        (trash_value.judged_moment, None),
    ], diagnostics_value, perception_value, policy_value


def test_broken_tz_reads_garbage_not_crash():
    faces, diagnostics, perception, policy = _faces()
    for tz in BROKEN:
        value = BASE.replace(tzinfo=tz)
        for face, garbage in faces:
            assert face(value) == garbage, face
        # stamp/now faces fall back to a current stamp, not crash
        assert diagnostics.judged_stamp(value) != "20260615-120000" \
            or tz is BROKEN[2]
        assert perception.timestamp_or_now(value) != \
            BASE.replace(tzinfo=UTC)
        # epoch authority reads the fields as UTC
        assert policy.epoch_us(value) == \
            policy.epoch_us(BASE.replace(tzinfo=UTC))


def test_benign_stamps_unchanged():
    faces, diagnostics, perception, policy = _faces()
    aware = BASE.replace(tzinfo=UTC)
    assert diagnostics.judged_stamp(aware) == "20260615-120000"
    assert perception.timestamp_or_now(aware) == aware
    assert policy.epoch_us(aware) == 1781524800000000
    from src.common.event_value import timestamp_or_none
    assert timestamp_or_none(aware) == BASE
    assert timestamp_or_none(BASE) == BASE


def test_asn1_broken_tz_is_der_error():
    from src.common.asn1_der import DerError, encode_generalized_time
    for tz in BROKEN:
        with pytest.raises(DerError):
            encode_generalized_time(BASE.replace(tzinfo=tz))


def test_dumps_broken_tz_refuses_not_segfault():
    from src.common.json_codec import dumps_bytes, dumps_json
    for tz in BROKEN:
        value = BASE.replace(tzinfo=tz)
        with pytest.raises(TypeError):
            dumps_bytes(value)
        with pytest.raises(TypeError):
            dumps_bytes({"a": [value]})
        with pytest.raises(TypeError):
            dumps_json(value)
        with pytest.raises(TypeError):
            dumps_bytes(datetime.time(12, 0, tzinfo=tz))

    @dataclasses.dataclass
    class Holder:
        when: object

    with pytest.raises(TypeError):
        dumps_bytes(Holder(BASE.replace(tzinfo=BoomTZ())))
    # benign and valid custom tz still serialize
    # pydantic-core 单引擎写 Z（2026-12-31 orjson 移除）。
    assert dumps_bytes(BASE.replace(tzinfo=UTC)) == \
        b'"2026-06-15T12:00:00Z"'
    assert dumps_bytes({"a": [1, "x", None, True]}) == \
        b'{"a":[1,"x",null,true]}'

    class GoodTZ(datetime.tzinfo):
        def utcoffset(self, dt):
            return datetime.timedelta(hours=1)

        def dst(self, dt):
            return datetime.timedelta(0)

        def tzname(self, dt):
            return "G"

    assert dumps_bytes(BASE.replace(tzinfo=GoodTZ())) == \
        b'"2026-06-15T12:00:00+01:00"'
    cycle = {}
    cycle["self"] = cycle
    with pytest.raises(TypeError):
        dumps_bytes(cycle)
