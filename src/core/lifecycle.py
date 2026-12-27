from __future__ import annotations

from typing import Any

from src.api.app import MetricsApplication
from src.common.startup_value import (
    clean_status_payload,
    status_callable_or_none,
)


class LifecycleManager:
    """Startup and shutdown container for the runtime."""

    def __init__(self, database_url: str | None = None) -> None:
        self.application = MetricsApplication(database_url=database_url)

    def _probe(self, name: str) -> dict[str, Any]:
        # startup-check: garbage application / non-callable probe /
        # exception / non-dict payload never reads started/ready,
        # and secret fields never ride into the startup payload.
        method = status_callable_or_none(
            getattr(self, "application", None), name)
        if method is None:
            return {"status": "unknown"}
        try:
            return clean_status_payload(method())
        except Exception as exc:  # noqa: BLE001 - report type only
            return {"status": "error", "error": type(exc).__name__}

    def startup(self) -> dict[str, Any]:
        health = self._probe("health")
        ready = self._probe("ready")
        started = health.get("status") == "ok" \
            and ready.get("status") == "ready"
        return {
            "status": "started" if started else "unknown",
            "health": health,
            "ready": ready,
        }

    def ready(self) -> dict[str, Any]:
        return self._probe("ready")

    def shutdown(self) -> dict[str, Any]:
        # shutdown-check: actually close the metrics repository;
        # garbage application / failed close never reads stopped.
        from src.common.shutdown_value import close_callable_or_none

        application = getattr(self, "application", None)
        if application is None or isinstance(
                application, (dict, list, tuple, set, str, bytes,
                              int, float, bool)):
            return {"status": "unknown"}
        repository = getattr(application, "repository", None)
        close = close_callable_or_none(repository)
        if close is None:
            return {"status": "unknown"}
        try:
            close()
        except Exception as exc:  # noqa: BLE001 - report type only
            return {"status": "error", "error": type(exc).__name__}
        return {"status": "stopped"}
