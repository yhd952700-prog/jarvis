"""P2-7: gateway startup self-check failure alerting (disk pressure).

Covers:
- on_degraded / on_recovered callback plumbing on DiskPressureMonitor:
  a failing probe flips to degraded, fires the callback, and the
  boot_report entry is visible; recovery clears it again.
- boot_report.add_degraded / clear_degraded roundtrip for disk_pressure.
- /v1/ready surfaces ``checks["disk"]["startup_alert"]`` when a
  disk_pressure entry is registered, and drops it after recovery.
- End-to-end lifespan path: with JARVIS_DISK_MIN_FREE_MB set absurdly
  high, the synchronous startup probe fails, the ERROR log line and
  the /v1/ready startup_alert are both visible.
"""

import logging

import pytest
from fastapi.testclient import TestClient

from src.common import disk_pressure as dp
from src.gateway.main import get_app
from src.observability import boot_report


@pytest.fixture(autouse=True)
def _isolate_disk_state(monkeypatch):
    """Each test starts from a clean singleton + empty boot_report."""
    dp.reset_disk_monitor()
    boot_report.reset_degraded()
    yield
    dp.reset_disk_monitor()
    boot_report.reset_degraded()


def _failing_probe(error="No space left on device (simulated)"):
    def _probe():
        raise OSError(28, error)

    return _probe


def test_on_degraded_registers_boot_report_and_recovery_clears_it(caplog):
    seen = []
    monitor = dp.DiskPressureMonitor(
        probe_fn=_failing_probe(),
        on_degraded=lambda err: (
            seen.append(("degraded", err)),
            boot_report.add_degraded(
                "disk_pressure",
                str(monitor.probe_dir),
                err,
                "disk pressure degraded",
            ),
        ),
        on_recovered=lambda: (
            seen.append(("recovered",)),
            boot_report.clear_degraded("disk_pressure"),
        ),
    )
    try:
        assert monitor.check_once() == "degraded-confirming"
        assert monitor.check_once() == "degraded"
        assert monitor.degraded is True
        assert ("degraded", "[Errno 28] No space left on device (simulated)") in seen
        entries = [
            item
            for item in boot_report.degraded_components()
            if item["subsystem"] == "disk_pressure"
        ]
        assert len(entries) == 1
        assert "No space left" in entries[0]["sqlite_msg"]

        # Recovery: a healthy probe twice flips back and clears the entry.
        monitor._probe_fn = lambda: None
        assert monitor.check_once() == "recovering"
        assert monitor.check_once() == "recovered"
        assert monitor.degraded is False
        assert boot_report.degraded_components() == []
        assert any(kind == "recovered" for kind, *_ in seen)
    finally:
        monitor.stop()


def test_ready_shows_startup_alert_when_disk_pressure_registered():
    monitor = dp.DiskPressureMonitor(probe_fn=_failing_probe())
    try:
        monitor.check_once()
        monitor.check_once()
        assert monitor.degraded is True
        dp.set_disk_monitor(monitor)
        boot_report.add_degraded(
            "disk_pressure",
            str(monitor.probe_dir),
            "No space left on device (simulated)",
            "release disk quota",
        )

        client = TestClient(get_app())
        resp = client.get("/v1/ready")
        assert resp.status_code == 503, resp.text
        disk = resp.json()["checks"]["disk"]
        assert disk["status"] == "degraded"
        assert disk["degraded"] is True
        alert = disk.get("startup_alert")
        assert alert is not None
        assert alert["subsystem"] == "disk_pressure"
        assert "No space left" in alert["message"]
        assert alert["action"] == "release disk quota"

        # After recovery the alert disappears from /v1/ready.
        monitor._probe_fn = lambda: None
        monitor.check_once()
        monitor.check_once()
        assert monitor.degraded is False
        boot_report.clear_degraded("disk_pressure")
        resp2 = client.get("/v1/ready")
        assert resp2.json()["checks"]["disk"].get("startup_alert") is None
    finally:
        monitor.stop()


def test_startup_probe_failure_alerts_via_lifespan(monkeypatch, caplog):
    """Absurd free-space threshold => startup probe fails at lifespan.

    The synchronous initial probe in lifespan must degrade the monitor,
    log STARTUP ALERT at ERROR, and /v1/ready must carry startup_alert.
    """
    monkeypatch.setenv("JARVIS_DISK_MIN_FREE_MB", "999999999")
    with caplog.at_level(logging.ERROR, logger="src.gateway.main"):
        with TestClient(get_app()) as client:
            assert any(
                "STARTUP ALERT" in record.getMessage()
                and "disk pressure" in record.getMessage().lower()
                for record in caplog.records
            ), "expected an ERROR STARTUP ALERT log line at startup"
            entries = [
                item
                for item in boot_report.degraded_components()
                if item["subsystem"] == "disk_pressure"
            ]
            assert len(entries) == 1
            resp = client.get("/v1/ready")
            assert resp.status_code == 503, resp.text
            disk = resp.json()["checks"]["disk"]
            assert disk.get("startup_alert") is not None
            assert disk["startup_alert"]["subsystem"] == "disk_pressure"
