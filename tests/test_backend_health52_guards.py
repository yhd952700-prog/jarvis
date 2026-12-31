"""health52 guards: post-ready tail in thread under lazy; stages marked."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN = (ROOT / "src/gateway/main.py").read_text(encoding="utf-8")


def test_post_ready_tail_thread_when_lazy():
    assert "def _post_ready_tail_sync" in MAIN
    assert 'name="jarvis-lazy-tail"' in MAIN
    assert "app.state.post_ready_thread" in MAIN
    fn = MAIN.split("def _post_ready_tail_sync", 1)[1].split("yield  # App runs here", 1)[0]
    for needle in ("resume_on_startup", "_get_wf_scheduler()",
                   "recover_durable()", "MemoryWatchdog", "DiskPressureMonitor",
                   "call_soon_threadsafe"):
        assert needle in fn, needle


def test_tail_stages_marked_and_shutdown_waits():
    for mark in ("手机访问恢复完成", "resident pump 启动完成",
                 "工作流调度器启动完成", "磁盘压力监视器启动完成"):
        assert mark in MAIN, mark
    shutdown = MAIN.split("yield  # App runs here", 1)[1]
    assert "post_ready_thread" in shutdown
