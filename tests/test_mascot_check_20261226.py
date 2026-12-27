"""Mascot check 2026-12-26 (docs/MASCOT-CHECK-20261226.md)."""
from __future__ import annotations

import os
import sqlite3

import pytest

os.environ.setdefault("JARVIS_AVATAR_STATE_PERSIST", "0")

from src.avatar_state.engine import (  # noqa: E402
    AvatarState, AvatarStateEngine, AvatarEvent)
from src.avatar_state.persistence import AvatarStateStore  # noqa: E402
from src.common.mascot_value import (  # noqa: E402
    collaborators_or_empty,
    detail_text,
    epoch_or_none,
    mascot_id_or_none,
    payload_or_none,
    seq_or_none,
)
from src.workbench.store import (  # noqa: E402
    WorkbenchStore, _assigned_avatar_id)


def test_mascot_value_authority():
    assert mascot_id_or_none(" bot-1 ") == "bot-1"
    for bad in ("", "a\nb", "x" * 201, ["bot-1"], True, 123, None):
        assert mascot_id_or_none(bad) is None, bad
    assert epoch_or_none(1000) == 1000.0
    for bad in (True, "1000", float("inf"), float("nan"), -1, 1e30):
        assert epoch_or_none(bad) is None, bad
    assert seq_or_none(0) == 0
    for bad in (True, -1, 10**30, "1", 1.5):
        assert seq_or_none(bad) is None, bad
    assert detail_text("hi") == "hi"
    assert detail_text(["hi"]) == ""
    assert len(detail_text("x" * 5000)) == 2000
    assert collaborators_or_empty("alice") == ["alice"]
    assert collaborators_or_empty([["x"], "alice", "alice", "b\nc"]) == ["alice"]
    assert payload_or_none({"prompt": "hi"}) == {"prompt": "hi"}
    assert payload_or_none([("prompt", "hi")]) is None
    assert payload_or_none({"prompt": {"a", "b"}}) is None
    assert payload_or_none({"prompt": float("inf")}) is None


def test_member_named_jarvis_never_master_avatar(tmp_path):
    member = {"id": "bot-m", "name": "贾维斯",
              "advanced_config": {"identity": {"collaboration_role": "member"}}}
    assert _assigned_avatar_id(member) != "jarvis-family-00"
    chief = {"id": "bot-c", "name": "贾维斯",
             "advanced_config": {"identity": {"collaboration_role": "chief"}}}
    assert _assigned_avatar_id(chief) == "jarvis-family-00"
    prebuilt = {"id": "jarvis-bot-old", "name": "贾维斯", "advanced_config": {}}
    assert _assigned_avatar_id(prebuilt) == "jarvis-family-00"

    store = WorkbenchStore(str(tmp_path / "workbench.db"))
    bot = store.create_bot("alice", {
        "name": "贾维斯",
        "advanced_config": {"identity": {"collaboration_role": "member"}},
    })
    assert bot["avatar_id"] != "jarvis-family-00"
    # 存量成员持有 00: 读面迁移换回家族款, 不冒充本体。
    conn = sqlite3.connect(str(tmp_path / "workbench.db"))
    conn.execute("UPDATE bots SET avatar_id='jarvis-family-00' WHERE id=?",
                 (bot["id"],))
    conn.commit()
    conn.close()
    got = store.get_bot(["alice"], bot["id"])
    assert got["avatar_id"] != "jarvis-family-00"
    assert got["avatar_id"].startswith("jarvis-family-")


def test_event_shapes_judged():
    for kwargs in (
        {"timestamp": float("inf")}, {"timestamp": True},
        {"timestamp": "123"}, {"seq": 10**30},
        {"agent_id": "a\nb"}, {"agent_id": "x" * 201},
        {"type": "x" * 201}, {"task_id": "t\n1"},
        {"payload": [("prompt", "hi")]},
        {"payload": {"prompt": {"a", "b"}}},
    ):
        base = {"agent_id": "bot-1", "type": "msg.sent"}
        base.update(kwargs)
        with pytest.raises(ValueError):
            AvatarEvent(**base)
    engine = AvatarStateEngine(clock=lambda: 1000.0)
    snap = engine.emit(
        "bot-1", "user_input.required", task_id="t1",
        payload={"prompt": ["secret"], "question": "real?"}).snapshot
    assert snap.detail["prompt"] == "real?"
    snap = engine.emit(
        "bot-2", "user_input.required",
        payload={"prompt": "x" * 5000}).snapshot
    assert len(snap.detail["prompt"]) == 2000
    snap = engine.emit(
        "bot-3", "collaboration.started",
        payload={"collaborators": [["x"], "alice", "alice"],
                 "step": ["y"]}).snapshot
    assert snap.activity["collaborators"] == ["alice"]
    assert snap.activity["step"] == ""
    with pytest.raises((TypeError, ValueError)):
        engine.snapshot(["x"])
    with pytest.raises((TypeError, ValueError)):
        engine.tick("garbage")


