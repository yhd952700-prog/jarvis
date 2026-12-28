"""mascot-check-b 2026-12-27 guard: residual mascot surfaces.

Variation-selector identity splitting, duplicate normalized keys,
unbounded seen ids, presentation verdict fabrication, import_state
duplicate/unbounded/next_seq inconsistency, persistence snapshot
duplicate-key JSON + max_seq hiding the journal, non-canonical
record rows.
"""
import json
import os
import sqlite3

import pytest

import src.avatar_state.engine as eng
import src.avatar_state.persistence as per
from src.avatar_state import presentation as pres
from src.avatar_state.engine import (
    ApplyReason, AvatarApplyResult, AvatarEvent, AvatarState,
    AvatarStateEngine)
from src.avatar_state.persistence import AvatarStateStore
from src.common.mascot_value import (
    detail_or_empty, detail_text, mascot_id_or_none, payload_or_none,
    presentation_verdict_or_none, seen_ids_or_empty)


@pytest.fixture(autouse=True)
def _duration(monkeypatch):
    judge = lambda v, low=0.0: (  # noqa: E731
        float(v) if isinstance(v, (int, float))
        and not isinstance(v, bool) and v >= low else None)
    monkeypatch.setattr(eng, "bounded_duration", judge)
    monkeypatch.setattr(per, "bounded_duration", judge)


def test_variation_selectors_never_split_identity():
    for suffix in (chr(0xfe00), chr(0xfe01), chr(0xe0100), chr(0xe01ef)):
        assert mascot_id_or_none("alice" + suffix) is None
        assert detail_text("hi" + suffix + "there") == ""
    assert mascot_id_or_none("alice") == "alice"
    assert detail_text("正常文本") == "正常文本"


def test_duplicate_normalized_keys_never_overwrite():
    assert payload_or_none({"a ": 1, "a": 2}) is None
    assert payload_or_none({"outer": {"a": 1, "a ": 2}}) is None
    assert payload_or_none({"a": 1, "b": 2}) == {"a": 1, "b": 2}
    assert detail_or_empty({"prompt ": "first", "prompt": "second"}) == {
        "prompt": "first"}


def test_seen_ids_bounded():
    assert len(seen_ids_or_empty(
        [f"id{i}" for i in range(50000)])) <= 10000


def _verdict(state="idle", **kw):
    v = {"state": state, "badge": {"icon": "dot", "tone": "neutral"},
         "animation_class": "mascot-anim-idle",
         "reduced_motion_class": "mascot-static",
         "static_badge": "待命", "activity_badge": None,
         "detail_keys": []}
    v.update(kw)
    return v


_ACTIVITY = {"activity": "collaborating", "label_zh": "协作中",
             "icon": "people", "tone": "active",
             "animation_class": "mascot-anim-collaborating",
             "reduced_motion_class": "mascot-static",
             "static_badge": "协作中"}


def test_presentation_verdict_reconciles_with_facts(monkeypatch):
    # detail fields surface only in their own state
    assert presentation_verdict_or_none(
        _verdict(detail_keys=["waiting_prompt"]), "idle") is None
    assert presentation_verdict_or_none(
        _verdict(detail_keys=["blocked_reason"]), "idle") is None
    # activity badge only when actually collaborating
    assert presentation_verdict_or_none(
        _verdict(activity_badge=dict(_ACTIVITY)), "idle") is None
    assert presentation_verdict_or_none(
        _verdict(), "idle", collaborating=True) is None
    ok = presentation_verdict_or_none(
        _verdict(activity_badge=dict(_ACTIVITY)), "idle",
        collaborating=True)
    assert ok is not None and ok["activity_badge"]["icon"] == "people"
    # no extra keys, no padded static badge, no fabricated classes
    assert presentation_verdict_or_none(
        _verdict(extra="x"), "idle") is None
    assert presentation_verdict_or_none(
        _verdict(static_badge=" 待命 "), "idle") is None
    assert presentation_verdict_or_none(
        _verdict(animation_class="evil-class"), "idle") is None
    assert presentation_verdict_or_none(
        _verdict(reduced_motion_class="evil"), "idle") is None
    assert presentation_verdict_or_none(_verdict(), "idle") is not None
    # adapter passes the collaborating fact through
    monkeypatch.setattr(
        pres, "_present_batch",
        lambda items: [_verdict(activity_badge=dict(_ACTIVITY))])
    with pytest.raises(ValueError):
        pres.presentation_for("jarvis-family-01", AvatarState.IDLE)
    out = pres.presentation_for(
        "jarvis-family-01", AvatarState.IDLE,
        activity={"type": "collaborating"})
    assert out["activity_badge"]["icon"] == "people"


