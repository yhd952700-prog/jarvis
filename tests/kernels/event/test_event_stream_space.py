"""Upstream-ported stream core + Space/approval layer (backend-five shard B).

Port source: OpenMausBot a6a2b8b server/host/event-stream-cursor.ts +
server/sse-fanout.ts + server/harness/bus.ts (Apache-2.0, enterprise/ excluded).
Cursor/heartbeat cases mirror upstream event-stream-cursor.test.ts.
"""
import pytest

from src.kernels.event import (
    Event, EventBus, stream_cursor_seq, stream_heartbeat_ms,
)


def test_cursor_upstream_equivalence():
    assert stream_cursor_seq("abc12345", "abc12345:42") == 42
    assert stream_cursor_seq("abc12345", ["abc12345:0", "abc12345:9"]) == 0
    for raw in (None, "", "other000:42", "abc12345", "abc12345:-1",
                "abc12345:1.5", "abc12345:x", "abc12345:9007199254740993"):
        assert stream_cursor_seq("abc12345", raw) is None, raw


def test_heartbeat_upstream_equivalence():
    assert stream_heartbeat_ms("250") == 250
    assert stream_heartbeat_ms("1") == 1
    assert stream_heartbeat_ms("2147483647") == 2147483647
    assert stream_heartbeat_ms("250.9") == 250
    for raw in (None, "", "0", "-5", "soon", "Infinity", "0.5",
                "2147483648", "31536000000", "1e100"):
        assert stream_heartbeat_ms(raw) == 15000, raw


def test_seq_cursor_and_replay():
    bus = EventBus()
    bus.publish(Event(type="a", source="s"))
    bus.publish(Event(type="b", source="s"))
    hist = bus.get_event_history(limit=10)
    assert [e.seq for e in hist] == [1, 2]
    assert hist[0].cursor == f"{bus.stream_id}:1"
    assert [e.type for e in bus.replay_since(hist[0].cursor)] == ["b"]
    # foreign/malformed cursor -> resync from retained start, never crash
    assert [e.type for e in bus.replay_since("other:1")] == ["a", "b"]
    assert bus.replay_since(hist[1].cursor) == []


def test_attribution_extracted_from_payload():
    bus = EventBus()
    bus.publish(Event(type="task.done", source="s", data={
        "company_id": "c1", "space_id": "sp1", "agent_id": "ag1",
        "task_id": "t1"}))
    e = bus.get_event_history(limit=1)[0]
    assert (e.company_id, e.space_id, e.agent_id, e.task_id) == \
        ("c1", "sp1", "ag1", "t1")


def test_space_bound_subscription_fail_closed():
    bus = EventBus()
    got = []
    bus.subscribe("*", got.append, space_id="sp1", company_id="c1")
    bus.publish(Event(type="x", source="s", data={"space_id": "sp2", "company_id": "c1"}))
    bus.publish(Event(type="x", source="s", data={}))  # unattributed
    bus.publish(Event(type="x", source="s", data={"space_id": "sp1", "company_id": "c2"}))
    bus.publish(Event(type="x", source="s", data={"space_id": "sp1", "company_id": "c1"}))
    assert len(got) == 1


def test_approval_events_not_delivered_without_authority():
    bus = EventBus()
    plain, auth = [], []
    bus.subscribe("*", plain.append, space_id="sp1")
    bus.subscribe("*", auth.append, space_id="sp1", approval_authority=True)
    bus.publish(Event(type="approval.granted", source="s",
                      data={"space_id": "sp1"}))
    bus.publish(Event(type="task.done", source="s", data={"space_id": "sp1"}))
    assert [e.type for e in plain] == ["task.done"]
    assert [e.type for e in auth] == ["approval.granted", "task.done"]


def test_bounded_history_evict_stats():
    bus = EventBus(max_history=3)
    for i in range(5):
        bus.publish(Event(type=f"e{i}", source="s"))
    assert [e.type for e in bus.get_event_history(limit=10)] == ["e2", "e3", "e4"]
    assert bus.stats()["evicted_total"] == 2
    assert bus.stats()["stream_id"] == bus.stream_id


def test_gateway_stream_space_bound_replay_and_auth(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path / "ws"))
    monkeypatch.setenv("AUDIT_DB_PATH", str(tmp_path / "audit.db"))
    monkeypatch.setenv("JARVIS_EVENT_STREAM_HEARTBEAT_MS", "50")
    from fastapi.testclient import TestClient
    from src.gateway.main import get_app
    from src.kernels.event import publish_event
    from src.security import get_jwt_handler
    import uuid
    marker = uuid.uuid4().hex[:8]
    publish_event(type=f"probe.{marker}.mine", source="t",
                  data={"space_id": "spA"})
    publish_event(type=f"probe.{marker}.other", source="t",
                  data={"space_id": "spB"})
    publish_event(type="approval.granted", source="t",
                  data={"space_id": "spA", "marker": marker})
    token, _ = get_jwt_handler().create_token(
        subject="test-human", metadata={"kind": "human", "scope": "L0"})
    h = {"Authorization": f"Bearer {token}"}
    with TestClient(get_app()) as c:
        assert c.get("/v1/events/stream").status_code == 401
        with c.stream("GET", "/v1/events/stream?space_id=spA",
                      headers=h) as r:
            assert r.status_code == 200
            lines = []
            for line in r.iter_lines():
                lines.append(line)
                if any(f"probe.{marker}.mine" in x for x in lines) and \
                        any("approval.granted" in x for x in lines):
                    break
                if len(lines) > 400:
                    break
    blob = "\n".join(lines)
    assert f"probe.{marker}.mine" in blob
    assert f"probe.{marker}.other" not in blob
    assert "id: " in blob and '"space_id": "spA"' in blob
