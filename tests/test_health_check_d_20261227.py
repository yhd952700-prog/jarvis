"""health-check-d guards: health_value authority exact/secret/
unbounded residual shapes fail-closed."""
from collections import namedtuple

from src.common import health_value as hv

SECRET = "sk-proj-" + "A" * 40


class EvilInt(int):
    def __lt__(self, other):
        raise AssertionError("hook")

    def __eq__(self, other):
        return True

    __hash__ = int.__hash__


class EvilFloat(float):
    def __float__(self):
        return 50.0


class EvilStr(str):
    def strip(self, *args):
        return "8080"


class EvilEq:
    def __eq__(self, other):
        return True

    __hash__ = object.__hash__


def test_counter_percent_moment_exact_bounded_never_crash():
    assert hv.judged_health_counter(5) == 5
    assert hv.judged_health_counter(-5) == -5
    assert hv.judged_health_counter(EvilInt(5)) is None
    assert hv.judged_health_counter(10 ** 400) is None
    assert hv.judged_health_counter(-(10 ** 400)) is None
    assert hv.judged_percent_or_unavailable(12.34) == 12.3
    assert hv.judged_percent_or_unavailable(EvilFloat(1)) == -1.0
    assert hv.judged_percent_or_unavailable(EvilInt(50)) == -1.0
    assert hv.judged_percent_or_unavailable(10 ** 400) == -1.0
    assert hv.judged_cache_moment(1000.0) == 1000.0
    assert hv.judged_cache_moment(EvilFloat(1)) is None
    assert hv.judged_cache_moment(10 ** 400) is None
    # Far-future cache moment would pin stale readiness forever.
    assert hv.judged_cache_moment(1e308) is None
    assert hv.judged_cache_moment(-5.0) is None
    assert hv.judged_uptime_seconds(100.0, 160.0) == 60.0
    assert hv.judged_uptime_seconds(0, 1e308) == 0.0
    assert hv.judged_uptime_seconds(EvilFloat(0), 10) == 0.0


def test_disk_stored_fields_only_exact_bounded():
    usage_type = namedtuple("usage", "total used free")
    assert hv.judged_disk_usage(
        usage_type(200 * 1024 ** 3, 50 * 1024 ** 3, 150 * 1024 ** 3)) == (25.0, 150.0)

    class Stored:
        def __init__(self):
            self.total, self.used, self.free = 200, 50, 150

    assert hv.judged_disk_usage(Stored()) == (25.0, 0.0)

    class Hooked:
        @property
        def total(self):
            raise AssertionError("hook")

        used = 50
        free = 50

    assert hv.judged_disk_usage(Hooked()) == (-1.0, -1.0)

    class Huge:
        def __init__(self):
            self.total, self.used, self.free = 10 ** 400, 1, 1

    assert hv.judged_disk_usage(Huge()) == (-1.0, -1.0)

    class EvilNumbers:
        def __init__(self):
            self.total, self.used, self.free = EvilInt(200), 50, 150

    assert hv.judged_disk_usage(EvilNumbers()) == (-1.0, -1.0)


def test_port_and_cache_status_exact():
    assert hv.judged_gateway_port("8080\n") == 8080
    assert hv.judged_gateway_port(EvilStr("junk")) is None
    # Raw length first: giant padding is garbage, not scanned.
    assert hv.judged_gateway_port(" " * 200000 + "8080") is None
    assert hv.judged_cache_status("ok") == "ok"
    assert hv.judged_cache_status("degraded") == "degraded"
    assert hv.judged_cache_status(EvilEq()) == "degraded"
    assert hv.judged_cache_status(EvilStr("ok")) == "degraded"
    assert type(hv.judged_cache_status(EvilEq())) is str


def test_remind_text_secret_invisible_and_garbage_limit():
    assert hv.remind_exact_text("take pill", 1000) == "take pill"
    assert hv.remind_exact_text("服药提醒", 1000) == "服药提醒"
    assert hv.remind_exact_text(SECRET, 1000) is None
    assert hv.remind_exact_text("a\u202eb", 1000) is None
    assert hv.remind_exact_text("a\u200bb", 1000) is None
    assert hv.remind_exact_text("a\u00adb", 1000) is None
    assert hv.remind_exact_text("a\ud800b", 1000) is None
    assert hv.remind_exact_text("a\u2028b", 1000) is None
    assert hv.remind_exact_text("abc", "x") is None
    assert hv.remind_exact_text("abc", True) is None
    assert hv.remind_exact_text("abc", -1) is None
    assert hv.remind_exact_text("abc", 10 ** 30) is None


def test_clean_row_secret_bounded_deduped_exact_kind():
    row = {"id": SECRET, "space_id": SECRET, "label": SECRET,
           "kind": "habit", "times": ["08:00", "08:00"],
           "weekdays": [1, 1], "active": True}
    clean = hv.remind_clean_row(row, ("habit",))
    assert clean["id"] == "" and clean["space_id"] == ""
    assert clean["label"] == ""
    assert clean["times"] == ["08:00"]
    assert clean["weekdays"] == [1]

    big = {"id": "x", "space_id": "s", "label": "l",
           "kind": "habit", "times": ["08:00"] * 200000,
           "weekdays": [1] * 200000, "active": True}
    clean = hv.remind_clean_row(big, ("habit",))
    assert len(clean["times"]) <= 64
    assert len(clean["weekdays"]) <= 7

    class EvilKinds:
        def __contains__(self, item):
            return True

    bad_kind = {"id": "x", "space_id": "s", "label": "l",
                "kind": "diagnosis", "times": [], "weekdays": [],
                "active": True}
    assert hv.remind_clean_row(bad_kind, EvilKinds())["kind"] == ""
    evil_kind = dict(bad_kind, kind=EvilEq())
    assert hv.remind_clean_row(evil_kind, ("habit",))["kind"] == ""
    bidi = dict(bad_kind, kind="habit", label="a\u202eb")
    assert hv.remind_clean_row(bidi, ("habit",))["label"] == ""


def test_verdict_staged_garbage_never_crashes():
    assert hv.judged_remind_verdict(
        "label", {"action": "ok", "limit": 200, "keep": 1},
        {"empty": False, "length": "x"}) is None
    assert hv.judged_remind_verdict(
        "space", {"action": EvilEq()}, {"blank": False}) is None
    assert hv.judged_remind_verdict(
        "weekdays", {"action": "ok", "days": [1]},
        {"values": ["x"]}) is None
    assert hv.judged_remind_verdict(
        "times", {"action": "ok", "order": [0]},
        {"present": True, "valid": [True], "texts": [SECRET]}) is None
