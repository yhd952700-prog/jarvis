"""episode-check guards: episodic residual shapes (direct construction,
trim, refinish, eviction indexes, mutated rows)."""
import math
from src.ai.memory.episodic import (
    Episode, EpisodeEvent, EpisodeOutcome, EpisodeSequence,
    EpisodicMemory, ReplayResult,
)

def test_direct_event_and_episode_garbage_cleaned():
    e = EpisodeEvent(id=["x"], timestamp="bad", event_type={"a": 1},
                     content=["c"], data={"token": "sek", "ok": 1},
                     duration_ms=float("nan"))
    assert e.id == "" and e.timestamp == 0.0 and e.event_type == ""
    assert e.content == "" and "token" not in e.data and e.duration_ms == 0.0
    ep = Episode(id=["x"], goal="g", start_time=100, end_time="bad",
                 events=["junk", e], context={" token ": "sek", "k": 1})
    assert ep.id == "" and ep.end_time is None and ep.events == [e]
    assert " token " not in ep.context and ep.duration_ms >= 0
    ep2 = Episode(id="e1", goal="g", start_time=200, end_time=100)
    assert ep2.duration_ms == 0.0

def test_direct_sequence_and_result_garbage_cleaned():
    s = EpisodeSequence(id=["x"], title={"t": 1}, episodes="abc",
                        description=["d"], created_at="bad", tags="tag")
    assert s.id == "" and s.title == "" and s.episodes == ["abc"]
    assert s.description == "" and s.created_at == 0.0 and s.tags == ["tag"]
    r = ReplayResult(episode_id=["x"], events_replayed=-5,
                     lessons_extracted="abc", insights=[1, "ok"],
                     replay_time_ms=float("nan"))
    assert r.episode_id == "" and r.events_replayed == 0
    assert r.lessons_extracted == ["abc"] and r.insights == ["ok"]
    assert r.replay_time_ms == 0.0

def test_event_trim_never_grows_past_cap():
    for mx in (1, 2, 3, 5):
        m = EpisodicMemory(max_events_per_episode=mx)
        ep = m.start_episode("goal x")
        for i in range(10):
            m.add_event(ep.id, "action", f"step {i}")
            assert len(ep.events) <= mx
        assert ep.events[-1].content == "step 9"

def test_refinish_moves_outcome_index_and_dedups_lessons():
    m = EpisodicMemory(); ep = m.start_episode("goal y")
    m.finish_episode(ep.id, EpisodeOutcome.SUCCESS, ["l1"])
    m.finish_episode(ep.id, EpisodeOutcome.FAILURE, ["l1", "l2"])
    assert m.get_by_outcome(EpisodeOutcome.SUCCESS) == []
    assert [e.id for e in m.get_by_outcome(EpisodeOutcome.FAILURE)] == [ep.id]
    assert ep.lessons == ["l1", "l2"]
    assert m.stats()["outcomes"] == {"failure": 1}

def test_eviction_cleans_indexes_and_stats():
    m = EpisodicMemory(max_episodes=2)
    for i in range(4):
        ep = m.start_episode(f"goal {i}", tags=["t"])
        m.finish_episode(ep.id, EpisodeOutcome.SUCCESS)
    assert m.episode_count == 2
    assert m.stats()["outcomes"] == {"success": 2}
    assert len(m._tag_index.get("t", [])) == 2
    assert all(len(v) <= 2 for v in m._goal_index.values())
    assert len(m._access_order) == 2

def test_mutated_rows_replay_and_batch_no_crash():
    m = EpisodicMemory(); ep = m.start_episode("goal z")
    ep.events = ["junk", EpisodeEvent(id="e", timestamp=1.0,
                                      event_type="action", content="c",
                                      duration_ms="5000")]
    r = m.replay(ep.id)
    assert r is not None and r.events_replayed == 1
    assert ep.events[0].duration_ms == 5000.0
    ep.start_time = "bad"
    assert len(m.replay_batch()) == 1
    assert math.isfinite(m.stats()["avg_importance"])
