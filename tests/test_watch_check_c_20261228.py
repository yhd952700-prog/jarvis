"""watch-check-c 20261228 guards: residual watch shapes."""
import threading

import pytest

from src.common.watch_value import (
    judged_alive,
    judged_marker_path,
    judged_min_free,
    judged_pid_text,
    judged_ts_or_none,
    judged_watch_dir,
)


def test_giant_numbers_do_not_crash():
    assert judged_min_free(10**400) == 1 << 62
    assert judged_min_free(-(10**400)) == 0
    assert judged_ts_or_none(10**400) is None
    assert judged_ts_or_none(1000) == 1000.0


def test_watch_dir_windows_alias_refused(tmp_path):
    default = tmp_path / "data"
    for bad in ("CON", "x.txt:stream", "a＼b", "data.", "a/CON/b",
                "nul.txt", "a/b /c"):
        assert judged_watch_dir(bad, default) == default, bad
    good = tmp_path / "中文 目录"
    assert judged_watch_dir(str(good), default) == good


def test_marker_path_judged():
    assert judged_marker_path("/tmp/x/marker.json") == "/tmp/x/marker.json"
    assert judged_marker_path("api_key=sk-abcdefghijklmnopqrstuvwx") == ""
    assert judged_marker_path("CON.json") == ""
    assert judged_marker_path("a‮b.json") == ""

    class EvilStr(str):
        def strip(self):
            raise RuntimeError("hook")

    assert judged_marker_path(EvilStr("/tmp/x.json")) == ""


def test_pid_text_ascii_only():
    assert judged_pid_text("123") == 123
    for bad in ("１２３", "1_2", "+123", " 123", "0", "999999999999"):
        assert judged_pid_text(bad) is None, bad


def test_alive_exact_thread_only():
    class EvilThread(threading.Thread):
        def is_alive(self):
            raise RuntimeError("hook")

    assert judged_alive(EvilThread()) is False
    assert judged_alive(None) is False
    t = threading.Thread(target=lambda: None)
    assert judged_alive(t) is False


def test_memory_watchdog_residuals():
    from src.gateway.memory_watchdog import MemoryWatchdog

    class EvilInt(int):
        def __bool__(self):
            raise RuntimeError("bool hook")

    w = MemoryWatchdog(rss_fn=lambda: EvilInt(5))
    assert w.check_once(now=1000.0) == "ok"

    def boom(rss):
        raise RuntimeError("flush boom")

    w2 = MemoryWatchdog(warn_bytes=1, flush_bytes=2,
                        restart_bytes=10**9, rss_fn=lambda: 100,
                        on_flush=boom)
    assert w2.check_once(now=1000.0) == "flush"

    w3 = MemoryWatchdog(warn_bytes=1, flush_bytes=2,
                        restart_bytes=10**9, rss_fn=lambda: 100,
                        on_flush=lambda r: None)
    w3._last_flush_at = 9999999999.0
    assert w3.check_once(now=1000.0) == "flush"

    w4 = MemoryWatchdog(warn_bytes=10, flush_bytes=20,
                        restart_bytes=10**9,
                        rss_fn=lambda: 500 * 1024 * 1024,
                        on_flush=lambda r: None)
    w4.check_once(now=1000.0)
    assert w4.status()["last_rss_mb"] == 500.0

    w5 = MemoryWatchdog(marker_path="api_key=sk-abcdefghijklmnopqrstuvwx")
    assert w5._marker_path == ""


def test_parent_env_shadow_pid_refused(monkeypatch):
    from src.common.parent_watch import watch_parent

    class Server:
        should_exit = False

    monkeypatch.setenv("JARVIS_PARENT_PID", "１２３")
    assert watch_parent(Server(), interval=0.05) is None
    monkeypatch.setenv("JARVIS_PARENT_PID", "1_2")
    assert watch_parent(Server(), interval=0.05) is None


def test_disk_status_fallback_clean(monkeypatch):
    import src.common.disk_pressure as dp

    def boom():
        raise RuntimeError("api_key=sk-abcdefghijklmnopqrstuvwx ‮evil")

    monkeypatch.setattr(dp, "get_disk_monitor", boom)
    st = dp.disk_status()
    assert "sk-" not in str(st["last_probe_error"])
    assert "‮" not in str(st["last_probe_error"])


def test_probe_write_alias_dir_refused(tmp_path):
    from src.common.disk_pressure import probe_write

    with pytest.raises(ValueError):
        probe_write("CON")
    probe_write(str(tmp_path))
