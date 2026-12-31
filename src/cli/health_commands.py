"""Health check CLI commands for Jarvis AI OS.

Provides command-line interface for system health operations:
- health check, health status
- health components
- health history
- readiness, liveness checks
"""

from __future__ import annotations

import argparse
import json
import shutil
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional

from src.common.cli_value import finite_number_or_raise, int_or_raise, text_or_raise

# Components below have no live probe wired in this module, so their
# status must NOT be reported as healthy. They are "unknown" until a
# real probe is wired for each of them.
_UNPROBED_MESSAGE = (
    "Not probed: no live check is wired for this component, "
    "status is not verified"
)

# Health judgement (overall priority, counts, readiness,
# liveness, probe tiering incl. the disk usage boundary,
# history filtering/slicing) is the TypeScript core's sole
# authority (sidecar/src/health-judgement.ts, IPC
# health.judgement); this module is the adapter: component
# registry, probe execution, messages, timestamps and
# rendering stay Python, only typed facts cross IPC
# (status enum strings, probe success, measured disk used
# fraction, history time deltas, limit -- never a
# component name, message, path, user text or credential).
# Core unavailable fails closed: the call raises, no
# health verdict is fabricated.


def _status_fact(status: Any) -> Any:
    """Typed IPC fact for a component status value."""
    if isinstance(status, CliHealthStatus):
        return status.value
    if status is None or isinstance(status, (str, bool, int)):
        return status
    if isinstance(status, float) and status == status and abs(status) != float("inf"):
        return status
    return {"unrepresentable_status": True}


