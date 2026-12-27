"""log-check 2026-12-27 guards: residual log shapes fail-closed."""
import io
import json
import logging

import pytest

from src.logging_config import (
    ConsoleVisibilityFilter, StructuredJsonFormatter, load_uvicorn_log_config,
    log_event, resolve_log_file)
from src.reliability.structured_log import StructuredLogger
from src.tech_ops.log_analysis import LogAnalysisError, analyze


def _rec(**kw):
    r = logging.LogRecord("x", logging.INFO, "p", 1, "hello", (), None)
    for k, v in kw.items():
        setattr(r, k, v)
    return r


def test_formatter_tampered_record_never_crashes_or_rides():
    f = StructuredJsonFormatter()
    for kw in ({"created": float("inf")}, {"created": float("nan")},
               {"created": {"s": "SECRET"}}, {"created": 1e18},
               {"levelname": {"s": "SECRET"}},
               {"event": {"api_key": "SECRET"}},
               {"component": {"s": "SECRET"}}):
        out = json.loads(f.format(_rec(**kw)))
        assert "SECRET" not in json.dumps(out)
        assert isinstance(out["level"], str) and isinstance(out["ts"], str)
    cycle = {}
    cycle["self"] = cycle
    out = json.loads(f.format(_rec(val=cycle, nan=float("nan"),
                                   bad={("k", "SECRET"): 1})))
    assert "SECRET" not in json.dumps(out)
    assert out["nan"] is None


def test_console_filter_and_log_event_judged():
    r = _rec()
    r.levelno = {"s": 1}
    assert ConsoleVisibilityFilter().filter(r) is False
    lg = logging.getLogger("log-check-probe")
    lg.handlers = [logging.StreamHandler(io.StringIO())]
    lg.setLevel(1)
    lg.propagate = False
    for args in (({"api_key": "SECRET"}, "m"), ("ev", {"s": "SECRET"}),
                 ("ev", "m", "false"), ("ev", "m", True), ("", "m")):
        with pytest.raises(ValueError):
            log_event(lg, *args)
    with pytest.raises(ValueError):
        log_event("notlogger", "ev", "m")
    log_event(lg, "approval.decision", "ok", logging.INFO, "comp", n=1)


def test_log_paths_judged():
    for bad in ({"s": 1}, "", 123, "a\x00b"):
        with pytest.raises(ValueError):
            resolve_log_file(bad)
        with pytest.raises(ValueError):
            load_uvicorn_log_config(bad)


def test_structured_fields_cleaned():
    stream = io.StringIO()
    lg = logging.getLogger("log-check-struct")
    lg.handlers = [logging.StreamHandler(stream)]
    lg.setLevel(1)
    lg.propagate = False
    s = StructuredLogger("log-check-struct")
    s.info("hi", val={"api_key": "SECRET"}, nan=float("inf"))
    out = stream.getvalue()
    assert "SECRET" not in out and "Infinity" not in out
    json.loads(out.strip().splitlines()[-1])
    with pytest.raises(ValueError):
        s.info({"s": "SECRET"})


def test_log_analysis_judged():
    with pytest.raises(LogAnalysisError):
        analyze({"s": 1}, ["ERROR x"])
    with pytest.raises(LogAnalysisError):
        analyze("sp", "ERROR one\nERROR two")
    with pytest.raises(LogAnalysisError):
        analyze("sp", 123)
    out = analyze("sp", [{"api_key": "SECRET"}, 123,
                         '{"level":{"s":"SECRET"},"message":{"a":"SECRET"},'
                         '"space_id":"sp","ts":{"s":"SECRET"}}',
                         "ERROR boom"])
    assert "SECRET" not in json.dumps(out)
    assert out["total"] == 2  # non-string lines read absent
