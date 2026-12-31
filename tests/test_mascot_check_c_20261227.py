"""mascot-check-c guards: future epochs, seq exhaustion, canonical
identity, exact event_id, persist shadow segments, verdict canon."""
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import src.dual_engine.duration_value_judgement as _dur  # noqa: E402
_dur.default_client = lambda: _dur.resident_test_client()

from src.avatar_state.engine import (  # noqa: E402
    ApplyReason, AvatarEvent, AvatarState, AvatarStateEngine)
from src.common import mascot_value as m  # noqa: E402

NOW = 1700000000.0
MAX_SEQ = 2**63 - 1


def _engine():
    return AvatarStateEngine(clock=lambda: NOW)


def test_future_event_rejected_not_pinned():
    e = _engine()
    r = e.apply(AvatarEvent(agent_id="a", type="task.done",
                            timestamp=253402300799.0))
    assert not r.applied and r.reason is ApplyReason.EXPIRED
    assert e.snapshot("a").state is AvatarState.IDLE
    # within clock-skew tolerance still applies
    r2 = e.apply(AvatarEvent(agent_id="a", type="msg.sent",
                             timestamp=NOW + 60))
    assert r2.applied


def test_import_future_or_missing_deadline_expires():
    for deadline in (253402300799.0, None, "garbage"):
        e = _engine()
        e.import_state({
            "version": 2, "next_seq": 5, "seen_event_ids": [],
            "agents": {"a": {
                "last_seq": 4, "last_event_id": None,
                "updated_at": 253402300799.0,
                "scopes": [{"task_id": None, "state": "completed",
                            "completed_deadline": deadline,
                            "detail": {}, "activity": None}],
                "tasks": []}}})
        assert e.snapshot("a").state is AvatarState.IDLE
        assert e.snapshot("a").updated_at in (None, NOW)


def test_seq_exhaustion_sentinel_no_crash_no_reuse():
    assert m.seq_or_none(MAX_SEQ) is None
    assert m.seq_or_none(MAX_SEQ - 1) == MAX_SEQ - 1
    assert m.next_seq_or_none(MAX_SEQ) == MAX_SEQ
    assert m.meta_seq_or_none(str(MAX_SEQ)) == MAX_SEQ
    e = _engine()
    e.import_state({"version": 2, "next_seq": MAX_SEQ,
                    "seen_event_ids": [], "agents": {}})
    assert e.export_state()["next_seq"] == MAX_SEQ
    try:
        e.emit(agent_id="a", type="msg.sent")
        raise AssertionError("emit past exhaustion must fail closed")
    except ValueError as exc:
        assert "exhausted" in str(exc)


def test_emit_canonical_identity_and_exact_event_id():
    e = _engine()
    r = e.emit(agent_id="cafe\u0301", employee_id="caf\u00e9",
               type="msg.sent")
    assert r.applied and r.event.agent_id == "caf\u00e9"
    r = e.emit(agent_id="a\u00a0b", employee_id="a b",
               type="msg.sent")
    assert r.applied and r.event.agent_id == "a b"

    class Evil(str):
        def __eq__(self, other):
            raise RuntimeError("secret-eq-boom")
        __hash__ = str.__hash__

    try:
        AvatarEvent(agent_id="a", type="msg.sent",
                    event_id=Evil(str(uuid.uuid4())))
        raise AssertionError("evil event_id must be refused")
    except ValueError:
        pass


def test_persist_shadow_segment_and_verdict_canonical():
    assert m.persist_path_or_none("/tmp/a\u00a0b/state.db") is None
    assert m.persist_path_or_none("/tmp/a b/state.db") is not None
    verdict = {
        "state": "idle", "badge": {"icon": "dot", "tone": "neutral"},
        "animation_class": "mascot-anim-idle",
        "reduced_motion_class": "mascot-static",
        "static_badge": "cafe\u0301\u00a0x",
        "activity_badge": None, "detail_keys": []}
    assert m.presentation_verdict_or_none(verdict, "idle") is None
    verdict["static_badge"] = "待命"
    assert m.presentation_verdict_or_none(verdict, "idle") is not None
