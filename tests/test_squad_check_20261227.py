"""Squad task residual guards (squad-check 2026-12-27).

Squad tasks/subtasks/events (src/team/store.py): containers must
never crash sqlite binding or ride into storage/frontend, bogus
statuses/progress must not be stored, orphan subtasks/events must
not be created, garbage limits/ids are clean misses, and legacy
garbage rows are skipped/cleaned fail-closed (never rewritten).
Member faces were judged by member-check and are not redone here.
"""
import sqlite3

import pytest

SECRET = {"api_key": "SECRET123"}


def _store(tmp_path):
    from src.team.store import SquadTaskStore

    return SquadTaskStore(str(tmp_path / "t.db"))


def test_create_task_judged(tmp_path):
    store = _store(tmp_path)
    for title, owner in [(SECRET, "alice"), ("x", SECRET),
                         ("", "alice"), ("x", ""), ("x" * 100000, "alice"),
                         (123, "alice"), ("x", 123)]:
        with pytest.raises(ValueError) as exc:
            store.create_task(title, owner)
        assert "SECRET123" not in str(exc.value)
    assert store.list_tasks() == []
    task = store.create_task("  good  ", " alice ")
    assert task["title"] == "good" and task["created_by"] == "alice"
    assert task["status"] == "running" and task["subtasks"] == []


def test_add_subtask_judged_and_parent_required(tmp_path):
    store = _store(tmp_path)
    task = store.create_task("good", "alice")
    tid = task["task_id"]
    for args in [(SECRET, "research", "s"), (tid, SECRET, "s"),
                 (tid, "research", SECRET), (tid, "research", ""),
                 ("team-nope", "research", "orphan")]:
        with pytest.raises(ValueError) as exc:
            store.add_subtask(*args)
        assert "SECRET123" not in str(exc.value)
    with pytest.raises(ValueError):
        store.add_subtask(tid, "research", "s", status="bogus")
    with pytest.raises(ValueError):
        store.add_subtask(tid, "research", "s", status=SECRET)
    assert store.get_task(tid)["subtasks"] == []
    sub = store.add_subtask(tid, " research ", " real ")
    assert sub["kind"] == "research" and sub["status"] == "queued"
    assert sub["progress"] == 0


def test_update_subtask_and_task_status_judged(tmp_path):
    store = _store(tmp_path)
    task = store.create_task("good", "alice")
    sub = store.add_subtask(task["task_id"], "research", "real")
    sid = sub["subtask_id"]
    for fields in [{"progress": float("nan")}, {"progress": "50"},
                   {"progress": 9999}, {"progress": -1},
                   {"progress": True}, {"status": "bogus"},
                   {"status": SECRET}, {"detail": SECRET},
                   {"approval_id": SECRET}, {"run_id": SECRET}]:
        with pytest.raises(ValueError) as exc:
            store.update_subtask(sid, **fields)
        assert "SECRET123" not in str(exc.value)
    row = store.get_subtask(sid)
    assert row["status"] == "queued" and row["progress"] == 0
    store.update_subtask(sid, status="done", progress=100,
                         detail="ok", approval_id="ap-1", run_id=None)
    row = store.get_subtask(sid)
    assert row["status"] == "done" and row["progress"] == 100
    assert row["approval_id"] == "ap-1" and row["run_id"] is None
    # Garbage id is a clean no-op, never a sqlite crash.
    store.update_subtask(SECRET, status="done")
    with pytest.raises(ValueError):
        store.update_task_status(task["task_id"], "bogus")
    with pytest.raises(ValueError):
        store.update_task_status(task["task_id"], SECRET)
    store.update_task_status(SECRET, "done")
    assert store.get_task(task["task_id"])["status"] == "running"
    store.update_task_status(task["task_id"], "waiting_decision")
    assert store.get_task(task["task_id"])["status"] == "waiting_decision"


def test_reads_and_events_garbage_no_crash(tmp_path):
    store = _store(tmp_path)
    task = store.create_task("good", "alice")
    tid = task["task_id"]
    assert store.get_task(SECRET) is None
    assert store.get_subtask(SECRET) is None
    assert store.list_tasks(created_by=SECRET) == []
    assert len(store.list_tasks(limit="20")) == 1
    assert len(store.list_tasks(limit=-1)) == 1
    assert len(store.list_tasks(limit=float("nan"))) == 1
    with pytest.raises(ValueError):
        store.add_event(tid, SECRET, "m")
    with pytest.raises(ValueError):
        store.add_event(tid, "created", SECRET)
    with pytest.raises(ValueError):
        store.add_event("team-nope", "created", "orphan")
    store.add_event(tid, "created", "hello")
    events = store.list_events(tid, limit=float("nan"))
    assert [e["message"] for e in events] == ["hello"]
    assert store.list_events(SECRET) == []


def test_legacy_garbage_rows_skipped_or_cleaned(tmp_path):
    store = _store(tmp_path)
    task = store.create_task("good", "alice")
    tid = task["task_id"]
    sub = store.add_subtask(tid, "research", "real")
    conn = sqlite3.connect(str(tmp_path / "t.db"))
    conn.execute(
        "INSERT INTO team_tasks VALUES(?,?,?,?,?,?)",
        ("team-bad", "Bad", "weird", "alice", float("inf"), "garbage"))
    conn.execute(
        "INSERT INTO team_subtasks VALUES(?,?,?,?,?,?,?,?,?,?,?)",
        ("sub-bad", tid, "research", b"\x00blob", "weird", "many",
         456, 789, "x", float("inf"), -5))
    conn.execute(
        "UPDATE team_subtasks SET progress=?, detail=?, approval_id=?,"
        " created_at=? WHERE subtask_id=?",
        ("many", b"\x00blob", b"\x00blob", float("inf"), sub["subtask_id"]))
    conn.execute(
        "INSERT INTO team_events VALUES(?,?,?,?,?)",
        ("ev-bad", tid, 123, 456, float("inf")))
    conn.commit()
    conn.close()
    assert store.get_task("team-bad") is None
    tasks = store.list_tasks()
    assert [t["task_id"] for t in tasks] == [tid]
    subs = tasks[0]["subtasks"]
    assert [s["subtask_id"] for s in subs] == [sub["subtask_id"]]
    assert subs[0]["progress"] == 0 and subs[0]["detail"] == ""
    assert subs[0]["approval_id"] is None
    assert subs[0]["created_at"] == 0.0
    events = store.list_events(tid)
    assert len(events) == 1 and events[0]["created_at"] == 0.0
    assert "SECRET123" not in repr(tasks)
