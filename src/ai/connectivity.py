"""Connectivity probe + degraded-mode monitor (FULLMARKS Step2 E15).

Why this module exists
-----------------------
E15 (offline capability groundwork) needs a *backend* answer to "are we
online?", not just the frontend's ``navigator.onLine`` + ``/v1/ready``
poll (E4 399, Workbench.tsx). The monitor answers with a cached probe so
the gateway can say, honestly:

* online  -> cloud capabilities are usable;
* offline -> degraded mode: local capabilities stay available, cloud
  capabilities are explicitly marked unavailable, and the product never
  pretends to be online.

The default probe is a plain TCP connect to a configurable host:port
(default ``1.1.1.1:443``, overridable via ``JARVIS_CONNECTIVITY_PROBE_HOST``
/ ``JARVIS_CONNECTIVITY_PROBE_PORT``). It performs no HTTP request, sends
no credentials, and needs no API key. Tests inject a fake ``probe``
callable; production never depends on the fake.

Auto-recovery: ``ConnectivityMonitor.status()`` re-probes when the cached
result is older than ``max_age_seconds`` (default 30 s), so a restored
link flips the mode back to ``online`` without a restart or a manual
toggle.
"""

from __future__ import annotations

import os
import socket
import threading
import time
from datetime import datetime, timezone
from typing import Any, Callable, Dict, Optional

DEFAULT_PROBE_HOST = "1.1.1.1"
DEFAULT_PROBE_PORT = 443
DEFAULT_TIMEOUT_SECONDS = 3.0
DEFAULT_MAX_AGE_SECONDS = 30.0


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _default_probe(timeout: float = DEFAULT_TIMEOUT_SECONDS) -> bool:
    """TCP connect to the configured probe target. True = reachable."""
    host = os.environ.get("JARVIS_CONNECTIVITY_PROBE_HOST") or DEFAULT_PROBE_HOST
    try:
        port = int(os.environ.get("JARVIS_CONNECTIVITY_PROBE_PORT") or DEFAULT_PROBE_PORT)
    except ValueError:
        port = DEFAULT_PROBE_PORT
    sock = socket.create_connection((host, port), timeout=timeout)
    try:
        return True
    finally:
        sock.close()


def probe_connectivity(
    *,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
    probe: Optional[Callable[[], bool]] = None,
) -> Dict[str, Any]:
    """Run one connectivity probe and return a self-describing result.

    ``probe`` is an injectable callable returning True when online
    (tests use it; production passes None and gets the TCP probe).
    The result never claims more than the probe established.
    """
    started = time.monotonic()
    online = False
    detail = ""
    try:
        if probe is not None:
            online = bool(probe())
            method = "injected"
        else:
            online = bool(_default_probe(timeout=timeout))
            method = "tcp"
    except Exception as exc:  # noqa: BLE001 - a failed probe is offline, not an error
        online = False
        method = "injected" if probe is not None else "tcp"
        detail = f"probe failed: {exc}"
    latency_ms = int((time.monotonic() - started) * 1000)
    if not detail:
        detail = "reachable" if online else "unreachable"
    return {
        "online": online,
        "method": method,
        "detail": detail,
        "latency_ms": latency_ms,
        "checked_at": _now_iso(),
    }


class ConnectivityMonitor:
    """Cached connectivity state with stale-then-reprobe semantics."""

    def __init__(
        self,
        *,
        probe: Optional[Callable[[], bool]] = None,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
        max_age_seconds: float = DEFAULT_MAX_AGE_SECONDS,
    ) -> None:
        self._probe = probe
        self._timeout = timeout
        self._max_age_seconds = float(max_age_seconds)
        self._lock = threading.Lock()
        self._last: Optional[Dict[str, Any]] = None
        self._last_monotonic: float = 0.0

    def status(self, *, force: bool = False) -> Dict[str, Any]:
        """Current connectivity; re-probes when the cache is stale.

        ``force=True`` always re-probes (the POST /v1/offline/probe path).
        """
        with self._lock:
            now = time.monotonic()
            if (
                not force
                and self._last is not None
                and (now - self._last_monotonic) < self._max_age_seconds
            ):
                return dict(self._last)
            result = probe_connectivity(timeout=self._timeout, probe=self._probe)
            self._last = result
            self._last_monotonic = now
            return dict(result)

    @property
    def last(self) -> Optional[Dict[str, Any]]:
        with self._lock:
            return dict(self._last) if self._last is not None else None


_monitor_lock = threading.Lock()
_monitor: Optional[ConnectivityMonitor] = None


def get_connectivity_monitor() -> ConnectivityMonitor:
    """Process-wide monitor singleton (tests reset it via reset_...)."""
    global _monitor
    if _monitor is None:
        with _monitor_lock:
            if _monitor is None:
                _monitor = ConnectivityMonitor()
    return _monitor


def reset_connectivity_monitor() -> None:
    global _monitor
    with _monitor_lock:
        _monitor = None


__all__ = [
    "ConnectivityMonitor",
    "get_connectivity_monitor",
    "probe_connectivity",
    "reset_connectivity_monitor",
]