def test_import_state_bad_rows_skip_not_crash():
    engine = AvatarStateEngine(clock=lambda: 1000.0)
    engine.import_state({
        "next_seq": "garbage",
        "seen_event_ids": "abc",
        "agents": {
            "bot-good": {
                "last_seq": 3, "updated_at": float("inf"),
                "scopes": [
                    {"task_id": None, "state": "blocked",
                     "detail": {"reason": ["x"], "waiting_on": "材料"}},
                    {"task_id": "t-bad", "state": "garbage"},
                    {"task_id": "t-done", "state": "completed",
                     "completed_deadline": "soon"},
                ],
                "tasks": [
                    {"task_id": "t1", "status": "blocked",
                     "detail": {"reason": "缺材料"}},
                    {"task_id": "t2", "status": "garbage"},
                ],
            },
            "bot-bad": [],
            123: {"scopes": []},
        },
    })
    snap = engine.snapshot("bot-good")
    assert snap.state is AvatarState.BLOCKED
    assert snap.detail["reason"] == ""
    assert snap.detail["waiting_on"] == "材料"
    assert snap.updated_at is None
    assert set(snap.task_states) == {"t1"}
    assert engine._next_seq >= 1
    assert engine._seen_event_ids == {}
    # 坏截止不崩 tick
    engine.tick(2000.0)


def test_persistence_bad_rows_skip_not_crash(tmp_path):
    path = str(tmp_path / "avatar.db")
    store = AvatarStateStore(path, clock=lambda: 1000.0)
    rows = [
        ("11111111-1111-4111-8111-111111111111", 1, "bot-1", "msg.sent",
         None, None, None, 900.0, "{}", 1, "applied"),
        ("22222222-2222-4222-8222-222222222222", 2, "bot-1", "plan.done",
         None, None, None, 901.0, "{bad", 1, "applied"),
        ("33333333-3333-4333-8333-333333333333", 3, "", "msg.sent",
         None, None, None, 902.0, "{}", 1, "applied"),
        ("44444444-4444-4444-8444-444444444444", 4, "bot-1", "task.done",
         None, None, None, float("inf"), "{}", 1, "applied"),
    ]
    for row in rows:
        store._conn.execute(
            "INSERT INTO events(event_id,seq,agent_id,type,task_id,"
            "session_id,run_id,timestamp,payload,applied,reason,recorded_at)"
            " VALUES(?,?,?,?,?,?,?,?,?,?,?,1000)", row)
    store._conn.execute(
        "INSERT INTO meta(key,value) VALUES('next_seq','garbage')")
    store._conn.commit()
    engine = AvatarStateEngine(clock=lambda: 1000.0)
    info = store.restore_into(engine)
    assert info["journal_rows_seen"] == 4
    assert info["journal_rows_replayed"] == 1
    assert info["journal_rows_skipped"] == 3
    store.close()

    # 损坏快照不拖垮恢复: 跳过快照, 日志照常重放。
    store = AvatarStateStore(path, clock=lambda: 1000.0)
    store._conn.execute(
        "INSERT INTO snapshot(id,state,max_seq,created_at)"
        " VALUES(1,'{bad','garbage',1000)")
    store._conn.commit()
    engine = AvatarStateEngine(clock=lambda: 1000.0)
    info = store.restore_into(engine)
    assert info["journal_rows_replayed"] == 1
    store.close()


def test_api_employee_item_member_master_and_name():
    from src.api.avatar_state_api import _employee_item

    item = _employee_item({
        "id": "bot-m", "name": ["x"], "avatar_id": "jarvis-family-00",
        "advanced_config": {"identity": {"collaboration_role": "member"}},
    })
    assert item["avatar_id"] != "jarvis-family-00"
    assert item["name"] == ""
    chief = _employee_item({
        "id": "bot-c", "name": "贾维斯", "avatar_id": "jarvis-family-00",
        "advanced_config": {"identity": {"collaboration_role": "chief"}},
    })
    assert chief["avatar_id"] == "jarvis-family-00"
    assert chief["name"] == "贾维斯"
