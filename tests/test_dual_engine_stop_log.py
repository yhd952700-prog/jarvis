"""Stop-log judgement sole authority is the TS core
(dual259 A): src/desktop/stop_log.py judges through
sidecar/src/stop-log-judgement.ts via the resident
test transport injected in conftest; only typed facts cross
IPC and a core outage fails closed."""
from __future__ import annotations

import pytest

import src.dual_engine.stop_log_judgement as contract
from src.desktop import stop_log


def test_describe_verdicts():
    line = stop_log.describe_stop_attribution(
        "tray", caller_pid=4321, graceful=True, forced=False, at=0)
    assert line.startswith("evt=gateway.stop source=tray caller_pid=4321 at=")
    assert line.endswith(" graceful=True forced=False")
    line = stop_log.describe_stop_attribution("")
    assert "source=unknown" in line
    assert "caller_pid=unknown(caller_pid_unavailable)" in line
    assert "graceful=unknown forced=unknown" in line
    line = stop_log.describe_stop_attribution(
        "external", caller_pid="7788", graceful=0, forced=1, at=0)
    assert "caller_pid=7788" in line
    assert "graceful=False forced=True" in line


def test_append_verdicts(tmp_path):
    log_path = tmp_path / "logs" / "desktop.log"
    assert stop_log.append_stop_attribution(
        log_path, "external", caller_pid=7788) is True
    content = log_path.read_text(encoding="utf-8")
    assert "src.desktop.stop: evt=gateway.stop source=external" in content
    assert "caller_pid=7788" in content

    class Boom:
        @property
        def parent(self):
            raise OSError("nope")

    assert stop_log.append_stop_attribution(Boom(), "external") is False


def test_core_unavailable_fails_closed(monkeypatch, tmp_path):
    def down(*args, **kw):
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(contract.SidecarUnavailableError):
        stop_log.describe_stop_attribution("tray", at=0)
    with pytest.raises(contract.SidecarUnavailableError):
        stop_log.append_stop_attribution(tmp_path / "x.log", "tray")
