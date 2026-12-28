from pathlib import Path
from src.common.watch_value import (judged_confirm, judged_count,
    judged_error_text, judged_min_free, judged_ts_or_none,
    judged_watch_dir)
from src.common.disk_pressure import DiskPressureMonitor

class EvilInt(int):
    def __gt__(self, o): return True
    def __lt__(self, o): return True
class EvilFloat(float):
    def __float__(self): return 1e18
class EvilStr(str):
    def strip(self, *a): return "pwned"

def test_evil_hooks_do_not_run_or_change():
    assert judged_count(EvilInt(5)) == 0
    assert judged_confirm(EvilInt(5), 2) == 2
    assert judged_min_free(EvilFloat(1)) == 0
    assert judged_ts_or_none(EvilFloat(1)) is None
    assert judged_watch_dir(EvilStr("/tmp/x"), Path("data")) == Path("data")
    assert judged_error_text(EvilStr("boom")) is None

def test_ts_bounded_and_error_clean():
    assert judged_ts_or_none(999999999999999) is None
    assert judged_ts_or_none(1798457681.5) == 1798457681.5
    assert judged_error_text("disk full \u202eevil") is None
    assert judged_error_text("api_key=sk-12" + "34567890abcdef") is None
    assert judged_error_text("disk quota exceeded") == "disk quota exceeded"

def test_watch_dir_rejects_bidi_secret():
    assert judged_watch_dir("/tmp/\u202eevil", Path("data")) == Path("data")
    assert judged_watch_dir("/tmp/api_key=" + "sk-1234567890", Path("data")) == Path("data")
    assert judged_watch_dir("/tmp/ok-dir", Path("data")) == Path("/tmp/ok-dir")

def test_monitor_status_no_secret(tmp_path):
    m = DiskPressureMonitor(probe_dir=str(tmp_path),
        probe_fn=lambda: (_ for _ in ()).throw(
            OSError("disk quota exceeded api" + "_key=sk-123456" + "7890abcdef")))
    m.check_once()
    assert m.status()["last_probe_error"] is None
