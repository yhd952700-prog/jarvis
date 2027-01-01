"""Route I/J v20: SLO alert delivery + multi-process log/store, true-run.

Probed 2026-12-31 before writing; real gap found and fixed:

- ``AlertStore`` held a startup snapshot and rewrote the whole JSON
  file per emit with only in-process locks: 4 processes x 25 emits
  persisted 25/100 (last writer wins, 75 alerts silently lost).
  Fix: mutators run in a cross-process file-lock write transaction
  that reloads/merges before modifying; reads reload on mtime/size
  change so ``list_firing`` dedupe is not stale across processes.
  Lock wait is 60s: first write carries judgement-core cold start
  (measured 6s+) and the 15s default timed out under 4-way first
  writes, which would have dropped alerts.

Verified by true runs below: production SLO rule breach persists and
delivers over real HTTP to a local webhook via Apprise (no fake
factory), sustained breach refreshes without re-dispatch, recovery
auto-resolves, re-breach re-delivers, dead channel counts failure
and never leaks the channel secret into status/logs, unconfigured
channels stay honestly console-only, 4 processes logging to one
rotating file lose nothing and never interleave a line, and
4 processes emitting alerts lose none with integrity intact.
"""
from __future__ import annotations

import json
import logging
import multiprocessing as mp
import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SECRET = "SECRETXYZ-v20"


@pytest.fixture
def isolated_alerts(monkeypatch, tmp_path):
    monkeypatch.setenv(
        "JARVIS_ALERTS_STORE_PATH", str(tmp_path / "alerts.json"))
    monkeypatch.setenv("AUDIT_DB_PATH", str(tmp_path / "audit.db"))
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path / "ws"))
    monkeypatch.delenv("JARVIS_ALERT_WEBHOOK", raising=False)
    monkeypatch.delenv("JARVIS_NOTIFY_URLS", raising=False)
    import src.observability.alerts.models as models_mod
    import src.observability.alerts.store as store_mod
    from src.observability.alerts import notify_channels as nc

    monkeypatch.setattr(store_mod, "_default_store", None)
    monkeypatch.setattr(models_mod, "_default_manager", None)
    nc.reset_delivery_state()
    yield tmp_path
    monkeypatch.setattr(store_mod, "_default_store", None)
    monkeypatch.setattr(models_mod, "_default_manager", None)
    nc.reset_delivery_state()


