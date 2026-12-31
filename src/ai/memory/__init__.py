"""Enhanced Memory System for Jarvis AI OS.

Building on top of the kernel-level MemoryKernel, this module provides
higher-level memory capabilities:

  - **EpisodicMemory** — Experience replay. Stores sequences of events
    (episodes) and can replay them to learn from past experience.

  - **WorkingMemory** — Short-term context buffer with limited capacity
    and attentional prioritisation. Like human working memory (~7±2 items).

  - **MetaMemory** — Memory about memory. Tracks what the system knows,
    what it doesn't know, and how confident it is in its memories.

知识图谱面不在此另建：实体/关系/时序事实由 kernels/memory 唯一权威
下的 Graphiti[relate] 嵌入图谱后端承载（MemoryKernel.store_fact /
recall_facts，Space 作用域 fail-closed）。原手写 SemanticMemoryNetwork
（纯内存、无 Space、无持久化、生产零调用）已于 2026-12-19 删除，
不保留第二图谱权威。
"""
from __future__ import annotations

from .episodic import (
    EpisodicMemory,
    Episode,
    EpisodeSequence,
    ReplayResult,
)
from .episodic import EpisodeOutcome  # - public re-export (tests import it here)
from .working_memory import (
    WorkingMemory,
    WorkingMemoryItem,
    MemoryPriority,
)
from .meta_memory import (
    MetaMemory,
    MemoryConfidence,
    KnowledgeGap,
)

__all__ = [
    # Episodic
    "EpisodicMemory",
    "Episode",
    "EpisodeSequence",
    "ReplayResult",
    # Working
    "WorkingMemory",
    "WorkingMemoryItem",
    "MemoryPriority",
    # Meta
    "MetaMemory",
    "MemoryConfidence",
    "KnowledgeGap",
    "EpisodeOutcome",
]
