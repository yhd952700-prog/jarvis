"""ci-check-cluster-a50: numeric/hash subclass hooks never run.

Evil int/float subclasses (float/comparison hooks) and evil str
subclasses (hash/eq hooks) raised RuntimeError out of judged
faces that used isinstance + float()/comparison/set-membership
(probe: 440 modules, single-arg faces, 73 hit faces; this batch
is the numeric-hook + hash-membership family). Exact-type
judgement via policy finite_number_or_none / exact_str_member
keeps plain values identical; subclasses read garbage/default.
"""
import pytest

from src.common.media_value import media_number, video_interval
from src.common.migration_value import outcome_action
from src.common.observability_value import (
    attribute_type, kind, metric_kind, metric_type, status, temporality)
from src.common.quality_value import verdict_rate
from src.common.upgrade_value import judged_port


class EvilInt(int):
    def __float__(self):
        raise RuntimeError("float")

    def __ge__(self, other):
        raise RuntimeError("ge")

    def __le__(self, other):
        raise RuntimeError("le")


class EvilFloat(float):
    def __float__(self):
        raise RuntimeError("float")


class EvilStr(str):
    def __hash__(self):
        raise RuntimeError("hash")

    def __eq__(self, other):
        raise RuntimeError("eq")


def test_numeric_hooks_never_run():
    assert media_number(5) == 5.0
    assert media_number("1.5") == 1.5
    assert media_number(EvilInt(5)) is None
    assert media_number(EvilFloat(1.5)) is None
    assert media_number(True) is None
    assert video_interval(EvilInt(5)) is None
    assert verdict_rate(0.5) == 0.5
    assert verdict_rate("0.5") == 0.5
    with pytest.raises(ValueError):
        verdict_rate(EvilFloat(0.5))
    with pytest.raises(ValueError):
        verdict_rate(EvilInt(1))
    assert judged_port(8080) == 8080
    assert judged_port("8080") == 8080
    assert judged_port(EvilInt(8080)) is None
    assert judged_port(True) is None
    assert judged_port(0, allow_zero=True) == 0


def test_hash_membership_hooks_never_run():
    assert kind("server") == "server"
    assert kind(EvilStr("server")) == "internal"
    assert status("ok") == "ok"
    assert status(EvilStr("ok")) == "unspecified"
    assert metric_kind("gauge") == "gauge"
    assert metric_kind(EvilStr("gauge")) == "gauge"
    assert temporality("delta") == "delta"
    assert temporality(EvilStr("delta")) == "delta"
    assert metric_type("double") == "double"
    assert metric_type(EvilStr("double")) == "double"
    assert attribute_type("string") == "string"
    assert attribute_type(EvilStr("string")) == "string"
    assert outcome_action("migrated") == "migrated"
    assert outcome_action(EvilStr("migrated")) == "unknown"
