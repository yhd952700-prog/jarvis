"""memory-check b guards: episodic/meta shape sole authority."""
import math
import pytest
from src.ai.memory.episodic import Episode, EpisodicMemory, EpisodeOutcome
from src.ai.memory.meta_memory import MetaMemory, MemoryConfidence

def test_ctor_and_start_garbage():
    m = EpisodicMemory(max_episodes="x", max_events_per_episode=0, replay_importance_threshold=float("nan"))
    assert m.max_episodes >= 1 and m.max_events_per_episode >= 1
    assert math.isfinite(m.replay_importance_threshold)
    with pytest.raises(ValueError):
        m.start_episode(["goal"])
    with pytest.raises(ValueError):
        m.start_episode("  ")
    ep = m.start_episode("fix login", tags="abc", context={"token": "s", "k": 1})
    assert ep.tags == ["abc"] and "token" not in ep.context

def test_finish_outcome_lessons_importance():
    m = EpisodicMemory(); ep = m.start_episode("fix login")
    with pytest.raises(ValueError):
        m.finish_episode(ep.id, "banana")
    m.finish_episode(ep.id, "success", lessons="oops", importance="false")
    assert ep.outcome is EpisodeOutcome.SUCCESS and ep.lessons == ["oops"]
    assert 0 <= ep.importance <= 1

def test_reads_garbage_no_crash():
    m = EpisodicMemory(); ep = m.start_episode("fix login")
    assert m.get_episode(["x"]) is None
    assert m.find_similar(["x"]) == []
    assert m.find_similar("fix", limit=-1) == []
    assert m.get_by_outcome("banana") == []
    assert m.replay(["x"]) is None
    r = m.replay(ep.id, extract_lessons="false")
    assert r.lessons_extracted == []

def test_stats_dirty_rows_clean():
    m = EpisodicMemory()
    m._episodes["e"] = Episode(id="e", goal="g", start_time=float("nan"), importance=float("nan"), replay_count="x", lessons=[["bad"], "ok"])
    s = m.stats(); assert math.isfinite(s["avg_importance"]) and s["total_replays"] == 0
    assert m.get_all_lessons(limit="x") == [("ok", 0.5)] or m.get_all_lessons() == [("ok", 0.5)]

def test_meta_belief_gap_garbage():
    m = MetaMemory()
    with pytest.raises(ValueError):
        m.add_belief(["x"])
    b = m.add_belief("sky blue", confidence="high", sources="doc", related_topics="sky")
    assert b.confidence is MemoryConfidence.HIGH and b.sources == ["doc"]
    with pytest.raises(ValueError):
        m.add_belief("y", confidence="banana")
    assert m.get_beliefs_about(["sky"]) == []
    assert m.knows_enough_about("sky", threshold="false") is False
    g = m.add_gap("topic", gap_type="banana", importance=float("nan"), urgency="x")
    assert math.isfinite(g.priority_score)
    assert m.top_gaps(limit=-1) == []
    assert m.close_gap(["x"]) is False

def test_meta_false_flags_not_counted():
    m = MetaMemory()
    m.record_recall_attempt("false"); m.record_judgment(1)
    assert m.recall_accuracy == 0.0 and m.metacognitive_accuracy == 0.5
    m.record_recall_attempt(True); assert m.recall_accuracy == 1.0
