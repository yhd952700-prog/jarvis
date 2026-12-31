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

Dual-engine split (sixty-eighth A): the connectivity *judgement*
(probe result shaping, cache freshness, probe target choice) lives
ONLY in the TS core ``sidecar/src/connectivity-status.ts`` (IPC
``connectivity.status``, global_legacy envelope, fail-closed). This
module is the adapter: the probe callable / TCP socket, monotonic
timing, cache state, env values and exception text stay Python
single truth; only typed facts cross IPC. Core unavailable raises --
no online/offline verdict is fabricated, and a core failure on the
default TCP probe path propagates instead of masquerading as offline.
"""

from __future__ import annotations

import os
import socket
import threading
import time
from typing import Any, Callable, Dict, Optional
from src._time import utc_now_iso_z as _now_iso
from src.common import fallback_value as _fv

DEFAULT_PROBE_HOST = "1.1.1.1"
DEFAULT_PROBE_PORT = 443
DEFAULT_TIMEOUT_SECONDS = 3.0
DEFAULT_MAX_AGE_SECONDS = 30.0


# ---------------------------------------------------------------------------
# Connectivity judgement adapter (dual-engine sixty-eighth A): shape
# conversion only below -- float kind/value facts, truthiness, and the
# int(port) conversion outcome. Every decision over those facts is the
# TS core's; the Python judgement was deleted.
# ---------------------------------------------------------------------------

def _conn_num_fact(value: float) -> dict[str, Any]:
    if value != value:
        return {"kind": "nan", "value": None}
    if value in (float("inf"), float("-inf")):
        return {"kind": "inf" if value > 0 else "-inf", "value": None}
    return {"kind": "finite", "value": value}


def _conn_probe_facts(has_probe: bool, failed: bool, truthy: bool,
                      elapsed_ms: float) -> dict[str, Any]:
    return {
        "has_probe": has_probe,
        "outcome": {"kind": "error" if failed else "ok", "truthy": truthy},
        "elapsed_ms": _conn_num_fact(elapsed_ms),
    }


def _conn_cache_facts(force: Any, has_last: bool, age: float,
                      max_age: float) -> dict[str, Any]:
    return {
        "force": bool(force),
        "has_last": has_last,
        "age": _conn_num_fact(age),
        "max_age": _conn_num_fact(max_age),
    }


def _conn_target_facts(host_raw: Any, port_raw: Any) -> dict[str, Any]:
    if port_raw:
        try:
            port_fact: dict[str, Any] = {
                "truthy": True, "value": str(int(port_raw)), "error": None}
        except Exception as exc:  # noqa: BLE001 - error name is the fact
            port_fact = {"truthy": True, "value": None,
                         "error": type(exc).__name__}
    else:
        port_fact = {"truthy": False, "value": None, "error": None}
    return {"host_truthy": bool(host_raw), "port": port_fact}


def _conn_raise(verdict: dict[str, Any]) -> None:
    # connect-check: verdict is judged before this runs, so
    # error is None or a known conversion-error name only; a
    # container error crashed unhashable and unknown names
    # echoed.
    error = verdict.get("error")
    if error:
        raise {"ValueError": ValueError, "TypeError": TypeError,
               "OverflowError": OverflowError}[error](
                   f"connectivity conversion failed: {error}")


def _conn_call(method: str, facts: dict[str, Any]) -> dict[str, Any]:
    from src.common.connection_value import (
        connectivity_cache_verdict_or_none,
        connectivity_probe_verdict_or_none,
        connectivity_target_verdict_or_none,
    )
    from src.dual_engine.connectivity_status import (
        GLOBAL_SPACE,
        ConnectivityStatusContractError,
        default_client,
    )

    verdict = default_client().call(method, GLOBAL_SPACE, facts)
    # connect-check: tampered verdict backfill rode unchecked
    # (online="false" truthy, container method/latency secret
    # into the response, use_cache="false" cache-fresh,
    # garbage port crashing int() with echo). Only the TS
    # core's exact shape, consistent with the facts sent.
    if method == "probe":
        outcome = facts.get("outcome") or {}
        judged = connectivity_probe_verdict_or_none(
            verdict, facts.get("has_probe"),
            outcome.get("kind") == "error", outcome.get("truthy"))
    elif method == "cache":
        judged = connectivity_cache_verdict_or_none(
            verdict, facts.get("force"), facts.get("has_last"))
    elif method == "target":
        judged = connectivity_target_verdict_or_none(
            verdict, facts.get("host_truthy"))
    else:
        judged = None
    if judged is None:
        raise ConnectivityStatusContractError(
            "connectivity status core refused: malformed verdict")
    return judged


def _default_probe(timeout: float = DEFAULT_TIMEOUT_SECONDS) -> bool:
    """TCP connect to the configured probe target. True = reachable."""
    host_raw = os.environ.get("JARVIS_CONNECTIVITY_PROBE_HOST")
    port_raw = os.environ.get("JARVIS_CONNECTIVITY_PROBE_PORT")
    verdict = _conn_call("target", _conn_target_facts(host_raw, port_raw))
    _conn_raise(verdict)
    host = host_raw if verdict["host_from"] == "env" else DEFAULT_PROBE_HOST
    sock = socket.create_connection(
        (host, int(verdict["port"])), timeout=timeout)
    try:
        return True
    finally:
        sock.close()


def probe_connectivity(
    *,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
    probe: Optional[Callable[[], bool]] = None,
) -> dict[str, Any]:
    """Run one connectivity probe and return a self-describing result.

    ``probe`` is an injectable callable returning True when online
    (tests use it; production passes None and gets the TCP probe).
    The result never claims more than the probe established.
    """
    # fallback-check: 非 callable 探针是接线错不冒充离线，超时
    # 带宽判定，探针只认真 True（"false" 不报在线）。
    timeout = _fv.timeout(timeout)
    probe = _fv.callable_or_none(probe, "probe")
    started = time.monotonic()
    failed = False
    truthy = False
    exc: Optional[Exception] = None
    try:
        truthy = (probe() is True if probe is not None
                  else _default_probe(timeout=timeout) is True)
    except Exception as err:  # noqa: BLE001 - a failed probe is offline
        from src.dual_engine.computer import ComputerContractError

        if probe is None and isinstance(err, ComputerContractError):
            raise  # core down is not an offline verdict: fail closed
        failed = True
        exc = err
    elapsed_ms = (time.monotonic() - started) * 1000
    verdict = _conn_call(
        "probe",
        _conn_probe_facts(probe is not None, failed, truthy, elapsed_ms))
    _conn_raise(verdict)
    detail_kind = verdict["detail_kind"]
    detail = (f"probe failed: {_fv.detail(exc)}"
              if detail_kind == "failed" else detail_kind)
    return {
        "online": verdict["online"],
        "method": verdict["method"],
        "detail": detail,
        "latency_ms": verdict["latency_ms"],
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
        self._probe = _fv.callable_or_none(probe, "probe")
        self._timeout = _fv.timeout(timeout)
        self._max_age_seconds = _fv.max_age(max_age_seconds)
        self._lock = threading.Lock()
        self._last: Optional[Dict[str, Any]] = None
        self._last_monotonic: float = 0.0

    def status(self, *, force: bool = False) -> Dict[str, Any]:
        """Current connectivity; re-probes when the cache is stale.

        ``force=True`` always re-probes (the POST /v1/offline/probe path).
        """
        force = _fv.flag(force, "force")
        with self._lock:
            now = time.monotonic()
            verdict = _conn_call("cache", _conn_cache_facts(
                force, self._last is not None,
                now - self._last_monotonic, self._max_age_seconds))
            if verdict["use_cache"]:
                return dict(self._last)  # type: ignore[arg-type]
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
