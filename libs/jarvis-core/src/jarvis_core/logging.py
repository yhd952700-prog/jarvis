"""Structlog-configured logging for jarvis AI OS."""
import logging

import structlog

from ._value import level_or_none


def configure_logging(level: str = "INFO"):
    """Configure structlog JSON output at a judged level."""
    judged = level_or_none(level)
    if judged is None:
        raise ValueError("invalid log level")
    logging.basicConfig(level=getattr(logging, judged))
    structlog.configure(
        processors=[
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.add_log_level,
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(),
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=False,
    )
    return logging.getLogger(__name__)
