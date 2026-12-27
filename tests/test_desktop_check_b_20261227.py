"""desktop-check-b: verdict backfill + stop-log/diagnostics
input shapes fail closed (probe-proved 2026-12-27)."""
from __future__ import annotations

import os
from pathlib import Path

import pytest

import src.desktop as desk
import src.desktop._platform as pf
import src.desktop.stop_log as sl
import src.desktop.window_icon as wi


def _faithful_stop(params):
    if params.get("error_stage"):
        return {"action": "raise_probe", "stage": params["error_stage"]}
    if params["op"] == "describe":
        lab = lambda s: "True" if s == "true" else "False" if s == "false" else "unknown"  # noqa: E731
        return {
            "action": "line",
            "source": "value" if params.get("source_present") else "unknown",
            "pid": "value" if params.get("pid_present") else "unknown",
            "graceful": lab(params.get("graceful_state")),
            "forced": lab(params.get("forced_state")),
        }
    return {"action": "false" if params.get("outcome") == "oserror" else "true"}


def test_window_icon_verdict_tamper_rejected(monkeypatch, tmp_path):
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "jarvis.ico").write_bytes(b"x")
    for verdict in (
        {"action": "path", "index": -1},
        {"action": "path", "index": 999},
        {"action": "path", "index": True},
        {"action": "path", "index": 1},
        {"action": "none"},
        {"action": "none", "api_key": "SECRET"},
        {"action": "raise_probe", "stage": "candidate"},
        "garbage",
        None,
    ):
        monkeypatch.setattr(wi, "_judge", lambda p, v=verdict: v)
        with pytest.raises(RuntimeError):
            wi.mascot_icon_path(tmp_path)


def test_window_icon_fake_uri_and_apply_rejected(monkeypatch):
    def judge(params):
        if params["op"] in ("icon", "png"):
            return {"action": "none"}
        if params["op"] == "data_uri":
            return {"action": "uri"}
        return {"action": "true"}

    monkeypatch.setattr(wi, "_judge", judge)
    wi.mascot_data_uri.cache_clear()
    try:
        with pytest.raises(RuntimeError):
            wi.mascot_data_uri()
    finally:
        wi.mascot_data_uri.cache_clear()
    with pytest.raises(RuntimeError):
        wi.apply_window_icon(object())


def test_stop_log_verdict_tamper_rejected(monkeypatch, tmp_path):
    monkeypatch.setattr(sl, "_judge", lambda p: {
        "action": "line", "source": "value", "pid": "value",
        "graceful": {"api_key": "SECRET"}, "forced": "False"})
    with pytest.raises(RuntimeError):
        sl.describe_stop_attribution("tray", caller_pid=123, graceful=True)
    monkeypatch.setattr(sl, "_judge", lambda p: {
        "action": "line", "source": "unknown",
        "pid": "unknown", "graceful": "True", "forced": "False"})
    with pytest.raises(RuntimeError):
        sl.describe_stop_attribution("tray", caller_pid=123, graceful=True)
    monkeypatch.setattr(sl, "_judge",
                        lambda p: {"action": "raise_probe", "stage": "pid"})
    with pytest.raises(RuntimeError):
        sl.describe_stop_attribution("tray")

    def append_judge(action):
        def judge(params):
            if params["op"] == "append":
                return {"action": action}
            return _faithful_stop(params)
        return judge

    monkeypatch.setattr(sl, "_judge", append_judge("true"))
    with pytest.raises(RuntimeError):
        sl.append_stop_attribution(tmp_path, "tray")  # directory: OSError
    monkeypatch.setattr(sl, "_judge", append_judge("false"))
    with pytest.raises(RuntimeError):
        sl.append_stop_attribution(tmp_path / "x.log", "tray")


def test_stop_log_input_shapes_judged(monkeypatch):
    monkeypatch.setattr(sl, "_judge", _faithful_stop)
    line = sl.describe_stop_attribution({"api_key": "SECRET"}, at=0)
    assert "source=unknown" in line and "SECRET" not in line
    line = sl.describe_stop_attribution("tray\n2099 fake", at=0)
    assert "source=unknown" in line and "\n" not in line
    line = sl.describe_stop_attribution("x" * 100000, at=0)
    assert "source=unknown" in line and len(line) < 300
    line = sl.describe_stop_attribution(
        "tray", caller_pid=True, graceful="false", forced=1, at=0)
    assert "caller_pid=unknown(caller_pid_unavailable)" in line
    assert "graceful=unknown" in line and "forced=True" in line
    for pid in (-5, 1.9, 0, "12x", {"a": 1}):
        line = sl.describe_stop_attribution("tray", caller_pid=pid, at=0)
        assert "caller_pid=unknown(caller_pid_unavailable)" in line
    # legacy shapes preserved
    line = sl.describe_stop_attribution(
        "external", caller_pid="7788", graceful=0, forced=1, at=0)
    assert "caller_pid=7788" in line
    assert "graceful=False forced=True" in line
    for at in (float("inf"), float("nan"), "now", {"a": 1}):
        line = sl.describe_stop_attribution("tray", at=at)
        assert line.startswith("evt=gateway.stop source=tray")


def test_platform_verdict_tamper_rejected(monkeypatch):
    class Os:
        def __init__(self, name):
            self.name = name

    class Sub:
        CREATE_NO_WINDOW = {"api_key": "SECRET"}

    monkeypatch.setattr(pf, "os", Os("posix"))
    monkeypatch.setattr(pf, "_judge", lambda p: {"action": "probe_flag"})
    with pytest.raises(RuntimeError):
        pf.no_window_flags()
    monkeypatch.setattr(pf, "os", Os("nt"))
    monkeypatch.setattr(pf, "_judge", lambda p: {"action": "return_zero"})
    with pytest.raises(RuntimeError):
        pf.no_window_flags()
    monkeypatch.setattr(pf, "_judge",
                        lambda p: {"action": "raise_probe", "stage": "os_name"})
    with pytest.raises(RuntimeError):
        pf.no_window_flags()
    monkeypatch.setattr(pf, "_judge", lambda p: "garbage")
    with pytest.raises(RuntimeError):
        pf.no_window_flags()
    monkeypatch.setattr(pf, "subprocess", Sub)
    monkeypatch.setattr(pf, "_judge", lambda p: (
        {"action": "probe_flag"} if p["op"] == "platform"
        else {"action": "return_flag"}))
    with pytest.raises(RuntimeError):
        pf.no_window_flags()


def test_diagnostics_dir_env_judged(monkeypatch, tmp_path):
    default = Path.home() / "Jarvis" / "diagnostics"
    monkeypatch.delenv("LOCALAPPDATA", raising=False)
    for bad in ("/tmp/x\nFAKE", "x" * 5000, "relative/path",
                "/tmp/\x01x", "  "):
        monkeypatch.setenv("JARVIS_DIAGNOSTICS_DIR", bad)
        assert desk.diagnostics_dir() == default
    monkeypatch.setenv("JARVIS_DIAGNOSTICS_DIR", str(tmp_path / "diag"))
    assert desk.diagnostics_dir() == tmp_path / "diag"
    assert os.environ["JARVIS_DIAGNOSTICS_DIR"]
