from __future__ import annotations

from typing import Any

from src.api.app import MetricsApplication


class LifecycleManager:
    """Startup and shutdown container for the runtime."""

    def __init__(self, database_url: str | None = None) -> None:
        self.application = MetricsApplication(database_url=database_url)

    def startup(self) -> dict[str, Any]:
        return {
            "status": "started",
            "health": self.application.health(),
            "ready": self.application.ready(),
        }

    def ready(self) -> dict[str, Any]:
        return self.application.ready()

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
