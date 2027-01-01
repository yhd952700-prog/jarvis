"""Route I/J v19: log rotation + correlation propagation, true-run.

Probed 2026-12-31 before writing; real gaps found and fixed in this batch:

- production ``config/logging.yaml`` had NO correlation filter: only
  ``jarvis.*`` loggers injected trace/correlation ids, so ``src.*``
  records propagating to the root rotating/structured handlers lost
  ``correlation_id`` entirely and could not be joined per request.
  Fix: ``CorrelationFilter`` on every handler (old installed config
  copies get it injected by ``_normalize_runtime_config``), text format
  carries ``[cid=...]``, structured JSON always carries frozen
  ``trace_id``/``correlation_id`` fields.
- an explicitly passed ``correlation_id`` (log_event field / extra)
  was silently overwritten by the context id in both injection
  filters. Explicit valid id now wins; garbage (CRLF/container)
  falls back to context/"-", never log-forges.

Verified by true runs below: correlation survives rotation as a
contiguous retained suffix with no dup/loss inside retention, async
and thread contexts do not cross-contaminate, 8-thread concurrent
emit keeps every line with its own cid, an oversized record is capped
and rotation continues, rotation failure never drops the new record
or the old generation, an unwritable path warns once and never
raises, and retention pruning (age + total cap) never deletes the
active log and round-trips its report (corrupt report reads None).
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest
import yaml

from src.ai.observability import TraceContext, get_logger
from src.logging_config import (
    CorrelationFilter,
    MultiProcessRotatingFileHandler,
    StructuredJsonFormatter,
    _normalize_runtime_config,
    log_event,
    prune_log_retention,
    read_retention_report,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(autouse=True)
def _reset_context():
    TraceContext.reset()
    yield
    TraceContext.reset()


def _rotating(tmp_path, name="app.log", max_bytes=2048, backup=3,
              formatter=None):
    path = tmp_path / name
    handler = MultiProcessRotatingFileHandler(
        str(path), maxBytes=max_bytes, backupCount=backup)
    handler.setFormatter(formatter or StructuredJsonFormatter())
    return path, handler


def _attach(logger, handler):
    logger.handlers.clear()
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    return logger


def test_production_config_correlation_survives_rotation(tmp_path):
    """Real config, redirected: src.* + jarvis.* + explicit cid rotate."""
    config = yaml.safe_load(
        (REPO_ROOT / "config" / "logging.yaml").read_text(encoding="utf-8"))
    assert config["filters"]["correlation"]["()"] == \
        "src.logging_config.CorrelationFilter"
    for name in ("app_file", "structured_file", "error_file"):
        assert "correlation" in config["handlers"][name]["filters"]
        config["handlers"][name]["filename"] = str(tmp_path / f"{name}.log")
        config["handlers"][name]["maxBytes"] = 4096
        config["handlers"][name]["backupCount"] = 3
    config["handlers"]["console"]["level"] = "CRITICAL"
    config_file = tmp_path / "logging.yaml"
    config_file.write_text(yaml.safe_dump(config), encoding="utf-8")

    script = (
        "import logging, logging.config, sys, yaml\n"
        "from src.ai.observability import TraceContext, get_logger\n"
        "from src.logging_config import log_event\n"
        "cfg = yaml.safe_load(open(sys.argv[1], encoding='utf-8'))\n"
        "logging.config.dictConfig(cfg)\n"
        "TraceContext.set(correlation_id='corr-ctx-001')\n"
        "src_log = logging.getLogger('src.gateway.probe')\n"
        "jarvis_log = get_logger('v19.probe')\n"
        "for i in range(80):\n"
        "    src_log.info('src tick %d', i)\n"
        "    log_event(jarvis_log, 'probe.tick', f'jarvis tick {i}',"
        " correlation_id='corr-explicit-002', seq=i)\n"
        "logging.shutdown()\n"
    )
    subprocess.run(
        [sys.executable, "-c", script, str(config_file)],
        check=True, cwd=str(tmp_path), capture_output=True, text=True,
        env={**os.environ, "PYTHONPATH": str(REPO_ROOT)})

    structured = sorted(
        p for p in tmp_path.glob("structured_file.log*")
        if not p.name.endswith(".lock"))
    assert 1 < len(structured) <= 4, "rotation must happen and stay bounded"
    rows = [json.loads(line) for p in structured
            for line in p.read_text(encoding="utf-8").splitlines()]
    assert rows, "structured channel wrote nothing"
    # Every retained row carries a cid: src.* rows get the context id,
    # explicit log_event rows keep their own (never overwritten).
    for row in rows:
        assert row["correlation_id"] in (
            "corr-ctx-001", "corr-explicit-002"), row
        assert "trace_id" in row
    explicit = [r for r in rows if r["event"] == "probe.tick"]
    assert explicit
    assert all(r["correlation_id"] == "corr-explicit-002" for r in explicit)
    seqs = sorted(r["seq"] for r in explicit)
    assert seqs == list(range(seqs[0], 80)), \
        "retained explicit rows must be a contiguous suffix, no dup/gap"
    src_rows = [r for r in rows if r["component"] == "src.gateway.probe"]
    assert src_rows
    assert all(r["correlation_id"] == "corr-ctx-001" for r in src_rows)

    text = "".join(
        p.read_text(encoding="utf-8")
        for p in sorted(tmp_path.glob("app_file.log*"))
        if not p.name.endswith(".lock"))
    assert "[cid=corr-ctx-001]" in text
    assert "[cid=corr-explicit-002]" in text


def test_old_config_gets_correlation_filter_injected():
    old = {
        "version": 1,
        "handlers": {
            "console": {"class": "logging.StreamHandler",
                        "level": "WARNING"},
            "app_file": {
                "class": "logging.handlers.RotatingFileHandler",
                "filename": "logs/jarvis.log",
                "filters": ["mine"],
            },
        },
    }
    normalized = _normalize_runtime_config(old)
    assert normalized["filters"]["correlation"]["()"] == \
        "src.logging_config.CorrelationFilter"
    assert "correlation" in normalized["handlers"]["console"]["filters"]
    # User filters keep their order; correlation appended, never duplicated.
    assert normalized["handlers"]["app_file"]["filters"] == [
        "mine", "correlation"]
    again = _normalize_runtime_config(normalized)
    assert again["handlers"]["app_file"]["filters"] == [
        "mine", "correlation"]


def test_explicit_cid_wins_garbage_falls_back(tmp_path):
    path, handler = _rotating(tmp_path, max_bytes=100_000)
    log = _attach(get_logger("v19.explicit"), handler)
    TraceContext.set(correlation_id="ctx-cid")
    log_event(log, "probe.x", "explicit", correlation_id="explicit-cid")
    log.info("plain")
    log.info("forged", extra={"correlation_id": "bad\r\nFAKE LINE"})
    handler.close()
    rows = [json.loads(line)
            for line in path.read_text(encoding="utf-8").splitlines()]
    assert [r["correlation_id"] for r in rows] == [
        "explicit-cid", "ctx-cid", "ctx-cid"]
    assert "FAKE LINE" not in path.read_text(encoding="utf-8")


def test_context_isolation_async_thread_and_invalid():
    async def worker(cid, out):
        TraceContext.set(correlation_id=cid)
        await asyncio.sleep(0.01)
        out.append(TraceContext.current().correlation_id)

    async def main():
        out = []
        await asyncio.gather(worker("async-a", out), worker("async-b", out))
        return out

    assert sorted(asyncio.run(main())) == ["async-a", "async-b"]
    assert TraceContext.current().correlation_id is None

    seen = {}

    def thread_worker(cid):
        TraceContext.set(correlation_id=cid)
        time.sleep(0.02)
        seen[cid] = TraceContext.current().correlation_id

    threads = [threading.Thread(target=thread_worker, args=(cid,))
               for cid in ("thr-a", "thr-b")]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert seen == {"thr-a": "thr-a", "thr-b": "thr-b"}

    # Garbage never enters the context and never overwrites a good id.
    TraceContext.set(correlation_id="bad\r\nFAKE")
    assert TraceContext.current().correlation_id is None
    TraceContext.set(correlation_id="good-123")
    TraceContext.set(correlation_id="bad\nx")
    assert TraceContext.current().correlation_id == "good-123"
    TraceContext.reset()
    assert TraceContext.current().correlation_id is None


def test_concurrent_emit_no_loss_no_cid_mismatch(tmp_path):
    path, handler = _rotating(
        tmp_path, name="conc.log", max_bytes=10 * 1024 * 1024, backup=2,
        formatter=logging.Formatter("%(correlation_id)s %(message)s"))
    handler.addFilter(CorrelationFilter())
    log = _attach(logging.getLogger("v19.conc"), handler)

    def emit(cid):
        TraceContext.set(correlation_id=cid)
        for i in range(50):
            log.info("item-%s-%03d", cid, i)

    threads = [threading.Thread(target=emit, args=(f"cid-{k}",))
               for k in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    handler.close()
    lines = path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 400
    assert len(set(lines)) == 400
    for line in lines:
        cid, message = line.split()
        assert message.startswith(f"item-{cid}-"), line


def test_oversized_record_capped_and_rotation_continues(tmp_path):
    path, handler = _rotating(
        tmp_path, name="big.log", max_bytes=1024, backup=2,
        formatter=logging.Formatter("%(message)s"))
    log = _attach(logging.getLogger("v19.big"), handler)
    log.info("X" * 5000)
    log.info("small-after")
    log.info("Y" * 60_000)
    log.info("tail")
    handler.close()
    files = [p for p in sorted(tmp_path.glob("big.log*"))
             if not p.name.endswith(".lock")]
    assert len(files) <= 3
    combined = "".join(p.read_text(encoding="utf-8") for p in files)
    assert "tail" in combined
    # Single record hard-capped at 50000 chars + terminator, never split
    # into an unbounded file and never blocks later records.
    assert max(p.stat().st_size for p in files) <= 50_001
    assert path.read_text(encoding="utf-8").strip() == "tail"


def test_rotation_failure_and_unwritable_never_raise(tmp_path, capsys):
    # .1 occupied by a directory: rollover shifts it aside, the new
    # record and the old generation both survive.
    path = tmp_path / "b.log"
    path.write_text("old-line\n" * 300, encoding="utf-8")
    (tmp_path / "b.log.1").mkdir()
    handler = MultiProcessRotatingFileHandler(
        str(path), maxBytes=1024, backupCount=2)
    handler.setFormatter(logging.Formatter("%(message)s"))
    log = _attach(logging.getLogger("v19.rotfail"), handler)
    log.info("must-not-lose")
    handler.close()
    assert "must-not-lose" in path.read_text(encoding="utf-8")
    assert "old-line" in (tmp_path / "b.log.1").read_text(encoding="utf-8")

    # Unwritable path: emit never raises, warns exactly once on stderr.
    blocker = tmp_path / "blocker"
    blocker.write_text("x", encoding="utf-8")
    handler = MultiProcessRotatingFileHandler(
        str(blocker / "c.log"), maxBytes=1024, backupCount=2)
    handler.setFormatter(logging.Formatter("%(message)s"))
    log = _attach(logging.getLogger("v19.unwritable"), handler)
    log.info("one")
    log.info("two")
    handler.close()
    assert capsys.readouterr().err.count("无法写入") == 1


def test_retention_age_and_cap_never_delete_active(tmp_path):
    now = time.time()
    (tmp_path / "jarvis.log").write_text("active\n" * 100, encoding="utf-8")
    for index, age_days in enumerate((30, 20, 1), start=1):
        backup = tmp_path / f"jarvis.log.{index}"
        backup.write_text("b" * 1000, encoding="utf-8")
        stamp = now - age_days * 86400
        os.utime(backup, (stamp, stamp))
    (tmp_path / "notes.txt").write_text("keepme", encoding="utf-8")

    report = prune_log_retention(
        tmp_path, retention_days=7, max_total_bytes=0, now=now)
    assert [row["name"] for row in report["deleted"]] == [
        "jarvis.log.1", "jarvis.log.2"]
    assert (tmp_path / "jarvis.log").exists()
    assert (tmp_path / "notes.txt").exists()
    assert report["report_written"] is True

    report = prune_log_retention(
        tmp_path, retention_days=0, max_total_bytes=10, now=now)
    assert [row["name"] for row in report["deleted"]] == ["jarvis.log.3"]
    assert (tmp_path / "jarvis.log").exists(), "active log is never pruned"
    assert read_retention_report(tmp_path)["status"] == "ok"

    (tmp_path / "retention.json").write_text("{broken", encoding="utf-8")
    assert read_retention_report(tmp_path) is None