def test_import_duplicates_first_wins_and_next_seq_floor():
    engine = AvatarStateEngine(clock=lambda: 1000.0)
    engine.import_state({
        "next_seq": 1, "seen_event_ids": [],
        "agents": {
            " alice ": {"last_seq": 999, "scopes": [
                {"task_id": None, "state": "blocked",
                 "detail": {"reason": "r", "seq": 12345}},
                {"task_id": None, "state": "idle"}], "tasks": []},
            "alice": {"last_seq": 5, "scopes": [
                {"task_id": None, "state": "working"}], "tasks": []}}})
    snap = engine.snapshot("alice")
    assert snap.state is AvatarState.BLOCKED
    assert snap.last_seq == 999
    # fabricated detail seq beyond the high-water mark never rides
    assert snap.blocked_tasks[0]["seq"] is None
    result = engine.emit(agent_id="bob", type="task.started")
    assert result.event.seq > 999


def test_import_evil_containers_and_unbounded_rows():
    class EvilMap(dict):
        def get(self, k, d=None):
            return {"agents": {}} if k == "agents" else d

        def items(self):
            raise RuntimeError("SECRET")

    class EvilList(list):
        def __iter__(self):
            return iter([{"task_id": None, "state": "blocked"}])

    engine = AvatarStateEngine(clock=lambda: 1000.0)
    engine.import_state(EvilMap())
    assert engine.snapshot_all() == {}
    engine.import_state({"agents": {"alice": {
        "scopes": EvilList(), "tasks": []}}})
    assert engine.snapshot("alice").state is AvatarState.IDLE
    big = {"agents": {
        f"a{i}": {"scopes": [
            {"task_id": f"t{j}", "state": "idle"} for j in range(50)],
            "tasks": []} for i in range(30000)}}
    engine.import_state(big)
    assert len(engine.snapshot_all()) <= 20000


def test_snapshot_tamper_never_hides_journal(tmp_path):
    db = str(tmp_path / "a.db")
    store = AvatarStateStore(db)
    engine = AvatarStateEngine(clock=lambda: 1000.0)
    store.attach(engine)
    engine.emit(agent_id="alice", type="dependency.blocked",
                task_id="t1", payload={"reason": "waiting"})
    assert engine.snapshot("alice").state is AvatarState.BLOCKED
    store.close()
    conn = sqlite3.connect(db)
    conn.execute(
        "INSERT INTO snapshot(id,state,max_seq,created_at)"
        " VALUES(1,?,999999,1000) ON CONFLICT(id) DO UPDATE SET"
        " state=excluded.state,max_seq=excluded.max_seq",
        ('{"agents":{"alice":{"last_seq":1,"scopes":'
         '[{"task_id":null,"state":"blocked"}]}},'
         '"agents":{},"next_seq":2}',))
    conn.commit()
    conn.close()
    store2 = AvatarStateStore(db)
    engine2 = AvatarStateEngine(clock=lambda: 1000.0)
    store2.attach(engine2)
    assert engine2.snapshot("alice").state is AvatarState.BLOCKED
    store2.close()


def test_record_writes_canonical_ids(tmp_path):
    db = str(tmp_path / "a.db")
    store = AvatarStateStore(db)
    engine = AvatarStateEngine(clock=lambda: 1000.0)
    store.attach(engine)
    event = AvatarEvent(agent_id="alice", type="task.started")
    object.__setattr__(event, "agent_id", " alice ")
    object.__setattr__(event, "type", " task.started ")
    result = AvatarApplyResult(
        True, ApplyReason.APPLIED, event, engine.snapshot("alice"))
    store.record(event, result)
    conn = sqlite3.connect(db)
    rows = conn.execute("SELECT agent_id, type FROM events").fetchall()
    conn.close()
    store.close()
    assert rows == [("alice", "task.started")]
    assert os.path.exists(db)
    assert json.dumps(rows)
