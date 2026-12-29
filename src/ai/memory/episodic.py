"""Episodic Memory — store and replay sequences of experience.

Episodic memory is about *events* and *sequences*: "what happened,
in what order, in what context". This is different from semantic memory
(which is about facts and concepts).

Why episodic memory matters:
  1. **Experience replay** — replaying successful episodes to reinforce
     good patterns (inspired by biological memory replay during rest/sleep)
  2. **Learning from mistakes** — failed episodes are valuable too
  3. **Contextual recall** — "when was the last time I did X, and what
     happened then?"
  4. **Sequence prediction** — if A→B→C happened before, maybe A→B→C again

Each episode is a timestamped sequence of events with:
  - Goal / context
  - Sequence of actions/events
  - Outcome (success/failure/partial)
  - Lessons learned (extracted insights)
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple
import math
import time
import uuid
from src.common.memory_value import clean_context, judged_count, judged_duration_ms, judged_enum, judged_flag, judged_id, judged_limit, judged_recall_enum, judged_recall_query, judged_score, judged_str_list, judged_text, judged_timestamp, recall_fold


def _finite_importance(value: Any, default: float = 0.5) -> float:
    return judged_score(value, default)


class EpisodeOutcome(str, Enum):
    """How an episode ended."""
    SUCCESS = "success"
    FAILURE = "failure"
    PARTIAL = "partial"
    CANCELLED = "cancelled"
    ONGOING = "ongoing"


@dataclass
class EpisodeEvent:
    """A single event within an episode."""
    id: str
    timestamp: float
    event_type: str       # "action", "observation", "thought", "result"
    content: str
    data: Dict[str, Any] = field(default_factory=dict)
    duration_ms: float = 0.0  # How long this event took

    def __post_init__(self):
        self.id = judged_id(self.id) or ""
        self.timestamp = judged_timestamp(self.timestamp)
        self.event_type = self.event_type.strip()[:100] if isinstance(self.event_type, str) else ""
        self.content = self.content.strip()[:10000] if isinstance(self.content, str) else ""
        self.data = clean_context(self.data) if isinstance(self.data, dict) else {}
        self.duration_ms = judged_duration_ms(self.duration_ms)


def _clean_events(value: Any) -> List[EpisodeEvent]:
    if not isinstance(value, list):
        return []
    out = []
    for event in value:
        if isinstance(event, EpisodeEvent):
            event.__post_init__()
            out.append(event)
    return out


@dataclass
class Episode:
    """A complete episode — a sequence of events with a goal and outcome."""
    id: str
    goal: str
    start_time: float
    end_time: Optional[float] = None
    outcome: EpisodeOutcome = EpisodeOutcome.ONGOING
    events: List[EpisodeEvent] = field(default_factory=list)
    context: Dict[str, Any] = field(default_factory=dict)
    lessons: List[str] = field(default_factory=list)  # Extracted lessons
    tags: List[str] = field(default_factory=list)
    replay_count: int = 0
    importance: float = 0.5  # 0-1, how "important" this episode is

    def __post_init__(self):
        self.id = judged_id(self.id) or ""
        self.goal = judged_text(self.goal, "goal") if isinstance(self.goal, str) and self.goal.strip() else ""
        self.start_time = judged_timestamp(self.start_time)
        self.end_time = judged_timestamp(self.end_time, -1.0) if self.end_time is not None else None
        if self.end_time is not None and self.end_time < 0:
            self.end_time = None
        try:
            self.outcome = judged_enum(self.outcome, EpisodeOutcome, "outcome")
        except ValueError:
            self.outcome = EpisodeOutcome.ONGOING
        self.lessons = list(dict.fromkeys(judged_str_list(self.lessons)))
        self.tags = list(dict.fromkeys(judged_str_list(self.tags)))
        self.context = clean_context(self.context) if isinstance(self.context, dict) else {}
        self.replay_count = judged_count(self.replay_count, 0, 0, 1000000)
        self.importance = judged_score(self.importance)
        self.events = _clean_events(self.events)

    @property
    def duration_ms(self) -> float:
        start = judged_timestamp(self.start_time)
        end = time.time() if self.end_time is None else judged_timestamp(self.end_time, start)
        return max(0.0, (end - start) * 1000)

    @property
    def event_count(self) -> int:
        return len(self.events)

    def add_event(
        self,
        event_type: str,
        content: str,
        data: Optional[Dict[str, Any]] = None,
        duration_ms: float = 0.0,
    ) -> EpisodeEvent:
        """Add an event to the episode."""
        event = EpisodeEvent(
            id=f"evt_{uuid.uuid4().hex[:8]}",
            timestamp=time.time(),
            event_type=judged_text(event_type, "event_type", 100),
            content=judged_text(content, "content"),
            data=clean_context(data),
            duration_ms=judged_duration_ms(duration_ms),
        )
        self.events.append(event)
        return event

    def finish(self, outcome: EpisodeOutcome, lessons: Optional[List[str]] = None) -> None:
        """Mark the episode as finished."""
        self.outcome = judged_enum(outcome, EpisodeOutcome, "outcome")
        self.end_time = time.time()
        for lesson in judged_str_list(lessons):
            if lesson not in self.lessons:
                self.lessons.append(lesson)


@dataclass
class EpisodeSequence:
    """A sequence of related episodes (a "story arc")."""
    id: str
    title: str
    episodes: List[str] = field(default_factory=list)  # episode ids
    description: str = ""
    created_at: float = field(default_factory=time.time)
    tags: List[str] = field(default_factory=list)

    def __post_init__(self):
        self.id = judged_id(self.id) or ""
        self.title = self.title.strip()[:1000] if isinstance(self.title, str) else ""
        self.episodes = list(dict.fromkeys(judged_str_list(self.episodes)))
        self.description = self.description.strip()[:10000] if isinstance(self.description, str) else ""
        self.created_at = judged_timestamp(self.created_at)
        self.tags = list(dict.fromkeys(judged_str_list(self.tags)))


@dataclass
class ReplayResult:
    """Result of an episode replay."""
    episode_id: str
    events_replayed: int
    lessons_extracted: List[str]
    insights: List[str]
    replay_time_ms: float

    def __post_init__(self):
        self.episode_id = judged_id(self.episode_id) or ""
        self.events_replayed = judged_count(self.events_replayed, 0, 0, 1000000)
        self.lessons_extracted = judged_str_list(self.lessons_extracted)
        self.insights = judged_str_list(self.insights)
        self.replay_time_ms = judged_duration_ms(self.replay_time_ms)


class EpisodicMemory:
    """Episodic memory — store and replay experience sequences.

    Usage::

        mem = EpisodicMemory()

        # Record an episode
        episode = mem.start_episode("Fix the login bug")
        episode.add_event("action", "Investigated error logs")
        episode.add_event("result", "Found typo in auth.py")
        episode.finish(EpisodeOutcome.SUCCESS,
                       lessons=["Always check error logs first"])

        # Replay for learning
        result = mem.replay(episode.id)
        print(result.lessons_extracted)

        # Find similar past episodes
        similar = mem.find_similar("login bug")
    """

    def __init__(
        self,
        max_episodes: int = 1000,
        max_events_per_episode: int = 1000,
        replay_importance_threshold: float = 0.3,
    ):
        self.max_episodes = judged_count(max_episodes, 1000)
        self.max_events_per_episode = judged_count(max_events_per_episode, 1000)
        self.replay_importance_threshold = judged_score(replay_importance_threshold, 0.3)

        self._episodes: Dict[str, Episode] = {}
        self._sequences: Dict[str, EpisodeSequence] = {}

        # Indexes
        self._goal_index: Dict[str, List[str]] = {}  # keyword -> [episode_ids]
        self._outcome_index: Dict[EpisodeOutcome, List[str]] = {}  # outcome -> [ids]
        self._tag_index: Dict[str, List[str]] = {}  # tag -> [ids]

        # LRU order for eviction
        self._access_order: List[str] = []

    # ------------------------------------------------------------------
    # Episode recording
    # ------------------------------------------------------------------

    def start_episode(
        self,
        goal: str,
        context: Optional[Dict[str, Any]] = None,
        tags: Optional[List[str]] = None,
    ) -> Episode:
        """Start recording a new episode."""
        episode_id = f"ep_{uuid.uuid4().hex[:12]}"
        episode = Episode(
            id=episode_id,
            goal=judged_text(goal, "goal"),
            start_time=time.time(),
            context=clean_context(context),
            tags=judged_str_list(tags),
        )

        self._episodes[episode_id] = episode
        self._index_episode(episode)
        self._access_order.append(episode_id)

        # Evict if over capacity
        while len(self._episodes) > judged_count(self.max_episodes, 1000):
            before = len(self._episodes)
            self._evict_oldest()
            if len(self._episodes) >= before:
                break

        return episode

    def finish_episode(
        self,
        episode_id: str,
        outcome: EpisodeOutcome,
        lessons: Optional[List[str]] = None,
        importance: Optional[float] = None,
    ) -> Optional[Episode]:
        """Finish an episode with outcome and lessons."""
        episode_id = judged_id(episode_id)
        episode = self._episodes.get(episode_id) if episode_id else None
        if episode is None:
            return None
        outcome = judged_enum(outcome, EpisodeOutcome, "outcome")
        lessons = judged_str_list(lessons)
        episode.finish(outcome, lessons)

        if importance is not None:
            episode.importance = _finite_importance(importance)
        else:
            # Auto-compute importance based on outcome and lessons
            if outcome == EpisodeOutcome.FAILURE:
                episode.importance = 0.8  # Failures are highly instructive
            elif outcome == EpisodeOutcome.SUCCESS and lessons:
                episode.importance = 0.7
            else:
                episode.importance = 0.4

        # Update outcome index (refinish moves, never duplicates across outcomes)
        for ids in self._outcome_index.values():
            while episode_id in ids:
                ids.remove(episode_id)
        self._outcome_index.setdefault(outcome, []).append(episode_id)

        self._touch(episode_id)
        return episode

    def add_event(
        self,
        episode_id: str,
        event_type: str,
        content: str,
        data: Optional[Dict[str, Any]] = None,
    ) -> Optional[EpisodeEvent]:
        """Add an event to an ongoing episode."""
        episode_id = judged_id(episode_id)
        episode = self._episodes.get(episode_id) if episode_id else None
        if episode is None:
            return None

        episode.events = _clean_events(episode.events)
        cap = judged_count(self.max_events_per_episode, 1000)
        if len(episode.events) >= cap:
            budget = cap - 1  # room for the new event
            if budget >= 3:
                keep_first = budget // 2
                keep_last = budget - keep_first - 1
                dropped = len(episode.events) - keep_first - keep_last
                episode.events = (
                    episode.events[:keep_first]
                    + [EpisodeEvent(
                        id="evt_truncated",
                        timestamp=time.time(),
                        event_type="system",
                        content=f"... {dropped} events truncated ...",
                    )]
                    + (episode.events[-keep_last:] if keep_last else [])
                )
            elif budget > 0:
                episode.events = episode.events[:budget]
            else:
                episode.events = []

        event = episode.add_event(event_type, content, data)
        self._touch(episode_id)
        return event

    # ------------------------------------------------------------------
    # Retrieval
    # ------------------------------------------------------------------

    def get_episode(self, episode_id: str) -> Optional[Episode]:
        """Get an episode by ID."""
        episode_id = judged_id(episode_id)
        episode = self._episodes.get(episode_id) if episode_id else None
        if episode:
            self._touch(episode_id)
        return episode

    def find_similar(
        self,
        query: str,
        outcome: Optional[EpisodeOutcome] = None,
        limit: int = 10,
    ) -> List[Episode]:
        """Find episodes with similar goals.

        Uses simple keyword matching for now; for production you'd want
        embedding-based semantic search.
        """
        # Exact bounded query only: an evil str subclass lower()
        # fabricated a match, a huge query tokenised unbounded
        # (recall-check-b).
        judged_query = judged_recall_query(query)
        if judged_query is None:
            return []
        limit = judged_limit(limit, 10)
        if outcome is not None:
            outcome = judged_recall_enum(outcome, EpisodeOutcome)
            if outcome is None:
                return []
        query_words = set(self._tokenize(recall_fold(judged_query)))
        if not query_words:
            return []

        scored: List[Tuple[float, Episode]] = []

        for episode in self._episodes.values():
            # Filter by outcome if specified; a tampered shadow
            # outcome spelling still recalls (recall-check-b).
            if outcome and judged_recall_enum(
                    episode.outcome, EpisodeOutcome) != outcome:
                continue

            goal_words = (
                set(self._tokenize(recall_fold(episode.goal)))
                if type(episode.goal) is str
                else set()
            )
            if not goal_words:
                continue

            # Jaccard similarity
            intersection = query_words & goal_words
            union = query_words | goal_words
            similarity = len(intersection) / len(union) if union else 0.0

            # Boost by importance
            score = similarity * (0.5 + 0.5 * _finite_importance(episode.importance))
            scored.append((score, episode))

        # Sort by score descending
        scored.sort(key=lambda x: x[0], reverse=True)

        results = [ep for score, ep in scored[:limit] if score > 0.05]
        return results

    def get_by_outcome(
        self,
        outcome: EpisodeOutcome,
        limit: int = 50,
    ) -> List[Episode]:
        """Get all episodes with a given outcome."""
        outcome = judged_recall_enum(outcome, EpisodeOutcome)
        if outcome is None:
            return []
        limit = judged_limit(limit, 50)
        if limit == 0:
            return []
        # Scan episodes (bounded), not only the outcome index:
        # a tampered shadow outcome row is in no index bucket
        # yet must recall; index ids keep recency order first.
        ids = self._outcome_index.get(outcome, [])
        ordered = [self._episodes[eid] for eid in ids
                   if eid in self._episodes]
        seen = {id(ep) for ep in ordered}
        ordered.extend(ep for ep in list(self._episodes.values())[:10000]
                       if id(ep) not in seen)
        results = [e for e in ordered
                   if judged_recall_enum(e.outcome, EpisodeOutcome)
                   == outcome][-limit:]
        results.sort(key=lambda e: judged_timestamp(e.start_time), reverse=True)
        return results

    # ------------------------------------------------------------------
    # Replay (the key feature!)
    # ------------------------------------------------------------------

    def replay(
        self,
        episode_id: str,
        extract_lessons: bool = True,
    ) -> Optional[ReplayResult]:
        """Replay an episode — simulate going through it again.

        Replay is not just "read the episode" — it's an active process
        that extracts lessons, strengthens patterns, and can generate
        new insights.

        Args:
            episode_id: ID of the episode to replay
            extract_lessons: Whether to extract/generate lessons

        Returns:
            ReplayResult with replay statistics
        """
        episode_id = judged_id(episode_id)
        episode = self._episodes.get(episode_id) if episode_id else None
        if episode is None:
            return None
        extract_lessons = judged_flag(extract_lessons)
        episode.events = _clean_events(episode.events)
        start_time = time.time()
        episode.replay_count = judged_count(episode.replay_count, 0, 0, 1000000) + 1

        # Boost importance with each replay (successful replays reinforce)
        if episode.outcome == EpisodeOutcome.SUCCESS:
            episode.importance = min(1.0, _finite_importance(episode.importance) + 0.05)

        lessons = judged_str_list(episode.lessons) if extract_lessons else []
        insights: List[str] = []

        # Generate insights from the episode
        if extract_lessons and episode.events:
            # Simple insight: what was the most time-consuming step?
            if any(e.duration_ms > 0 for e in episode.events):
                slowest = max(
                    episode.events,
                    key=lambda e: (
                        e.duration_ms
                        if isinstance(e.duration_ms, (int, float)) and math.isfinite(e.duration_ms)
                        else 0
                    ),
                )
                insights.append(
                    f"Slowest step: '{slowest.content}' took {slowest.duration_ms:.0f}ms"
                )

            # Insight: how many action vs result events?
            actions = sum(1 for e in episode.events if e.event_type == "action")
            results = sum(1 for e in episode.events if e.event_type == "result")
            if actions > 0:
                insights.append(
                    f"Episode had {actions} actions and {results} results"
                )

        replay_time = (time.time() - start_time) * 1000

        self._touch(episode_id)

        return ReplayResult(
            episode_id=episode_id,
            events_replayed=len(episode.events),
            lessons_extracted=lessons,
            insights=insights,
            replay_time_ms=replay_time,
        )

    def replay_batch(
        self,
        count: int = 5,
        prefer_outcome: Optional[EpisodeOutcome] = None,
        prefer_important: bool = True,
    ) -> List[ReplayResult]:
        """Replay a batch of episodes (like memory consolidation).

        This is analogous to memory replay during sleep — the brain replays
        important/recent experiences to consolidate them.

        Args:
            count: Number of episodes to replay
            prefer_outcome: Prefer episodes with this outcome
            prefer_important: Prioritise important episodes

        Returns:
            List of ReplayResult
        """
        # Select episodes to replay
        count = judged_limit(count, 5)
        prefer_important = judged_flag(prefer_important)
        if prefer_outcome is not None:
            try:
                prefer_outcome = judged_enum(prefer_outcome, EpisodeOutcome, "outcome")
            except ValueError:
                return []
        candidates = list(self._episodes.values())

        if prefer_outcome:
            candidates = [e for e in candidates if e.outcome == prefer_outcome]

        if prefer_important:
            # Sort by importance * recency
            now = time.time()
            candidates.sort(
                key=lambda e: _finite_importance(e.importance) * (1.0 / (1.0 + max(0.0, now - judged_timestamp(e.start_time)) / 86400)),
                reverse=True,
            )
        else:
            # Just recency
            candidates.sort(key=lambda e: judged_timestamp(e.start_time), reverse=True)

        results = []
        for ep in candidates[:count]:
            result = self.replay(ep.id)
            if result:
                results.append(result)

        return results

    def get_all_lessons(self, limit: int = 50) -> List[Tuple[str, float]]:
        """Extract all lessons from all episodes, weighted by importance.

        Returns list of (lesson, importance) tuples, sorted by importance.
        """
        limit = judged_limit(limit, 50)
        lesson_scores: Dict[str, float] = {}
        folded_lessons: Dict[str, str] = {}

        for episode in list(self._episodes.values())[:10000]:
            for lesson in judged_str_list(episode.lessons):
                # Shadow-duplicate lessons are one lesson; the
                # first spelling wins (recall-check-b).
                folded = recall_fold(lesson)
                canonical = folded_lessons.setdefault(folded, lesson)
                current = lesson_scores.get(canonical, 0.0)
                lesson_scores[canonical] = max(
                    current, _finite_importance(episode.importance))

        sorted_lessons = sorted(
            lesson_scores.items(), key=lambda x: x[1], reverse=True
        )
        return sorted_lessons[:limit]

    # ------------------------------------------------------------------
    # Stats
    # ------------------------------------------------------------------

    @property
    def episode_count(self) -> int:
        return len(self._episodes)

    def stats(self) -> Dict[str, Any]:
        """Get episodic memory statistics."""
        total_events = sum(
            len(e.events) if isinstance(e.events, list) else 0 for e in self._episodes.values()
        )
        total_replays = sum(
            judged_count(e.replay_count, 0, 0, 1000000) for e in self._episodes.values()
        )
        outcome_counts: Dict[str, int] = {}
        for episode in self._episodes.values():
            try:
                key = judged_enum(episode.outcome, EpisodeOutcome, "outcome").value
            except ValueError:
                key = EpisodeOutcome.ONGOING.value
            outcome_counts[key] = outcome_counts.get(key, 0) + 1
        avg_importance = sum(judged_score(e.importance) for e in self._episodes.values()) / max(
            1, len(self._episodes)
        )

        return {
            "episode_count": len(self._episodes),
            "total_events": total_events,
            "total_replays": total_replays,
            "avg_events_per_episode": round(total_events / max(1, len(self._episodes)), 1),
            "outcomes": outcome_counts,
            "avg_importance": round(avg_importance, 3),
            "max_episodes": self.max_episodes,
        }

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _tokenize(text: str) -> List[str]:
        """Simple tokenizer for keyword matching."""
        import re
        tokens = re.findall(r"[a-zA-Z0-9_\u4e00-\u9fff]+", text.lower())
        return [t for t in tokens if len(t) >= 2]

    def _index_episode(self, episode: Episode) -> None:
        """Add episode to search indexes."""
        # Tag index
        for tag in episode.tags:
            if tag not in self._tag_index:
                self._tag_index[tag] = []
            if episode.id not in self._tag_index[tag]:
                self._tag_index[tag].append(episode.id)

        # Goal keyword index
        for word in self._tokenize(episode.goal.lower()):
            if word not in self._goal_index:
                self._goal_index[word] = []
            if episode.id not in self._goal_index[word]:
                self._goal_index[word].append(episode.id)

    def _touch(self, episode_id: str) -> None:
        """Mark episode as recently accessed (LRU)."""
        if episode_id in self._access_order:
            self._access_order.remove(episode_id)
        self._access_order.append(episode_id)

    def _evict_oldest(self) -> None:
        """Evict the least important / least recently used episode."""
        if not self._episodes:
            return

        # Find the least important episode (among the oldest 20%)
        oldest_count = max(1, len(self._access_order) // 5)
        candidates = self._access_order[:oldest_count]

        # Evict the one with lowest importance
        to_evict = min(
            candidates,
            key=lambda eid: self._episodes[eid].importance if eid in self._episodes else 1.0
        )

        self._episodes.pop(to_evict, None)
        self._access_order = [eid for eid in self._access_order if eid != to_evict]
        for index in (self._tag_index, self._goal_index, self._outcome_index):
            for key in list(index):
                index[key] = [eid for eid in index[key] if eid != to_evict]
                if not index[key]:
                    del index[key]
