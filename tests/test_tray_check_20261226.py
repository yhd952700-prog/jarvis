"""Tray check 20261226: docs/TRAY-CHECK-20261226.md."""
from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from src.desktop import tray, tray_icons, tray_state


def test_paused_flag_only_canonical_bool(tmp_path: Path) -> None:
    desktop = tmp_path / "desktop"
    desktop.mkdir()
    flag = desktop / tray_state.PAUSED_FILE
    for raw in ('{"paused": "false"}', '{"paused": "true"}',
                '{"paused": 1}', '{"paused": []}'):
        flag.write_text(raw, encoding="utf-8")
        assert tray_state.read_paused(tmp_path) is False
    flag.write_text('{"paused": true}', encoding="utf-8")
    assert tray_state.read_paused(tmp_path) is True
    # Write face canonicalizes too: "false" must not persist as paused.
    tray_state.write_paused(tmp_path, "false", employees=True)  # type: ignore[arg-type]
    payload = json.loads(flag.read_text(encoding="utf-8"))
    assert payload["paused"] is False
    assert payload["employees"] is None
    assert tray_state.read_paused(tmp_path) is False


def test_pause_label_invalid_count_not_invented() -> None:
    assert tray.pause_label(paused=False, count=-3) == tray.LABEL_PAUSE_EMPLOYEES
    assert tray.pause_label(paused="false", count=True) == (  # type: ignore[arg-type]
        tray.LABEL_PAUSE_EMPLOYEES
    )
    assert tray.pause_label(paused=True, count=0).endswith("（已暂停 0 位）")


def _api(responses):
    def request(base, path, token, *, method="GET", timeout=None, payload=None):
        return responses[path]
    return request


def test_snapshot_interface_failures_are_error_not_idle(monkeypatch) -> None:
    monkeypatch.setattr(tray_state, "_request_json", _api({
        "/v1/goals": (200, {"goals": []}),
        "/v1/employees": (500, None),
        "/v1/policy/approvals/pending": (500, None),
    }))
    snap = tray_state.fetch_snapshot("http://127.0.0.1:1", "tok")
    assert snap["state"] == tray.STATE_ERROR
    assert snap["error"]


def test_snapshot_employee_401_is_auth_expired(monkeypatch) -> None:
    monkeypatch.setattr(tray_state, "_request_json", _api({
        "/v1/goals": (200, {"goals": []}),
        "/v1/employees": (401, None),
        "/v1/policy/approvals/pending": (200, {"count": 0}),
    }))
    snap = tray_state.fetch_snapshot("http://127.0.0.1:1", "tok")
    assert snap["authenticated"] is False
    assert snap["auth_expired"] is True


def test_snapshot_garbage_counts_unknown_not_crash(monkeypatch) -> None:
    monkeypatch.setattr(tray_state, "_request_json", _api({
        "/v1/goals": (200, {"goals": []}),
        "/v1/employees": (200, {"employee_count": math.inf, "agents": []}),
        "/v1/policy/approvals/pending": (200, {"count": True}),
    }))
    snap = tray_state.fetch_snapshot("http://127.0.0.1:1", "tok")
    assert snap["employees"] is None
    assert snap["pending_approvals"] is None
    assert snap["state"] == tray.STATE_IDLE


def test_agent_rows_dedupe_and_status_normalized(monkeypatch) -> None:
    calls = []

    def request(base, path, token, *, method="GET", timeout=None, payload=None):
        calls.append((path, method))
        if path == "/v1/employees":
            return 200, {"employee_count": 2, "agents": [
                {"id": "a1", "status": " Paused "},
                {"id": "a1", "status": "idle"},
                {"id": ["bad"], "status": "idle"},
                {"id": "a2", "status": "IDLE"},
            ]}
        return 200, {}

    monkeypatch.setattr(tray_state, "_request_json", request)
    result = tray_state.pause_all("http://127.0.0.1:1", "tok")
    assert result["paused"] == 1
    assert result["agents"] == 2
    assert ("/v1/employees/a2/pause", "POST") in calls
    assert ("/v1/employees/a1/pause", "POST") not in calls


def test_local_session_token_shape(monkeypatch) -> None:
    monkeypatch.setattr(tray_state, "_request_json", _api({
        "/v1/auth/local-session": (200, {
            "access_token": ["x"], "expires_at": math.inf}),
    }))
    assert tray_state.fetch_local_session_token("http://x") == ("", 0.0)
    monkeypatch.setattr(tray_state, "_request_json", _api({
        "/v1/auth/local-session": (200, {
            "access_token": "tok\nInjected: 1", "expires_at": 123.0}),
    }))
    assert tray_state.fetch_local_session_token("http://x") == ("", 0.0)
    monkeypatch.setattr(tray_state, "_request_json", _api({
        "/v1/auth/local-session": (200, {
            "access_token": "tok-1", "expires_at": math.inf}),
    }))
    assert tray_state.fetch_local_session_token("http://x") == ("tok-1", 0.0)


def test_state_name_cannot_traverse(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv(tray_icons.ICON_DIR_ENV, raising=False)
    assert tray_icons.asset_for("../../evil", tmp_path) is None
    with pytest.raises(ValueError):
        tray_icons.placeholder("../../evil", (1, 2, 3), tmp_path)
    with pytest.raises(ValueError):
        tray.state_icon_path("../../evil")
    # Custom safe state names keep working (existing contract,
    # pinned by test_dual_engine_tray_icons with the TS core).


def test_tray_text_and_timeout_shapes() -> None:
    widget = tray.SystemTray(lambda action: None, tooltip=["x"])  # type: ignore[arg-type]
    widget.set_tooltip(["x"])  # type: ignore[arg-type]
    assert widget.notify(["t"], ["m"], timeout=math.nan) is False  # type: ignore[arg-type]
    widget.set_action_label(tray.ACTION_QUIT, "bad\nlabel")
    assert widget.action_labels()[tray.ACTION_QUIT] == tray.LABEL_QUIT
    widget.set_disabled_actions("quit")  # type: ignore[arg-type]
    assert widget._disabled_actions == set()


def test_poller_interval_timeout_finite() -> None:
    poller = tray_state.TrayStatePoller(
        base_url=lambda: "", token=lambda: "",
        on_snapshot=lambda snap: None,
        interval=math.nan, timeout=math.inf,
    )
    assert math.isfinite(poller._interval) and poller._interval >= 0.5
    assert math.isfinite(poller._timeout) and poller._timeout > 0
