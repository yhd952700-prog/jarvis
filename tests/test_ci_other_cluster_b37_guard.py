"""b37: stored-row / evil-subclass stored values read, hooks never run.

CI 52942131630 reds: eval_summary dropped every sqlite3.Row group
(summary_row demanded exact dict), judged_limit/judged_level_no
rejected int-subclass stored values, sensitivity mapping scan
ignored list/dict-subclass nesting and read confidential local
data as non-sensitive.
"""
import sqlite3

from src.common.context_value import judged_limit
from src.common.eval_value import summary_row
from src.common.log_value import judged_level_no
from src.common.router_value import sensitivity_from_mapping as sfm


class _EvilInt(int):
    def __le__(self, other):
        raise AssertionError("hook ran")


class _EvilList(list):
    def __iter__(self):
        raise AssertionError("hook ran")


class _EvilDict(dict):
    def __getitem__(self, key):
        raise AssertionError("hook ran")


def test_summary_row_reads_sqlite_row_and_dict_subclass():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    row = conn.execute(
        "SELECT 'm' metric, 1 n, 0.0 avg_value,"
        " 0.0 min_value, 0.0 max_value").fetchone()
    assert summary_row(row) == {
        "metric": "m", "count": 1, "avg": 0.0,
        "min": 0.0, "max": 0.0}
    assert summary_row(_EvilDict(
        metric="m", n=1, avg_value=0.0,
        min_value=0.0, max_value=0.0))["count"] == 1
    assert summary_row({"metric": "m", "n": 1,
                        "avg_value": "nan", "min_value": 0,
                        "max_value": 0}) is None
    assert summary_row(["m", 1]) is None


def test_evil_int_stored_value_reads():
    assert judged_limit(_EvilInt(5), 8) == 5
    assert judged_limit(5, 8, cap=_EvilInt(3)) == 3
    assert judged_limit(True, 8) == 8
    judged = judged_level_no(_EvilInt(30))
    assert judged == 30 and type(judged) is int
    assert judged_level_no(True) is None
    assert judged_level_no(_EvilInt(999)) is None


def test_sensitivity_scan_reads_container_subclasses():
    assert sfm({"x": _EvilList(
        [{"sensitivity": "confidential"}])}) is True
    # container subclass nested in mapping holds local
    # fail-closed (other-a42), never reads non-sensitive.
    assert sfm({"x": _EvilDict(
        sensitivity="confidential")}) is True
    assert sfm({"sensitivity": "low"}) is False
