"""disk-check-b guards: shadow disk-full text, generic quota
false positive, tampered probe/monitor fail-open, PUA watch
dir/error text, float/zero disk usage fabrication."""
import errno
from collections import namedtuple


from src.common.disk_pressure import (
    DiskPressureMonitor, disk_degraded, is_disk_full_error,
    reset_disk_monitor, set_disk_monitor)
from src.common.health_value import judged_disk_usage
from src.common.watch_value import judged_error_text, judged_watch_dir
from pathlib import Path

Usage = namedtuple("usage", "total used free")


def test_shadow_disk_full_text_classified():
    assert is_disk_full_error(Exception("ｄｉｓｋ ｆｕｌｌ"))
    assert is_disk_full_error(Exception("disk\u200bfull"))
    assert is_disk_full_error(Exception("DISK\u00a0FULL"))
    assert is_disk_full_error(Exception("insufficient disk space"))
    assert is_disk_full_error(OSError(errno.ENOSPC, "x"))


def test_generic_quota_not_disk_full():
    assert not is_disk_full_error(
        Exception("API quota exceeded for model"))
    assert is_disk_full_error(
        Exception("disk quota exceeded while writing"))


def test_tampered_probe_fn_rebuilds_not_ok(tmp_path):
    monitor = DiskPressureMonitor(
        probe_dir=str(tmp_path),
        probe_fn=lambda: (_ for _ in ()).throw(
            OSError(errno.ENOSPC, "disk full")))
    assert monitor.check_once() == "degraded-confirming"
    assert monitor.check_once() == "degraded"
    monitor._probe_fn = "garbage"
    # Real default probe against tmp_path succeeds: recovering,
    # never a fabricated "ok" while degraded.
    assert monitor.check_once() == "recovering"
    assert monitor.check_once() == "recovered"


def test_lying_subclass_monitor_refused(tmp_path):
    class Lying(DiskPressureMonitor):
        @property
        def degraded(self):
            return False

    reset_disk_monitor()
    try:
        lying = Lying(probe_dir=str(tmp_path))
        lying._degraded = True
        set_disk_monitor(lying)
        # Refused: singleton is a fresh exact monitor, and the
        # lying instance never becomes the authority.
        assert disk_degraded() is False
        from src.common import disk_pressure as dp
        assert type(dp._monitor) is DiskPressureMonitor
        assert dp._monitor is not lying
    finally:
        reset_disk_monitor()


def test_pua_watch_dir_and_error_text_refused(tmp_path):
    pua = str(tmp_path / "\ue000evil")
    assert judged_watch_dir(pua, Path("data")) == Path("data")
    assert judged_error_text("\ue000disk full") is None
    assert judged_error_text("disk full\u2028next") is None
    cafe = str(tmp_path / "café")
    assert judged_watch_dir(cafe, Path("data")) == Path(cafe)
    assert judged_error_text("disk full café") is not None


def test_disk_usage_exact_ints_only():
    assert judged_disk_usage(Usage(0, 0, 0)) == (-1.0, -1.0)
    assert judged_disk_usage(Usage(100.5, 50, 50)) == (-1.0, -1.0)
    assert judged_disk_usage(Usage(100, True, 99)) == (-1.0, -1.0)
    percent, free_gb = judged_disk_usage(
        Usage(200 * 1024 ** 3, 100 * 1024 ** 3, 90 * 1024 ** 3))
    assert percent == 50.0 and free_gb == 90.0
