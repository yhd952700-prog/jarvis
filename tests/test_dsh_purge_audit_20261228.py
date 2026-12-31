"""dsh-purge audit guard: unknown check state never folds into pass.

Learned from dsh-purge patch-state/selfcheck layering (MIT): unreadable /
unlocated is its own category, pending != broken, and a failed status read
must not collapse into "all passed". Jarvis disk diagnosis folded an
unknown free-bytes reading into clear ("剩余空间充足").
"""
from src.common.diagnostics_value import judged_disk_status
from src.desktop.diagnostics import _build_diagnosis

MIN = 64 * 1024 * 1024


def test_unknown_free_bytes_is_inconclusive_not_clear():
    for free in (None, "999999999999", -5, True, False, 1.5, [], {}):
        status, mb = judged_disk_status(free, False, MIN)
        assert status == "inconclusive", free
        assert mb is None


def test_known_free_bytes_categories():
    assert judged_disk_status(0, False, MIN) == ("detected", 0)
    assert judged_disk_status(100, False, MIN) == ("detected", 0)
    assert judged_disk_status(MIN, False, MIN) == ("clear", 64)
    assert judged_disk_status(5_000_000_000, False, MIN)[0] == "clear"


def test_no_space_write_failure_is_detected_even_if_unknown():
    assert judged_disk_status(None, True, MIN) == ("detected", None)
    # garbage no_space flag never fabricates a detection
    assert judged_disk_status(None, "false", MIN)[0] == "inconclusive"
    assert judged_disk_status(5_000_000_000, "false", MIN)[0] == "clear"


def test_diagnosis_unknown_disk_not_clear():
    base = dict(installation={}, ports={}, static_assets={},
                model_health={}, db_check={})
    for free in (None, -5, "999999999999", True):
        report = _build_diagnosis(**base, startup_check={"data_free_bytes": free})
        check = [c for c in report["checks"] if c["id"] == "disk_space_low"][0]
        assert check["status"] == "inconclusive", (free, check)
        assert "充足" not in check["conclusion"]
    report = _build_diagnosis(**base, startup_check={"data_free_bytes": 5_000_000_000})
    check = [c for c in report["checks"] if c["id"] == "disk_space_low"][0]
    assert check["status"] == "clear"
