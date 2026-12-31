"""Tray check b 20261228: docs/TRAY-CHECK-B-20261228.md."""
from __future__ import annotations

import math
from pathlib import Path

from src.common.tray_value import (
    agent_id_or_none, count_or_none, duration_or_default,
    expires_or_zero, state_name_or_none, status_or_empty,
    token_or_empty,
)
from src.desktop import tray, tray_state


class _EvilInt(int):
    def __le__(self, other):  # noqa: D105
        raise RuntimeError("evil hook")

    __ge__ = __le__


class _EvilStr(str):
    def strip(self, *args):  # noqa: D105
        raise RuntimeError("evil hook")


def test_shadow_agent_identity_and_status_fold():
    assert agent_id_or_none("alice") == "alice"
    assert agent_id_or_none("human:alice") == "alice"
    assert agent_id_or_none("ＡＬＩＣＥ") == "ALICE"
    for bad in ("agent:alice", "alice:ads", "alice::$DATA", "%61lice",
                "CON", "alice.", ".alice", "alice..bob", "*",
                "global_legacy", "s.k-" + "a" * 30, "аlice"):
        assert agent_id_or_none(bad) is None, bad
    assert agent_id_or_none("café") == "café"
    assert agent_id_or_none("emp-123_ABC") == "emp-123_ABC"
    rows = tray_state._agent_rows({"agents": [
        {"id": "alice"}, {"id": "ＡＬＩＣＥ"}, {"id": "Alice"},
        {"id": "human:alice"}, {"id": "bob"}]})
    assert [row["id"] for row in rows] == ["alice", "bob"]
    assert status_or_empty("ｐａｕｓｅｄ") == "paused"
    assert status_or_empty(" ＦＡＩＬＥＤ ") == "failed"


def test_exact_numbers_token_and_state_name():
    assert count_or_none(_EvilInt(3)) is None
    assert count_or_none(3) == 3
    assert expires_or_zero(10 ** 400) == 0.0
    assert expires_or_zero(-0.0) == 0.0
    assert math.copysign(1.0, expires_or_zero(-0.0)) == 1.0
    assert duration_or_default(10 ** 400, 4.0, low=0.5, high=3600) == 4.0
    assert duration_or_default(_EvilInt(3), 4.0, low=0.5, high=3600) == 4.0
    assert token_or_empty(_EvilStr("abc")) == ""
    for bad in ("abc\x85def", "abc def", "abc‮def", "abc​def"):
        assert token_or_empty(bad) == "", repr(bad)
    assert token_or_empty(" abc.def-123 ") == "abc.def-123"
    assert state_name_or_none(_EvilStr("idle")) is None
    assert state_name_or_none("CON") is None
    assert state_name_or_none("com1") is None
    assert state_name_or_none("idle") == "idle"


def test_snapshot_shadow_goal_and_failed_status(monkeypatch):
    responses = {
        "/v1/goals": (200, {"goals": [{"state": "ｒｕｎｎｉｎｇ"},
                                      {"state": "Running "}]}),
        "/v1/employees": (200, {"agents": [
            {"id": "a", "status": "ｆａｉｌｅｄ"}], "employee_count": 1}),
    }
    monkeypatch.setattr(
        tray_state, "_request_json",
        lambda base, path, token, **kw: responses[path])
    monkeypatch.setattr(
        tray_state, "_pending_approvals_request",
        lambda base, token, timeout=2.0: (403, None))
    snap = tray_state.fetch_snapshot("http://127.0.0.1:1", "tok")
    assert snap["running_goals"] == 2
    assert snap["failed_agents"] == 1
    assert snap["state"] == tray.STATE_ERROR
    # Employee list length beyond the tray count cap is unknown.
    assert tray_state._employee_count(
        {"employees": [0] * 10_000_001}) is None


def test_paused_file_duplicate_and_shadow_keys(tmp_path: Path):
    desktop = tmp_path / "desktop"
    desktop.mkdir()
    flag = desktop / tray_state.PAUSED_FILE
    # Appending a second false must not silently unpause.
    flag.write_text('{"paused": true, "paused": false}', encoding="utf-8")
    assert tray_state.read_paused(tmp_path) is True
    flag.write_text('{"ｐａｕｓｅｄ": true}', encoding="utf-8")
    assert tray_state.read_paused(tmp_path) is True
    flag.write_text('{"paused": false}', encoding="utf-8")
    assert tray_state.read_paused(tmp_path) is False
    # Deep nesting must not crash the tray startup read.
    flag.write_text('{"paused": true, "x":' + "[" * 20000 + "]" * 20000 + "}",
                    encoding="utf-8")
    assert tray_state.read_paused(tmp_path) is False


def test_request_never_sends_token_off_loopback(monkeypatch):
    calls = []

    class Resp:
        status = 200

        def read(self, size=-1):
            return b'{"count": 1, "count": 999}'

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    def fake_open(request, timeout=None):
        calls.append(request.full_url)
        return Resp()

    monkeypatch.setattr(tray_state, "urlopen", fake_open)
    for base in ("http://evil.example.com", "http://user:pass@127.0.0.1:9",
                 "javascript:alert(1)", "http://127.0.0.1:9?x=1"):
        assert tray_state._request_json(base, "/v1/employees", "tok") == (0, None)
    assert calls == []
    # Traversal / encoded paths never ride either.
    for path in ("/v1/../admin", "/v1/%2e%2e/admin", "/v1//employees",
                 "/v1/employees?x=1", "v1/employees"):
        assert tray_state._request_json(
            "http://127.0.0.1:9", path, "tok") == (0, None)
    assert calls == []
    # Duplicate JSON keys in a response refuse the body, not last-wins.
    status, body = tray_state._request_json(
        "http://127.0.0.1:9", "/v1/employees", "tok")
    assert status == 200 and body is None


def test_tray_class_menu_and_disabled_shadow():
    names = {
        tray.tray_class_name(r"C:\Users\Alice\Data"),
        tray.tray_class_name("c:/users/alice/data"),
        tray.tray_class_name("C:\\Users\\Alice\\Data\\"),
        tray.tray_class_name(r"C:\Users\Alice\.\Data"),
    }
    assert len(names) == 1
    shell = tray.SystemTray(lambda action: None, menu_items="quit")  # type: ignore[arg-type]
    assert shell.menu_items == tray.MENU_ITEMS
    shell.set_disabled_actions({"ＱＵＩＴ", " quit "})  # type: ignore[arg-type]
    assert shell._disabled_actions == {"quit"}
    assert shell.set_state("ＩＤＬＥ") is False  # not added yet, but judged
    assert shell.state == "idle"
