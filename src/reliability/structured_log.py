"""Structured (JSON-line) logging for JARVIS reliability signals.

structlog is the sole structured-logging authority in ``src`` (global
expansion batch 3, shard C, 2026-12-19): the hand-written
``_JsonFormatter`` that duplicated ``logging_config``'s JSON formatter
is deleted, and the unused second structured-logging dependency
(python-json-logger, zero imports) is removed from the declarations.

NON-INTRUSIVE: creates its own logger namespace ``jarvis.reliability``
and does NOT replace or reconfigure the application's root logging.
Each record is emitted as a single-line JSON object so downstream log
shippers / Loki / ES can parse fields directly. The emitted field
contract is unchanged from the hand-written implementation:
``ts`` (epoch float), ``level`` (upper-case), ``logger``, ``msg``,
plus caller fields (``None`` values dropped); an ``exc_info`` field is
rendered under ``exc``.
"""
from __future__ import annotations

import logging
import sys
import time
from typing import Any, Dict, MutableMapping

import structlog

_DEFAULT_LOGGER = "jarvis.reliability"


def _legacy_fields(
    logger: logging.Logger, method_name: str, event_dict: MutableMapping[str, Any]
) -> MutableMapping[str, Any]:
    """Map structlog's event dict onto the legacy field contract.

    Caller-supplied fields win over the defaults, matching the old
    ``payload.update(extra)`` order.
    """
    event = event_dict.pop("event", "")
    event_dict.setdefault("msg", event)
    event_dict.setdefault("ts", time.time())
    event_dict.setdefault("level", method_name.upper())
    event_dict.setdefault("logger", logger.name)
    exc_info = event_dict.pop("exc_info", None)
    if exc_info:
        event_dict.setdefault(
            "exc", logging.Formatter().formatException(exc_info)
        )
    return event_dict


class StructuredLogger:
    """structlog bound logger emitting structured JSON lines.

    Thin API-compatibility shell only: rendering, field processing and
    JSON serialisation are structlog's (processor chain +
    ``JSONRenderer``); this class keeps the call sites in
    ``checkpointer`` / ``tracing`` unchanged.
    """

    def __init__(self, name: str = _DEFAULT_LOGGER, level: int = logging.INFO) -> None:
        self._logger = logging.getLogger(name)
        if not self._logger.handlers:
            self._logger.addHandler(logging.StreamHandler(sys.stderr))
            self._logger.setLevel(level)
            self._logger.propagate = False
        self._bound = structlog.wrap_logger(
            self._logger,
            processors=[
                _legacy_fields,
                structlog.processors.JSONRenderer(
                    ensure_ascii=False, default=str
                ),
            ],
            wrapper_class=structlog.stdlib.BoundLogger,
        )

    def _emit(self, method: str, msg: str, **fields: Any) -> None:
        clean = {k: v for k, v in fields.items() if v is not None}
        getattr(self._bound, method)(msg, **clean)

    def debug(self, msg: str, **fields: Any) -> None:
        self._emit("debug", msg, **fields)

    def info(self, msg: str, **fields: Any) -> None:
        self._emit("info", msg, **fields)

    def warning(self, msg: str, **fields: Any) -> None:
        self._emit("warning", msg, **fields)

    def error(self, msg: str, **fields: Any) -> None:
        self._emit("error", msg, **fields)

    def critical(self, msg: str, **fields: Any) -> None:
        self._emit("critical", msg, **fields)


_LOGGER_CACHE: Dict[str, StructuredLogger] = {}


def get_struct_logger(name: str = _DEFAULT_LOGGER) -> StructuredLogger:
    cached = _LOGGER_CACHE.get(name)
    if cached is None:
        cached = StructuredLogger(name)
        _LOGGER_CACHE[name] = cached
    return cached
