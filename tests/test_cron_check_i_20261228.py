"""cron-check-i guards: preset/classify/format/condition verdicts."""
from src.common.cron_value import (
    cron_expr_or_none, judged_classify_schedule, judged_preset_cron)
from src.dual_engine.routines import RoutinesScheduleClient


def test_preset_ranges_steps_names():
    for bad in ("99 99 99 99 99", "*/0 * * * *", "0 8 * * 8",
                "0 8 * jan2 *", "0 8 0 * *", "0 24 * * *",
                "0 8 * 13 *", "0-99/5 * * * *", "0 8 * * mon-funday",
                "0 8 30 2 *", "0 8 31 4 *"):
        assert judged_preset_cron({"cron": bad}) is None, bad
    for good in ("0 8 * * *", "*/15 9-17 * * mon-fri",
                 "0 8 29 2 *", "0 8 * * fri-sun", "0 8 * * 7",
                 "5/15 * * * *", "@once"):
        assert judged_preset_cron({"cron": good}) == good, good


def test_expr_shape_read_face():
    assert cron_expr_or_none("alice;bob 8 * * *") is None
    assert cron_expr_or_none("０ ８ * * *") is None
    assert cron_expr_or_none("99 8 * * *") is None
    assert cron_expr_or_none("0 8 * * mon-fri") == "0 8 * * mon-fri"


def test_classify_uneven_time_and_consistency():
    # cron-check-j: 2 hours is even (divides 24), never an
    # uneven verdict; base is a real uneven shape.
    base = {"freq": "Interval", "n": 7, "unit": "hours",
            "time": "08:00", "cron": "0 */7 * * *"}
    ok = {"one_shot": False, "mixed_one_shot": False, "uneven": base}
    assert judged_classify_schedule(ok, 1)["uneven"] == base
    for patch in ({"time": "99:99"}, {"time": "alice;bob"},
                  {"time": "8:00"}, {"cron": "99 99 * * *"}):
        bad = {"one_shot": False, "mixed_one_shot": False,
               "uneven": {**base, **patch}}
        assert judged_classify_schedule(bad, 1) is None, patch
    contra = {"one_shot": True, "mixed_one_shot": False,
              "uneven": base}
    assert judged_classify_schedule(contra, 1) is None


def _client(result):
    return RoutinesScheduleClient(
        lambda req: {"ok": True, "result": result})


def test_condition_exact_verdict():
    kw = dict(condition="x", timezone_name="UTC", moment_ms=0)
    assert _client({"allowed": True}).condition_allows("s", **kw)
    assert not _client({"allowed": False}).condition_allows("s", **kw)
    assert not _client({"allowed": True, "error": "x"}
                       ).condition_allows("s", **kw)
    assert not _client({"allowed": "true"}).condition_allows("s", **kw)


def test_format_text_judged():
    assert _client({"text": "每天 08:00"}).format_cron(
        "s", "0 8 * * *") == "每天 08:00"
    for bad in ("alice;bob <script>", "x" * 501, "a &sol; b"):
        try:
            _client({"text": bad}).format_cron("s", "0 8 * * *")
        except Exception:
            pass
        else:
            raise AssertionError(bad)
