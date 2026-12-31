"""log-check-b 2026-12-27 guards: rotation/scrub/formatter residual shapes."""
import json
import logging

import pytest

from src.bootstrap_log import read_bootstrap_log
from src.logging_config import (
    MultiProcessRotatingFileHandler, RedactingFormatter,
    RotatingTextWriter, StructuredJsonFormatter, resolve_log_file,
    rotate_backups, scrub_legacy_log_leaks, scrub_log_file)


def _rec(msg="hello"):
    return logging.LogRecord("x", logging.INFO, "p", 1, msg, (), None)


def test_rotation_constructor_garbage_neutral(tmp_path):
    target = str(tmp_path / "a.log")
    for kwargs in ({"maxBytes": "false"}, {"maxBytes": {"s": "SECRET"}},
                   {"maxBytes": float("inf")}, {"maxBytes": True},
                   {"maxBytes": -1}, {"backupCount": 10 ** 9},
                   {"backupCount": -5}, {"backupCount": "false"},
                   {"encoding": {"s": "SECRET"}},
                   {"encoding": "bogus-codec-xyz"}, {"delay": "false"}):
        with pytest.raises(ValueError) as exc:
            MultiProcessRotatingFileHandler(target, **kwargs)
        assert "SECRET" not in str(exc.value)
    for bad in ({"s": "SECRET"}, "", "   ", 123):
        with pytest.raises(ValueError):
            MultiProcessRotatingFileHandler(bad)
    with pytest.raises(ValueError):
        RotatingTextWriter(target, maxBytes=[1])
    with pytest.raises(ValueError):
        RotatingTextWriter(target, redact="false")
    with pytest.raises(ValueError):
        rotate_backups(target, {"s": "SECRET"})
    with pytest.raises(ValueError):
        rotate_backups(target, 10 ** 7)
    with pytest.raises(ValueError):
        rotate_backups({"s": "SECRET"}, 3)


def test_tampered_handler_attrs_never_crash_or_hang(tmp_path):
    path = tmp_path / "a.log"
    path.write_text("x" * 100)
    handler = MultiProcessRotatingFileHandler(
        str(path), maxBytes=10, backupCount=2)
    handler.maxBytes = {"s": "SECRET"}
    handler.backupCount = 10 ** 9
    handler.encoding = {"s": "SECRET"}
    handler.baseFilename = {"s": "SECRET"}
    handler.terminator = {"s": "SECRET"}
    handler.emit(_rec("still written"))
    assert "still written" in path.read_text()
    writer = RotatingTextWriter(str(tmp_path / "w.log"), redact=True)
    writer.redact = "false"
    writer.encoding = {"s": "SECRET"}
    assert writer.write("api_key=SECRETX123\n") > 0
    assert "SECRETX123" not in (tmp_path / "w.log").read_text()
    with pytest.raises((TypeError, ValueError)):
        writer.write({"s": "SECRET"})
    with pytest.raises((TypeError, ValueError)):
        writer.write(b"hi\n")


def test_resolve_log_file_traversal_refused(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("JARVIS_LOG_DIR", raising=False)
    for bad in ("../evil.log", "logs/../../evil.log",
                "/x/logs/../../evil.log", "..\\evil.log"):
        with pytest.raises(ValueError):
            resolve_log_file(bad)
    assert resolve_log_file("logs/jarvis.log") == tmp_path / "logs" / "jarvis.log"


def test_scrub_symlinks_and_garbage(tmp_path):
    outside = tmp_path / "outside.log"
    outside.write_text("api_key=SECRETX123\n")
    log_dir = tmp_path / "logs"
    log_dir.mkdir()
    (log_dir / "jarvis.log").symlink_to(outside)
    scrub_legacy_log_leaks(log_dir)
    assert outside.read_text() == "api_key=SECRETX123\n"
    assert (log_dir / "jarvis.log").is_symlink()
    # Planted marker symlink must not fake "already scrubbed" nor
    # write through to its target.
    log_dir2 = tmp_path / "logs2"
    log_dir2.mkdir()
    (log_dir2 / "jarvis.log").write_text("api_key=SECRETX123\n")
    victim = tmp_path / "victim.txt"
    from src.logging_config import REDACTION_VERSION
    (log_dir2 / f".redaction-scrub-v{REDACTION_VERSION}").symlink_to(victim)
    scrub_legacy_log_leaks(log_dir2)
    assert "SECRETX123" not in (log_dir2 / "jarvis.log").read_text()
    assert not victim.exists()
    assert scrub_log_file({"s": "SECRET"}) is False
    assert scrub_log_file(outside, max_bytes="false") is False
    assert scrub_legacy_log_leaks({"s": "SECRET"}) == []


def test_formatter_garbage_and_huge_message_bounded():
    with pytest.raises(ValueError):
        RedactingFormatter(format={"s": "SECRET"})
    with pytest.raises(ValueError):
        RedactingFormatter(format="hi", style="z")
    record = _rec("A" * 100000)
    record.__dict__[("a", "b")] = "SECRET"
    record.__dict__["api_key"] = "SECRETX123"
    out = json.loads(StructuredJsonFormatter().format(record))
    assert len(out["message"]) <= 4100
    assert "api_key" not in out
    assert "SECRET" not in json.dumps(out)
    text = RedactingFormatter(format="%(message)s").format(_rec("B" * 100000))
    assert len(text) <= 4100


def test_bootstrap_read_tail_bounded(tmp_path, monkeypatch):
    target = tmp_path / "boot.log"
    target.write_text("old\n" * 200000 + "last1\nlast2\n")
    monkeypatch.setenv("JARVIS_BOOTSTRAP_LOG", str(target))
    assert read_bootstrap_log(2) == "last1\nlast2"
