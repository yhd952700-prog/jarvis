"""Dual-engine 295th batch A: life health remind
judgement sole authority is the TS core
(health.remind)."""
import pytest

from src.life import health_remind as hr
from src.life._common import LifeError


def _path(tmp_path):
    return tmp_path / "remind.json"


def test_add_validation_and_normalisation(tmp_path):
    p = _path(tmp_path)
    with pytest.raises(LifeError):
        hr.add_schedule(space_id=" ", label="x", kind="habit",
                        times=["08:00"], path=p)
    with pytest.raises(LifeError):
        hr.add_schedule(space_id="sp", label="x", kind="diagnosis",
                        times=["08:00"], path=p)
    with pytest.raises(LifeError):
        hr.add_schedule(space_id="sp", label="x", kind="habit",
                        times=[], path=p)
    with pytest.raises(LifeError):
        hr.add_schedule(space_id="sp", label="x", kind="habit",
                        times=["24:00"], path=p)
    with pytest.raises(LifeError):
        hr.add_schedule(space_id="sp", label="x", kind="habit",
                        times=["8:00"], path=p)
    with pytest.raises(LifeError):
        hr.add_schedule(space_id="sp", label="x", kind="habit",
                        times=["08:60"], path=p)
    with pytest.raises(LifeError):
        hr.add_schedule(space_id="sp", label="x", kind="habit",
                        times=["08:00"], weekdays=[7], path=p)
    with pytest.raises(LifeError):
        hr.add_schedule(space_id="sp", label="  ", kind="habit",
                        times=["08:00"], path=p)
    row = hr.add_schedule(
        space_id=" sp ", label="  vitamins  ", kind="medication",
        times=["20:00", "08:00", "20:00"], weekdays=[4, 0, 4, 2],
        path=p)
    assert row["space_id"] == "sp"
    assert row["label"] == "vitamins"
    assert row["times"] == ["08:00", "20:00"]
    assert row["weekdays"] == [0, 2, 4]
    assert row["active"] is True
    long_row = hr.add_schedule(
        space_id="sp", label="y" * 250, kind="habit",
        times=["09:00"], path=p)
    assert len(long_row["label"]) == 200
    assert long_row["weekdays"] == [0, 1, 2, 3, 4, 5, 6]


def test_due_ack_and_isolation(tmp_path):
    p = _path(tmp_path)
    # 2026-12-21 is a Monday (weekday 0).
    a = hr.add_schedule(space_id="sp", label="a", kind="habit",
                        times=["09:00", "07:30"], weekdays=[0], path=p)
    hr.add_schedule(space_id="sp", label="b", kind="checkup",
                    times=["08:00"], weekdays=[1], path=p)
    hr.add_schedule(space_id="other", label="c", kind="habit",
                    times=["06:00"], weekdays=[0], path=p)
    out = hr.due_on(space_id="sp", day="2026-12-21", path=p)
    assert [d["time"] for d in out["due"]] == ["07:30", "09:00"]
    assert out["bot_readable"] is False
    assert out["sent_externally"] is False
    ack = hr.ack(space_id="sp", schedule_id=a["id"],
                 day="2026-12-21", time="07:30", path=p)
    assert ack["time"] == "07:30"
    # Duplicate ack is a no-op returning the same row.
    again = hr.ack(space_id="sp", schedule_id=a["id"],
                   day="2026-12-21", time="07:30", path=p)
    assert again == ack
    out = hr.due_on(space_id="sp", day="2026-12-21", path=p)
    assert [d["time"] for d in out["due"]] == ["09:00"]
    with pytest.raises(LifeError):
        hr.ack(space_id="other", schedule_id=a["id"],
               day="2026-12-21", time="09:00", path=p)
    with pytest.raises(LifeError):
        hr.ack(space_id="sp", schedule_id=a["id"],
               day="2026-13-01", time="09:00", path=p)
    with pytest.raises(LifeError):
        hr.ack(space_id="sp", schedule_id=a["id"],
               day="2026-12-21", time="9:00", path=p)
    with pytest.raises(LifeError):
        hr.due_on(space_id="sp", day="not-a-day", path=p)


def test_list_and_delete_all(tmp_path):
    p = _path(tmp_path)
    hr.add_schedule(space_id="sp", label="a", kind="habit",
                    times=["08:00"], path=p)
    hr.add_schedule(space_id="other", label="b", kind="habit",
                    times=["08:00"], path=p)
    out = hr.list_schedules(space_id="sp", path=p)
    assert out["count"] == 1
    assert out["schedules"][0]["label"] == "a"
    assert hr.delete_all(space_id="sp", path=p) == 1
    assert hr.list_schedules(space_id="sp", path=p)["count"] == 0
    assert hr.list_schedules(space_id="other", path=p)["count"] == 1
    with pytest.raises(LifeError):
        hr.list_schedules(space_id="", path=p)


def test_contract_space_claim_mismatch_refused():
    from src.dual_engine import life_health_remind_judgement as c

    with pytest.raises(c.HealthRemindRefusalError):
        c.judge("health_remind", "sp", {
            "phase": "space", "space_kind": "ok",
            "health_remind_space_id": "other"})
