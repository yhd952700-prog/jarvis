"""Alert-sinks judgement sole authority is the TS core
(dual260 A): src/observability/alerts/sinks.py judges through
sidecar/src/alert-sinks-judgement.ts via the resident
test transport injected in conftest; only typed facts cross
IPC and a core outage fails closed."""
from __future__ import annotations

import pytest

import src.dual_engine.alert_sinks_judgement as contract
from src.observability.alerts import sinks


class _Severity:
    name = "HIGH"


class _Alert:
    severity = _Severity()
    name = "disk"
    message = "full"


def test_build_verdicts(monkeypatch):
    monkeypatch.setattr(
        sinks, "configured_channels", lambda: ([], [], False))
    assert [type(s).__name__ for s in sinks.build_sinks()] == [
        "ConsoleLogSink"]
    monkeypatch.setattr(
        sinks, "configured_channels",
        lambda: (["json://x"], [], False))
    assert [type(s).__name__ for s in sinks.build_sinks()] == [
        "ConsoleLogSink", "AppriseSink"]


def test_dispatch_verdicts():
    seen = []

    class Ok:
        def send(self, alert):
            seen.append(("ok", alert.name))

    class Bad:
        def send(self, alert):
            seen.append(("bad", alert.name))
            raise ValueError("nope")

    sinks.dispatch_alert(_Alert(), sinks=[Bad(), Ok()])
    assert seen == [("bad", "disk"), ("ok", "disk")]
    sinks.dispatch_alert(_Alert(), sinks=[])

    class Fatal:
        def send(self, alert):
            raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        sinks.dispatch_alert(_Alert(), sinks=[Fatal(), Ok()])


def test_console_and_base_verdicts(caplog):
    with pytest.raises(NotImplementedError):
        sinks.AlertSink().send(_Alert())
    assert sinks.ConsoleLogSink().send(_Alert()) is None


def test_core_unavailable_fails_closed(monkeypatch):
    def down(*args, **kw):
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(contract.SidecarUnavailableError):
        sinks.build_sinks()
    with pytest.raises(contract.SidecarUnavailableError):
        sinks.dispatch_alert(_Alert(), sinks=[])
    with pytest.raises(contract.SidecarUnavailableError):
        sinks.ConsoleLogSink().send(_Alert())
