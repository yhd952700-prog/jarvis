"""Tests for src.reliability.structured_log (structlog JSON-line logging)."""
from __future__ import annotations

import json
import logging
import sys

from src.reliability.structured_log import StructuredLogger, get_struct_logger


class _ListHandler(logging.Handler):
    def __init__(self):
        super().__init__()
        self.records = []

    def emit(self, record):
        self.records.append(record.getMessage())


def _capture(logger: StructuredLogger):
    """Replace handlers with a single capturing handler (structlog renders)."""
    logger._logger.handlers.clear()
    handler = _ListHandler()
    logger._logger.addHandler(handler)
    logger._logger.setLevel(logging.DEBUG)
    return handler


def test_struct_logger_emits_json_line():
    sl = StructuredLogger("test.rel")
    handler = _capture(sl)
    sl.info("hello", scope="audit", count=3)

    assert len(handler.records) == 1
    payload = json.loads(handler.records[0])
    assert payload["msg"] == "hello"
    assert payload["level"] == "INFO"
    assert payload["logger"] == "test.rel"
    assert payload["scope"] == "audit"
    assert payload["count"] == 3
    assert "ts" in payload


def test_struct_logger_skips_none_fields():
    sl = StructuredLogger("test.rel2")
    handler = _capture(sl)
    sl.warning("msg", keep="yes", drop=None)
    payload = json.loads(handler.records[0])
    assert payload["keep"] == "yes"
    assert "drop" not in payload


def test_get_struct_logger_caches_by_name():
    a = get_struct_logger("cache.name")
    b = get_struct_logger("cache.name")
    assert a is b
    c = get_struct_logger("other.name")
    assert a is not c


def test_struct_logger_error_and_critical():
    sl = StructuredLogger("test.rel3")
    handler = _capture(sl)
    sl.error("boom")
    sl.critical("kaboom")
    assert len(handler.records) == 2
    levels = [json.loads(r)["level"] for r in handler.records]
    assert "ERROR" in levels
    assert "CRITICAL" in levels


def test_struct_logger_includes_exc_info():
    sl = StructuredLogger("test.rel4")
    handler = _capture(sl)
    try:
        raise RuntimeError("demo")
    except RuntimeError:
        sl.error("msg", exc_info=sys.exc_info())
    payload = json.loads(handler.records[0])
    assert "exc" in payload
    assert "demo" in payload["exc"]


def test_struct_logger_non_json_field_stringified():
    sl = StructuredLogger("test.rel5")
    handler = _capture(sl)
    sl.info("msg", obj=object())
    payload = json.loads(handler.records[0])
    assert isinstance(payload["obj"], str)
