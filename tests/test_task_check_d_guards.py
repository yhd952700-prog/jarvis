"""task-check-d guards: shadow/combining-split/consistency."""
from src.common import task_value as tv
from src.dual_engine import task_dimensions as td

SECRET = "sk-" + "a" * 32


def test_combining_split_secret_refused():
    split = "sk-\u0301" + "a" * 32
    assert tv.task_text(split) == ""
    assert tv.task_id_text(split) == ""

    class E(Exception):
        status_code = 400
        code = "bad"
        detail = split

    assert SECRET not in repr(tv.goal_http_parts(E()))
    # Legitimate accented text stays.
    assert tv.task_text("café résumé") == "café résumé"


def test_mapping_shadow_keys_and_nested_alias():
    out = tv.task_mapping({
        "café": 1, "cafe\u0301": 2, SECRET: 3, "x\u034f": 4,
        "a b": 5, "a\u00a0b": 6})
    assert out == {"café": 1, "a b": 5}
    nested = {"row": {"status": "open"}, "rows": [{"n": 1}]}
    judged = tv.task_mapping(nested)
    nested["row"]["status"] = "hacked"
    nested["rows"][0]["n"] = 99
    assert judged == {"row": {"status": "open"}, "rows": [{"n": 1}]}


def test_count_and_number_canonical():
    assert tv.task_count(-5) == 0
    assert tv.task_count(10 ** 30) == 0
    assert tv.task_count(7) == 7
    assert tv.task_number_or_none(-0.0) == 0.0
    assert str(tv.task_number_or_none("-0.0")) == "0.0"
    assert tv.task_number_or_none(" 1.5 ") is None
    assert td._distribution(
        {"status_distribution": [[0, 10 ** 30]]}, ["open"]) == []


def test_completion_verdict_consistency():
    bad = td._decode_completion({
        "total": 2, "completed": 99, "failed": 50, "cancelled": 0,
        "terminal": 149, "open": 7,
        "completion_rate_terminal": 9.5, "completion_rate_all": -1})
    assert bad["completed"] == 0 and bad["total"] == 0
    assert bad["completion_rate_terminal"] is None
    good = td._decode_completion({
        "total": 6, "completed": 4, "failed": 1, "cancelled": 1,
        "terminal": 6, "open": 0,
        "completion_rate_terminal": round(4 / 6, 4),
        "completion_rate_all": round(4 / 6, 4)})
    assert good["completed"] == 4
    assert good["completion_rate_terminal"] == round(4 / 6, 4)
    # Fabricated rate alone does not ride.
    fake = td._decode_completion({
        "total": 2, "completed": 1, "failed": 1, "cancelled": 0,
        "terminal": 2, "open": 0,
        "completion_rate_terminal": 1.0, "completion_rate_all": 0.5})
    assert fake["completion_rate_terminal"] is None
    assert fake["completion_rate_all"] == 0.5


def test_cycle_verdict_consistency():
    bad = td._decode_cycle({
        "sample": 3, "excluded_no_time": 1, "p50_hours": 100,
        "p90_hours": 1, "mean_hours": -5})
    assert bad["p50_hours"] is None and bad["mean_hours"] is None
    good = td._decode_cycle({
        "sample": 3, "excluded_no_time": 1, "p50_hours": 2,
        "p90_hours": 9, "mean_hours": 4})
    assert good["p50_hours"] == 2.0 and good["p90_hours"] == 9.0


def test_status_codes_evil_hooks_never_run():
    class EvilStr(str):
        def __eq__(self, other):
            raise RuntimeError(SECRET)

        def __hash__(self):
            raise RuntimeError(SECRET)

    codes = td._status_codes(
        [EvilStr("completed"), "completed", "open", ["x"]],
        "completed", "failed", "cancelled", {"open"})
    assert codes == [4, 0, 3, 4]
