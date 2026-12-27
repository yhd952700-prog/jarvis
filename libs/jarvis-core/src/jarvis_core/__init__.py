"""jarvis-core standalone library (lazy public surface)."""

__all__ = ["configure_logging", "start_metrics_server"]


def __getattr__(name):
    if name == "configure_logging":
        from .logging import configure_logging

        return configure_logging
    if name == "start_metrics_server":
        from .metrics import start_metrics_server

        return start_metrics_server
    raise AttributeError(name)
