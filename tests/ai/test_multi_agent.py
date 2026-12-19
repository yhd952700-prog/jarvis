"""Tests for the enhanced multi-agent collaboration system."""
from __future__ import annotations

from src.ai.blackboard import (
    Blackboard,
    EntryType,
    ConfidenceLevel,
)


# =====================================================================
# Blackboard Tests
# =====================================================================

class TestBlackboard:
    """Test the blackboard system."""

    def test_post_entry(self):
        board = Blackboard("test")
        entry = board.post(
            author="agent_1",
            topic="test_topic",
            content="Hello world",
            entry_type=EntryType.FACT,
            confidence=ConfidenceLevel.HIGH,
        )

        assert entry.id.startswith("bb_")
        assert entry.author == "agent_1"
        assert entry.topic == "test_topic"
        assert entry.content == "Hello world"
        assert entry.entry_type == EntryType.FACT

    def test_get_entry(self):
        board = Blackboard()
        entry = board.post("a1", "t1", "content")

        retrieved = board.get(entry.id)
        assert retrieved is not None
        assert retrieved.content == "content"

    def test_get_by_topic(self):
        board = Blackboard()
        board.post("a1", "topic_a", "fact 1")
        board.post("a2", "topic_a", "fact 2")
        board.post("a1", "topic_b", "fact 3")

        topic_a = board.get_by_topic("topic_a")
        assert len(topic_a) == 2

        topic_b = board.get_by_topic("topic_b")
        assert len(topic_b) == 1

    def test_get_by_author(self):
        board = Blackboard()
        board.post("alice", "t1", "x")
        board.post("alice", "t2", "y")
        board.post("bob", "t1", "z")

        alice_entries = board.get_by_author("alice")
        assert len(alice_entries) == 2

    def test_get_by_type(self):
        board = Blackboard()
        board.post("a1", "t1", "fact", entry_type=EntryType.FACT)
        board.post("a1", "t1", "hypothesis", entry_type=EntryType.HYPOTHESIS)
        board.post("a1", "t1", "result", entry_type=EntryType.RESULT)

        facts = board.get_by_type(EntryType.FACT)
        assert len(facts) == 1

    def test_search(self):
        board = Blackboard()
        board.post("a1", "market", "Market size is $10 billion")
        board.post("a1", "competition", "Competitors include X and Y")
        board.post("a2", "market", "Market growth is 20% per year")

        results = board.search("market")
        assert len(results) >= 2

    def test_vote(self):
        board = Blackboard()
        entry = board.post("a1", "t1", "test")

        assert board.vote(entry.id, "voter1", upvote=True) is True
        assert entry.upvotes == 1

        # Same voter can't vote twice
        assert board.vote(entry.id, "voter1", upvote=True) is False
        assert entry.upvotes == 1

        # Downvote from another voter
        assert board.vote(entry.id, "voter2", upvote=False) is True
        assert entry.downvotes == 1
        assert entry.score == 0  # 1 up - 1 down

    def test_top_entries(self):
        board = Blackboard()
        e1 = board.post("a1", "t1", "great content")
        e2 = board.post("a2", "t1", "ok content")
        e3 = board.post("a3", "t1", "bad content")

        board.vote(e1.id, "v1", True)
        board.vote(e1.id, "v2", True)
        board.vote(e2.id, "v1", True)
        board.vote(e3.id, "v1", False)

        top = board.top_entries(topic="t1", limit=2)
        assert len(top) == 2
        assert top[0].id == e1.id  # Most votes

    def test_update_entry(self):
        board = Blackboard()
        entry = board.post("a1", "t1", "original")

        updated = board.update(entry.id, "a2", "updated content",
                               new_confidence=ConfidenceLevel.HIGH)

        assert updated is not None
        assert updated.content == "updated content"
        assert updated.version == 2
        assert "a2" in updated.edited_by
        assert updated.confidence == ConfidenceLevel.HIGH

    def test_subscribe(self):
        board = Blackboard()
        received = []

        def handler(entry):
            received.append(entry)

        board.subscribe("test_topic", handler)
        board.post("a1", "test_topic", "hello")

        assert len(received) == 1
        assert received[0].content == "hello"

    def test_subscribe_all(self):
        board = Blackboard()
        received = []

        def handler(entry):
            received.append(entry)

        board.subscribe_all(handler)
        board.post("a1", "topic_a", "x")
        board.post("a1", "topic_b", "y")

        assert len(received) == 2

    def test_stats(self):
        board = Blackboard("my_board")
        board.post("a1", "t1", "x")
        board.post("a2", "t2", "y")

        stats = board.stats()
        assert stats["name"] == "my_board"
        assert stats["entry_count"] == 2
        assert stats["topic_count"] == 2
        assert stats["author_count"] == 2

    def test_entry_count(self):
        board = Blackboard()
        assert board.entry_count == 0
        board.post("a1", "t1", "x")
        assert board.entry_count == 1

    def test_topics(self):
        board = Blackboard()
        board.post("a1", "topic1", "x")
        board.post("a1", "topic2", "y")

        topics = board.topics
        assert "topic1" in topics
        assert "topic2" in topics
