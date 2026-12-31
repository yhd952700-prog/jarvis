"""summary-check-c guards: namespace/alias/shadow space identity,
shadow/secret source, impossible recorded_at, evil containers."""
import math

from src.common.summary_value import (
    summary_metric, summary_number, summary_point,
    summary_recorded_at, summary_source, summary_space)

METRICS = {"step_count": ("count", "55423-8")}


def test_space_second_identity_refused():
    for bad in ("agent:alice", "human/alice", "CON", "con.txt",
                "null", "global_legacy", "alice\u202e",
                "alice\ue000", "\u0301alice", "alice.", "../alice",
                "a/b", "sk-" + "x" * 20, "s.k-" + "x" * 20):
        assert summary_space(bad) is None, bad
    assert summary_space("alice") == "alice"
    assert summary_space("café") == "café"
    assert summary_space("中文空间") == "中文空间"

    class Evil(str):
        def strip(self, *a):
            raise RuntimeError("boom")

    assert summary_space(Evil("alice")) is None


def test_source_shadow_secret_refused():
    for bad in ("sk-" + "z" * 20, "watch\u202e", "watch\ue000",
                "\u0301watch"):
        assert summary_source(bad) is None, bad
    assert summary_source("manual") == "manual"
    assert summary_source("Apple Watch") == "Apple Watch"
    assert summary_source("café") == "café"


def test_recorded_at_impossible_refused():
    for bad in ("9999-01-01", "2101-01-01", "0001-01-01",
                "2026-01-01T99:99", "2026-01-01T25:61:61",
                "2026-01-01T12:00+99:99"):
        assert summary_recorded_at(bad) is None, bad
    assert summary_recorded_at("2026-01-01") == "2026-01-01"
    assert summary_recorded_at(
        "2026-01-01T23:59:59Z") == "2026-01-01T23:59:59Z"


def test_number_and_point_evil_safe():
    value = summary_number(-0.0)
    assert value == 0.0 and math.copysign(1.0, value) > 0

    class EvilDict(dict):
        def get(self, k, d=None):
            raise RuntimeError("boom")

    assert summary_point(EvilDict(), METRICS) is None

    class EvilMetrics(dict):
        def __contains__(self, k):
            raise RuntimeError("boom")

    assert summary_metric("step_count", EvilMetrics()) is None
    point = summary_point(
        {"space_id": "alice", "metric": "step_count",
         "value": -0.0, "recorded_at": "2026-01-01",
         "source": "manual"}, METRICS)
    assert point["value"] == 0.0
    assert math.copysign(1.0, point["value"]) > 0