def _call(method: str, params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.health_judgement import GLOBAL_SPACE, default_client

    return default_client().call(method, GLOBAL_SPACE, params)


def _judge(statuses: list[Any], process_present: bool = False,
           process_status: Any = None) -> dict[str, Any]:
    return _call("judge", {
        "statuses": [_status_fact(st) for st in statuses],
        "process_present": process_present,
        "process_status": _status_fact(process_status),
    })


def _probe_status(kind: str, ok: bool,
                  used_fraction: float | None = None) -> CliHealthStatus:
    if used_fraction is None:
        fraction: Any = None
    elif used_fraction != used_fraction:
        fraction = {"special": "nan"}
    elif used_fraction == float("inf"):
        fraction = {"special": "inf"}
    elif used_fraction == float("-inf"):
        fraction = {"special": "-inf"}
    else:
        fraction = used_fraction
    verdict = _call("probe", {
        "probe_kind": kind, "ok": ok, "used_fraction": fraction,
    })
    return CliHealthStatus(verdict["status"])


def _probe_process() -> ComponentHealth:
    """Probe the current process (real RSS via psutil sole authority)."""
    started = time.monotonic()
    try:
        from ..common.system_metrics import process_rss_bytes

        rss_mb = process_rss_bytes() / (1024 * 1024)
        return ComponentHealth(
            name="process",
            status=_probe_status("process", True),
            message=f"Process running (RSS {rss_mb:.1f} MB)",
            response_time_ms=round((time.monotonic() - started) * 1000, 2),
        )
    except Exception as exc:  # noqa: BLE001 - probe must never raise
        return ComponentHealth(
            name="process",
            status=_probe_status("process", False),
            message=f"Process probe failed: {exc}",
        )


def _probe_disk() -> ComponentHealth:
    """Probe the root filesystem (real measurement via shutil)."""
    started = time.monotonic()
    try:
        usage = shutil.disk_usage("/")
        from src.common.health_value import judged_disk_usage

        used_percent, free_gb = judged_disk_usage(usage)
        if used_percent < 0:
            return ComponentHealth(
                name="disk",
                status=_probe_status("disk", False),
                message="Disk usage reading unavailable",
                response_time_ms=round(
                    (time.monotonic() - started) * 1000, 2),
            )
        used_fraction = used_percent / 100.0
        return ComponentHealth(
            name="disk",
            status=_probe_status("disk", True, used_fraction),
            message=f"Disk {used_fraction:.1%} used ({free_gb:.0f} GiB free)",
            response_time_ms=round((time.monotonic() - started) * 1000, 2),
        )
    except Exception as exc:  # noqa: BLE001 - probe must never raise
        return ComponentHealth(
            name="disk",
            status=_probe_status("disk", False),
            message=f"Disk probe failed: {exc}",
        )


class CliHealthStatus(str, Enum):
    """Overall health status."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"


class CliCheckType(str, Enum):
    """Types of health checks."""
    LIVENESS = "liveness"
    READINESS = "readiness"
    STARTUP = "startup"


@dataclass
class ComponentHealth:
    """Health status of a single component."""
    name: str
    status: CliHealthStatus
    message: str = ""
    response_time_ms: float = 0.0
    last_checked: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def __post_init__(self) -> None:
        text_or_raise(self.name, "name")
        if not isinstance(self.status, CliHealthStatus):
            raise ValueError("status must be a CliHealthStatus")
        text_or_raise(self.message, "message", allow_empty=True)
        self.response_time_ms = finite_number_or_raise(
            self.response_time_ms, "response_time_ms")
        text_or_raise(self.last_checked, "last_checked")


@dataclass
class HealthHistoryEntry:
    """A historical health check record."""
    timestamp: str
    overall_status: CliHealthStatus
    components: Dict[str, str]

    def __post_init__(self) -> None:
        # History judgement (history-check-b): secret/future/
        # garbage timestamps and namespace/reserved/Windows/
        # shadow-duplicate components with garbage statuses rode
        # health history verbatim; judgement is history_value.
        from src.common.history_value import (
            components_or_none, history_timestamp_or_none)
        timestamp = history_timestamp_or_none(self.timestamp)
        if timestamp is None:
            raise ValueError("timestamp must be a history timestamp")
        self.timestamp = timestamp
        if type(self.overall_status) is not CliHealthStatus:
            raise ValueError("overall_status must be a CliHealthStatus")
        components = components_or_none(
            self.components, [s.value for s in CliHealthStatus])
        if components is None:
            raise ValueError("components must map component to status")
        self.components = components


class HealthChecker:
    """Health checker for CLI operations.

    Only the process itself and the local disk are really probed here
    (system_metrics / shutil). The other components have no live check wired in
    this module and are reported as UNKNOWN, never as healthy.
    In production this would integrate with the real health check system
    in src.health.health_check.
    """

    def __init__(self) -> None:
        self._components: Dict[str, ComponentHealth] = {
            name: ComponentHealth(
                name=name, status=CliHealthStatus.UNKNOWN, message=_UNPROBED_MESSAGE
            )
            for name in (
                "database",
                "ai_provider",
                "memory_store",
                "auth_service",
                "message_bus",
            )
        }
        self._components["process"] = _probe_process()
        self._components["disk"] = _probe_disk()
        self._history: List[HealthHistoryEntry] = []

    def _record_history(self) -> None:
        """Record current state to history."""
        if type(self._history) is not list:
            self._history = []
        self._history.append(
            HealthHistoryEntry(
                timestamp=datetime.utcnow().isoformat(),
                overall_status=self._compute_overall(),
                components={
                    name: comp.status.value
                    for name, comp in self._components.items()
                },
            )
        )
        # Keep last 100 entries
        if len(self._history) > 100:
            self._history = self._history[-100:]

    def _compute_overall(self) -> CliHealthStatus:
        """Overall health status from components (TS core verdict).

        "unknown" is never reported as "healthy": if any component is
        unprobed, the overall status is at best UNKNOWN.
        """
        verdict = _judge([c.status for c in self._components.values()])
        return CliHealthStatus(verdict["overall"])

    def run_check(self) -> Dict[str, Any]:
        """Run a full health check on all components.

        Re-probes the process and disk for real; the other components
        have no live probe and stay UNKNOWN with their last_checked
        timestamp refreshed.

        Returns:
            Dict with overall status and component details.
        """
        # Re-probe what can actually be probed.
        self._components["process"] = _probe_process()
        self._components["disk"] = _probe_disk()
        for comp in self._components.values():
            comp.last_checked = datetime.utcnow().isoformat()
        self._record_history()
        overall = self._compute_overall()
        return {
            "overall_status": overall.value,
            "checked_at": datetime.utcnow().isoformat(),
            "component_count": len(self._components),
            "components": {
                name: {
                    "status": comp.status.value,
                    "message": comp.message,
                    "response_time_ms": comp.response_time_ms,
                    "last_checked": comp.last_checked,
                }
                for name, comp in self._components.items()
            },
        }

    def get_status(self) -> Dict[str, Any]:
        """Get current health status without running a new check.

        Returns:
            Dict with cached health status.
        """
        verdict = _judge([c.status for c in self._components.values()])
        counts = verdict["counts"]
        return {
            "overall_status": verdict["overall"],
            "component_count": len(self._components),
            "healthy_count": counts["healthy"],
            "degraded_count": counts["degraded"],
            "unhealthy_count": counts["unhealthy"],
            "unknown_count": counts["unknown"],
        }

    def list_components(self) -> Dict[str, Any]:
        """List all health-monitored components.

        Returns:
            Dict with component list and statuses.
        """
        return {
            "components": [
                {
                    "name": name,
                    "status": comp.status.value,
                    "message": comp.message,
                    "response_time_ms": comp.response_time_ms,
                    "last_checked": comp.last_checked,
                }
                for name, comp in self._components.items()
            ]
        }

    def get_history(
        self, limit: int = 20, hours: Optional[int] = None
    ) -> Dict[str, Any]:
        """Get health check history.

        Args:
            limit: Maximum number of history entries.
            hours: Optional time window in hours.

        Returns:
            Dict with history entries.
        """
        limit = int_or_raise(limit, "limit")
        if hours is not None:
            hours = int_or_raise(hours, "hours", minimum=0)
        # Read face (history-check-b): tampered rows clean out,
        # never crash or present secret/future history verbatim.
        from src.common.history_value import (
            components_clean, history_rows, history_timestamp_or_none)
        entries = []
        for entry in reversed(history_rows(self._history)):
            if type(entry) is not HealthHistoryEntry:
                continue
            timestamp = history_timestamp_or_none(entry.timestamp)
            if timestamp is None or \
                    type(entry.overall_status) is not CliHealthStatus:
                continue
            entries.append(HealthHistoryEntry(
                timestamp=timestamp,
                overall_status=entry.overall_status,
                components=components_clean(
                    entry.components,
                    [s.value for s in CliHealthStatus])))
        if hours:
            cutoff = datetime.utcnow() - timedelta(hours=hours)
            deltas: list[float | None] = [
                (datetime.fromisoformat(e.timestamp) - cutoff).total_seconds()
                for e in entries
            ]
        else:
            deltas = [None] * len(entries)
        import operator

        try:
            limit_index = operator.index(limit)
        except TypeError:
            raise TypeError(
                "slice indices must be integers or None or have an "
                "__index__ method"
            ) from None
        verdict = _call("history", {
            "deltas": deltas,
            "hours_truthy": bool(hours),
            "limit": limit_index,
        })
        entries = [entries[i] for i in verdict["indices"]]
        return {
            "total": len(entries),
            "limit": limit,
            "hours": hours,
            "entries": [
                {
                    "timestamp": e.timestamp,
                    "overall_status": e.overall_status.value,
                    "components": e.components,
                }
                for e in entries
            ],
        }

    def check_liveness(self) -> Dict[str, Any]:
        """Perform a liveness check.

        Liveness is real here: this code is executing in the process.
        The process is dead only if its probe reports UNHEALTHY; an
        UNKNOWN probe (measurement unavailable) still means alive.

        Returns:
            Dict with liveness status.
        """
        process_status = self._components["process"].status
        alive = _judge([], True, process_status)["alive"]
        return {
            "status": "alive" if alive else "dead",
            "alive": alive,
            "checked_at": datetime.utcnow().isoformat(),
        }

    def check_readiness(self) -> Dict[str, Any]:
        """Perform a readiness check.

        Returns:
            Dict with readiness status.
        """
        names = list(self._components)
        verdict = _judge([self._components[n].status for n in names])
        ready = verdict["ready"]
        return {
            "status": "ready" if ready else "not_ready",
            "ready": ready,
            "checked_at": datetime.utcnow().isoformat(),
            "unready_components": [names[i] for i in verdict["unready_indices"]],
        }

    def set_component_status(
        self, component: str, status: str, message: str = ""
    ) -> Dict[str, Any]:
        """Set a component's health status (for testing / simulation).

        Args:
            component: Component name.
            status: New health status value.
            message: Optional status message.

        Returns:
            Dict with updated component info.

        Raises:
            ValueError: If component not found.
        """
        component = text_or_raise(component, "component")
        status = text_or_raise(status, "status")
        message = text_or_raise(message, "message", allow_empty=True)
        comp = self._components.get(component)
        if not comp:
            raise ValueError(f"Component not found: {component}")
        try:
            comp.status = CliHealthStatus(status)
        except ValueError:
            raise ValueError("status is not a valid health status") from None
        comp.message = message
        comp.last_checked = datetime.utcnow().isoformat()
        return {
            "component": component,
            "status": comp.status.value,
            "message": comp.message,
        }


# =====================================================================
# CLI Parser
# =====================================================================


def register_health_commands(
    subparsers: argparse._SubParsersAction,
) -> None:
    """Register health subcommands under the given argparse subparser.

    Args:
        subparsers: The parent subparsers action to attach to.
    """
    p_health = subparsers.add_parser("health", help="System health checks")
    health_sub = p_health.add_subparsers(dest="health_command", required=True)

    # health check
    p_check = health_sub.add_parser("check", help="Run a full health check")
    p_check.add_argument("--component", help="Check only a specific component")

    # health status
    health_sub.add_parser("status", help="Show current health status (cached)")

    # health components
    health_sub.add_parser("components", help="List all monitored components")

    # health history
    p_history = health_sub.add_parser("history", help="Show health check history")
    p_history.add_argument("--limit", type=int, default=20, help="Result limit")
    p_history.add_argument("--hours", type=int, help="Time window in hours")

    # health liveness
    health_sub.add_parser("liveness", help="Liveness probe")

    # health readiness
    health_sub.add_parser("readiness", help="Readiness probe")

    # health set (for testing)
    p_set = health_sub.add_parser(
        "set-component", help="Set component status (for testing/simulation)"
    )
    p_set.add_argument("component", help="Component name")
    p_set.add_argument(
        "status",
        choices=["healthy", "degraded", "unhealthy", "unknown"],
        help="New status",
    )
    p_set.add_argument("--message", default="", help="Status message")


# =====================================================================
# Command Handler
# =====================================================================


def handle_health_command(
    args: argparse.Namespace, checker: HealthChecker
) -> int:
    """Dispatch a health CLI command to the appropriate handler.

    Args:
        args: Parsed argparse namespace.
        checker: HealthChecker instance.

    Returns:
        Exit code (0 for success, 1 for error).
    """
    try:
        if args.health_command == "check":
            result = checker.run_check()
        elif args.health_command == "status":
            result = checker.get_status()
        elif args.health_command == "components":
            result = checker.list_components()
        elif args.health_command == "history":
            result = checker.get_history(limit=args.limit, hours=args.hours)
        elif args.health_command == "liveness":
            result = checker.check_liveness()
        elif args.health_command == "readiness":
            result = checker.check_readiness()
        elif args.health_command == "set-component":
            result = checker.set_component_status(
                args.component, args.status, args.message
            )
        else:
            print(f"Unknown health command: {args.health_command}")
            return 1

        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    except ValueError as exc:
        print(json.dumps({"error": str(exc)}, indent=2, ensure_ascii=False))
        return 1
