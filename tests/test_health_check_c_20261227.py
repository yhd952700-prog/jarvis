"""health-check-c: health_remind caller verdict backfill +
stock-row/input shapes fail-closed (health_value)."""
import json

import pytest

from src.life import health_remind as hr
from src.life._common import LifeError
import src.dual_engine.life_health_remind_judgement as dj

SECRET = "sk-secret-xyz"


def _store(tmp_path, schedules, acks=None):
    p = tmp_path / "s.json"
    p.write_text(json.dumps({"schedules": schedules,
                             "acks": acks or []}))
    return p


def _row(rid, space, label="A"):
    return {"id": rid, "space_id": space, "label": label,
            "kind": "habit", "times": ["08:00"],
            "weekdays": [0], "active": True}


def _fake(monkeypatch, mapping):
    monkeypatch.setattr(
        dj, "judge",
        lambda method, envelope, params: mapping[params["phase"]])


def test_select_tampered_indices_no_cross_space(tmp_path, monkeypatch):
    p = _store(tmp_path, [_row("a", "s1"), _row("b", "s2", SECRET)])
    _fake(monkeypatch, {"space": {"action": "ok"},
                        "select": {"action": "ok", "indices": [-1],
                                   "count": 999, "api_key": SECRET}})
    with pytest.raises(TypeError):
        hr.list_schedules(space_id="s1", path=p)


def test_delete_bogus_action_zero_write(tmp_path, monkeypatch):
    p = _store(tmp_path, [_row("a", "s1"), _row("b", "s2")])
    before = p.read_text()
    _fake(monkeypatch, {"space": {"action": "ok"},
                        "delete": {"action": "bogus",
                                   "keep_schedules": [-1],
                                   "keep_acks": [], "removed": 999}})
    with pytest.raises(TypeError):
        hr.delete_all(space_id="s1", path=p)
    assert p.read_text() == before


def test_due_tampered_entry_no_cross_space(tmp_path, monkeypatch):
    p = _store(tmp_path, [_row("a", "s1"), _row("b", "s2", SECRET)])
    _fake(monkeypatch, {"space": {"action": "ok"},
                        "day": {"action": "ok", "weekday": 0},
                        "due": {"action": "ok",
                                "due": [{"row": -1, "time": 0}]}})
    with pytest.raises(TypeError):
        hr.due_on(space_id="s1", day="2026-12-28", path=p)


def test_weekday_garbage_neutral(tmp_path, monkeypatch):
    p = _store(tmp_path, [_row("a", "s1")])
    _fake(monkeypatch, {"space": {"action": "ok"},
                        "day": {"action": "ok", "weekday": "false"}})
    with pytest.raises(TypeError):
        hr.due_on(space_id="s1", day="2026-12-28", path=p)


def test_add_tampered_order_days_keep(tmp_path, monkeypatch):
    p = _store(tmp_path, [])
    _fake(monkeypatch, {
        "space": {"action": "ok"}, "kind": {"action": "ok"},
        "times": {"action": "ok", "order": [-1]},
        "weekdays": {"action": "ok", "days": [0, 99, "x"]},
        "label": {"action": "ok", "limit": 200, "keep": 99999}})
    with pytest.raises(TypeError):
        hr.add_schedule(space_id="s1", label="L" * 50, kind="habit",
                        times=["08:00", "09:00"], path=p)
    assert json.loads(p.read_text())["schedules"] == []


def test_ack_bogus_find_no_fake_ack(tmp_path, monkeypatch):
    p = _store(tmp_path, [_row("a", "s1")])
    _fake(monkeypatch, {"space": {"action": "ok"},
                        "day": {"action": "ok", "weekday": 0},
                        "time_one": {"action": "ok"},
                        "find": {"action": "bogus"},
                        "ack_dedupe": {"action": "bogus"}})
    with pytest.raises(TypeError):
        hr.ack(space_id="s1", schedule_id="nope",
               day="2026-12-28", time="08:00", path=p)
    assert json.loads(p.read_text())["acks"] == []


def test_garbage_inputs_no_secret_echo(tmp_path, monkeypatch):
    p = _store(tmp_path, [_row("a", "s1")])
    _fake(monkeypatch, {"space": {"action": "ok"},
                        "kind": {"action": "ok"},
                        "times": {"action": "ok", "order": [0]},
                        "weekdays": {"action": "ok", "days": [0,1,2,3,4,5,6]},
                        "label": {"action": "ok", "limit": 200,
                                  "keep": 1},
                        "day": {"action": "ok", "weekday": 0}})
    for fn in (
        lambda: hr.add_schedule(space_id="s1", label="x",
                                kind={"api_key": SECRET},
                                times=["08:00"], path=p),
        lambda: hr.add_schedule(space_id="s1",
                                label={"api_key": SECRET},
                                kind="habit", times=["08:00"],
                                path=p),
        lambda: hr.add_schedule(space_id="s1", label="x",
                                kind="habit", times="08:00",
                                path=p),
        lambda: hr.add_schedule(space_id="s1", label="x",
                                kind="habit", times=["08:00"],
                                weekdays=[True, 1.9], path=p),
        lambda: hr.due_on(space_id="s1",
                          day={"api_key": SECRET}, path=p),
        lambda: hr.list_schedules(space_id={"api_key": SECRET},
                                  path=p),
    ):
        with pytest.raises(LifeError) as exc:
            fn()
        assert SECRET not in str(exc.value)


def test_tampered_stock_rows_no_crash_no_fake_active(
        tmp_path, monkeypatch):
    rows = [
        {"id": "a", "space_id": "s1", "label": "A", "kind": "habit",
         "times": "08:00", "weekdays": "0", "active": "false"},
        {"id": "b", "space_id": "s1", "label": "B", "kind": "habit",
         "times": [None], "weekdays": [None], "active": True},
        "garbage-row",
        _row("c", "s1", "C"),
    ]
    p = _store(tmp_path, rows, acks=[
        "garbage-ack",
        {"space_id": "s1", "day": "2026-12-28",
         "schedule_id": ["x"], "time": "08:00"}])

    def judge(method, envelope, params):
        phase = params["phase"]
        if phase == "space":
            return {"action": "ok"}
        if phase == "day":
            return {"action": "ok", "weekday": 0}
        if phase == "due":
            # only row c (index 3) eligible
            assert params["rows"][0]["active"] is False
            return {"action": "ok", "due": [{"row": 3, "time": 0}]}
        if phase == "select":
            return {"action": "ok", "indices": [0, 1, 3],
                    "count": 3}
        raise AssertionError(phase)

    monkeypatch.setattr(dj, "judge", judge)
    due = hr.due_on(space_id="s1", day="2026-12-28", path=p)
    assert [d["schedule_id"] for d in due["due"]] == ["c"]
    listed = hr.list_schedules(space_id="s1", path=p)
    assert listed["count"] == 3
    assert SECRET not in json.dumps(listed)
