"""Prometheus metrics for jarvis AI OS."""
import logging
import threading

from prometheus_client import Counter, Gauge, Histogram, start_http_server

from ._value import port_or_none

logger = logging.getLogger(__name__)

api_requests_total = Counter(
    "jarvis_api_requests_total", "Total API requests",
    ["method", "endpoint", "status"])
api_errors_total = Counter(
    "jarvis_api_errors_total", "Total API errors", ["method", "endpoint"])
active_connections = Gauge("jarvis_active_connections", "Active connections")
request_duration = Histogram(
    "jarvis_request_duration_seconds", "Request duration in seconds",
    ["endpoint"])
daily_cost_total = Gauge(
    "jarvis_daily_cost_total", "Total daily cost in USD", ["user_id"])

_started_ports = set()
_lock = threading.Lock()


def start_metrics_server(port: int = 8000):
    """Start the metrics server once per judged port.

    Returns True when this call started it, False when already
    running on that port; garbage ports refuse.
    """
    judged = port_or_none(port)
    if judged is None:
        raise ValueError("invalid metrics port")
    with _lock:
        if judged in _started_ports:
            return False
        start_http_server(judged)
        _started_ports.add(judged)
    logger.info("Metrics server started on port %s", judged)
    return True
