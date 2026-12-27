"""heartbeat-check-b 守卫：看门狗/metrics/死亡报告心跳残留面。

探针实证：LoopStallWatchdog threshold inf 永不报停滞、容器崩、
_beat_wall inf/nan/容器假 ok 或崩；MetricCollector 篡改
_last_heartbeat inf/nan/容器使心跳间隔 -inf/nan/崩（告警面）；
death_report 容器 at/content/source repr（含 secret）骑行报告与
摘要、diagnose 心跳年龄容器崩、inf/nan/bool/负数照进证据。
判定扩唯一权威 src/common/heartbeat_value.py。
"""
import time

SECRET = "SECRET-HEARTBEAT-B"


def test_watchdog_threshold_garbage_never_disables_stall():
    from src.gateway.main import LoopStallWatchdog

    for bad in (float("inf"), float("nan"), True, "x",
                {"api_key": SECRET}, -5, 0, 10 ** 400):
        wd = LoopStallWatchdog(threshold=bad)
        wd._beat_wall = time.time() - 100
        snap = wd.last_heartbeat()
        assert snap["status"] == "stalled", (bad, snap)
        assert SECRET not in repr(snap)
    ok = LoopStallWatchdog(threshold=60.0)
    ok._beat_wall = time.time() - 100
    assert ok.last_heartbeat()["status"] == "stalled"
    ok._beat_wall = time.time()
    assert ok.last_heartbeat()["status"] == "ok"


def test_watchdog_beat_wall_garbage_reads_unknown():
    from src.gateway.main import LoopStallWatchdog

    wd = LoopStallWatchdog()
    for bad in (float("inf"), float("nan"), True, "2026",
                {"api_key": SECRET}, 10 ** 400, -1):
        wd._beat_wall = bad
        snap = wd.last_heartbeat()
        assert snap["status"] == "unknown", (bad, snap)
        assert snap["last_heartbeat_at"] is None
        assert snap["last_heartbeat_age_seconds"] is None
        assert SECRET not in repr(snap)


def test_watchdog_max_dumps_garbage_bounded():
    from src.gateway.main import LoopStallWatchdog

    for bad in (True, "x", {"api_key": SECRET}, -1, 10 ** 400,
                float("inf")):
        wd = LoopStallWatchdog(max_dumps=bad)
        assert isinstance(wd.max_dumps, int)
        assert 0 <= wd.max_dumps <= 100


def test_metrics_heartbeat_interval_tampered_last():
    from src.observability.metrics import MetricCollector

    mc = MetricCollector()
    for bad in (float("inf"), float("nan"), "x",
                {"api_key": SECRET}, True, 10 ** 400, -1):
        mc._last_heartbeat = bad
        value = mc._service_heartbeat_interval()
        assert value == value and value not in (float("inf"),)
        assert 0.0 <= value < 60.0, (bad, value)
        # 篡改后自愈：下一次间隔正常小值
        assert 0.0 <= mc._service_heartbeat_interval() < 60.0


def test_death_report_heartbeat_containers_never_ride():
    from src.observability.death_report import build_report, render_summary

    report = build_report(
        kind="gateway", name="g", pid=None, system={},
        sample={"at": {"api_key": SECRET},
                "ready": {"api_key": SECRET},
                "probe": {"x": SECRET}})
    assert SECRET not in repr(report["last_heartbeat"])
    report2 = build_report(
        kind="gateway", name="g", pid=None, system={},
        last_heartbeat_at={"api_key": SECRET},
        last_heartbeat_content={"api_key": SECRET},
        last_heartbeat_source={"api_key": SECRET})
    assert SECRET not in repr(report2["last_heartbeat"])
    assert report2["last_heartbeat"]["at"] is None
    summary = render_summary({"last_heartbeat": {
        "at": {"api_key": SECRET}, "age_seconds": {"x": 1},
        "source": [SECRET], "content": {"api_key": SECRET}}})
    assert SECRET not in summary
    # 真值保留
    good = build_report(
        kind="gateway", name="g", pid=None, system={},
        died_at="2026-12-08T15:00:10Z",
        last_heartbeat_at="2026-12-08T15:00:09Z",
        last_heartbeat_content="alive, rss_kb=120000",
        last_heartbeat_source="supervisor-rss-sample")
    assert good["last_heartbeat"]["age_seconds"] == 1.0
    assert good["last_heartbeat"]["content"] == "alive, rss_kb=120000"


def test_diagnose_heartbeat_age_garbage_no_evidence():
    from src.observability.death_report import diagnose

    for bad in ({"api_key": SECRET}, float("inf"), float("nan"),
                True, -5, "x", 10 ** 400):
        verdict = diagnose(death_kind="vanished",
                           heartbeat_age_seconds=bad)
        assert SECRET not in repr(verdict)
        assert not any("heartbeat" in e for e in verdict["evidence"]), bad
    good = diagnose(death_kind="vanished", heartbeat_age_seconds=3.25)
    assert any("3.2" in e or "3.3" in e for e in good["evidence"])