class _Webhook:
    def __init__(self):
        self.hits = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                body = self.rfile.read(
                    int(self.headers.get("Content-Length", 0)))
                outer.hits.append(body.decode("utf-8", "replace"))
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"ok")

            def log_message(self, *args):
                pass

        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.server.server_address[1]
        threading.Thread(
            target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()


def test_slo_breach_delivers_real_http_dedupe_resolve_refire(
        isolated_alerts, monkeypatch):
    pytest.importorskip("apprise")
    hook = _Webhook()
    try:
        monkeypatch.setenv(
            "JARVIS_NOTIFY_URLS",
            f"json://127.0.0.1:{hook.port}/hook?token={SECRET}")
        from src.observability.alerts import get_alert_manager, install_production_rules
        from src.observability.alerts.notify_channels import notify_status
        from src.observability.alerts.store import get_alert_store

        install_production_rules()
        manager = get_alert_manager()

        new = manager.evaluate_all({"error_rate_percent": 42.0})
        assert [a.id for a in new] == ["err_rate_high"]
        assert len(hook.hits) == 1, "breach must really deliver"
        assert "High Error Rate" in hook.hits[0]
        assert SECRET not in hook.hits[0]
        status = notify_status()
        assert status["delivery_successes"] == 1
        assert status["delivery_failures"] == 0
        assert SECRET not in json.dumps(status)
        assert [a.id for a in get_alert_store().list_firing()] == [
            "err_rate_high"]

        # Sustained breach refreshes the same alert, no re-dispatch.
        assert manager.evaluate_all({"error_rate_percent": 43.0}) == []
        assert len(hook.hits) == 1

        # Missing metric never auto-resolves; recovery does.
        assert manager.evaluate_all({}) == []
        assert len(get_alert_store().list_firing()) == 1
        assert manager.evaluate_all({"error_rate_percent": 0.1}) == []
        assert get_alert_store().list_firing() == []
        assert len(hook.hits) == 1

        # Re-breach is a new episode and delivers again.
        new = manager.evaluate_all({"error_rate_percent": 50.0})
        assert [a.id for a in new] == ["err_rate_high"]
        assert len(hook.hits) == 2
        assert notify_status()["delivery_successes"] == 2
    finally:
        hook.close()


def test_dead_channel_counts_failure_alert_persists_no_secret(
        isolated_alerts, monkeypatch, caplog):
    pytest.importorskip("apprise")
    # Port 9 (discard) on loopback: connection refused, fast failure.
    monkeypatch.setenv(
        "JARVIS_NOTIFY_URLS", f"json://127.0.0.1:9/hook?token={SECRET}")
    monkeypatch.setenv("JARVIS_NOTIFY_TIMEOUT", "2")
    from src.observability.alerts import get_alert_manager, install_production_rules
    from src.observability.alerts.notify_channels import notify_status
    from src.observability.alerts.store import get_alert_store

    install_production_rules()
    with caplog.at_level(logging.WARNING):
        new = get_alert_manager().evaluate_all(
            {"latency_p99_ms": 9000.0})
    assert [a.id for a in new] == ["latency_p99_high"]
    assert [a.id for a in get_alert_store().list_firing()] == [
        "latency_p99_high"], "delivery failure must not lose the alert"
    status = notify_status()
    assert status["delivery_failures"] == 1
    assert status["delivery_successes"] == 0
    assert status["last_delivery_status"] == "failed"
    assert SECRET not in json.dumps(status)
    assert SECRET not in caplog.text


def test_unconfigured_channels_honestly_console_only(isolated_alerts):
    from src.observability.alerts import get_alert_manager, install_production_rules
    from src.observability.alerts.notify_channels import notify_status
    from src.observability.alerts.sinks import build_sinks
    from src.observability.alerts.store import get_alert_store

    install_production_rules()
    new = get_alert_manager().evaluate_all(
        {"memory_usage_percent": 97.0})
    assert [a.id for a in new] == ["mem_usage_high"]
    assert len(get_alert_store().list_firing()) == 1
    status = notify_status()
    assert status["configured"] is False
    assert status["delivery_attempts"] == 0
    assert [type(s).__name__ for s in build_sinks()] == ["ConsoleLogSink"]


def _log_worker(path, wid, count):
    os.chdir(REPO_ROOT)
    from src.logging_config import MultiProcessRotatingFileHandler, StructuredJsonFormatter

    handler = MultiProcessRotatingFileHandler(
        path, maxBytes=8192, backupCount=20)
    handler.setFormatter(StructuredJsonFormatter())
    log = logging.getLogger(f"v20.mp.{wid}")
    log.handlers = [handler]
    log.setLevel(logging.INFO)
    log.propagate = False
    for i in range(count):
        log.info("mp-item", extra={
            "event": "mp.tick", "seq": i, "wid": wid})
    handler.close()


def test_multiprocess_log_rotation_no_loss_no_interleave(tmp_path):
    path = str(tmp_path / "mp.log")
    procs = [mp.Process(target=_log_worker, args=(path, w, 60))
             for w in range(4)]
    for proc in procs:
        proc.start()
    for proc in procs:
        proc.join(timeout=120)
    assert [p.exitcode for p in procs] == [0, 0, 0, 0]
    files = sorted(
        p for p in tmp_path.glob("mp.log*")
        if not p.name.endswith(".lock"))
    assert len(files) > 1, "rotation must actually happen"
    rows = []
    for file in files:
        for line in file.read_text(encoding="utf-8").splitlines():
            rows.append(json.loads(line))  # interleaved line would break
    assert len(rows) == 240
    for wid in range(4):
        seqs = sorted(r["seq"] for r in rows if r["wid"] == wid)
        assert seqs == list(range(60)), f"worker {wid} lost/duplicated"


def _alert_worker(path, wid, count):
    os.chdir(REPO_ROOT)
    from src.observability.alerts.models import Alert, AlertSeverity, AlertType
    from src.observability.alerts.store import AlertStore

    store = AlertStore(path)
    for i in range(count):
        store.emit_alert(Alert(
            id=f"a-{wid}-{i}",
            alert_type=AlertType.METRIC_THRESHOLD,
            name=f"n{wid}-{i}",
            severity=AlertSeverity.HIGH,
            message="m",
            source="v20",
            metric_name="error_rate_percent"), dispatch=False)


def test_multiprocess_alert_store_no_lost_update(tmp_path):
    path = str(tmp_path / "alerts.json")
    procs = [mp.Process(target=_alert_worker, args=(path, w, 8))
             for w in range(4)]
    for proc in procs:
        proc.start()
    for proc in procs:
        proc.join(timeout=180)
    assert [p.exitcode for p in procs] == [0, 0, 0, 0]
    from src.observability.alerts.store import AlertStore

    store = AlertStore(path)
    assert len(store.list_alerts()) == 32
    assert store.verify_integrity() is True
    # A second long-lived instance sees the first instance's writes
    # (read freshness) and can resolve across instances.
    other = AlertStore(path)
    assert store.resolve_alert("a-0-0") is True
    firing_ids = {a.id for a in other.list_firing()}
    assert "a-0-0" not in firing_ids
    assert len(firing_ids) == 31
