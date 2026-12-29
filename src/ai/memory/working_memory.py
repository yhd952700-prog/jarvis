"""Working Memory — short-term attentional buffer.

Working memory is the "mental scratchpad" — what you're actively thinking
about right now. It has limited capacity (the famous "7 ± 2 items" from
Miller's law) and items decay over time unless actively attended to.

Why working memory matters:
  1. **Focus** — keeps relevant information active so it's fast to access
  2. **Capacity limit** — forces prioritisation (not everything can be active)
  3. **Attentional control** — important items get promoted, irrelevant ones fade
  4. **Integration** — combines items from different sources for reasoning

This models Baddeley's working memory model:
  - **Phonological loop** — verbal/linguistic information
  - **Visuospatial sketchpad** — visual/spatial information
  - **Episodic buffer** — integrated episodes
  - **Central executive** — attention controller

For our purposes, we simplify to a prioritised buffer with decay.

判定唯一权威是双引擎 TS 核心
``sidecar/src/working-memory.ts``（IPC ``working.memory``，
第八十九批 A）；本模块只是适配层，不再保留 Python 判定
副本——优先级权重/初始激活/衰减率三表、容量淘汰序、衰减
与 critical 保底、active 过滤排序与 limit 切片、激活增减
封顶、promote 只升不降、maintenance 选择、stats 分布与
取整全归 TS。内容、item id、标签、类型名与来源不进 IPC，
只有优先级枚举事实、激活/衰减率/容量/阈值/时长数值事实、
分组序号与匹配布尔进；判定回序号/编码激活本地回填，拒绝
时先回填已发生的部份变更再抛原异常类型。核心不可用时判
定操作抛错 fail-closed，绝不回落本地判定添加、淘汰或编
造统计。本模块无 Space 绑定，信封走 global_legacy。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional
import time
import uuid

from src.common.capacity_value import capacity_or_none


class MemoryPriority(str, Enum):
    """Priority levels for working memory items."""
    CRITICAL = "critical"    # Must stay — core goal, active task
    HIGH = "high"            # Important — relevant context
    MEDIUM = "medium"        # Normal — supporting info
    LOW = "low"              # Peripheral — might be dropped
    FLEETING = "fleeting"    # Temporary — decays immediately


@dataclass
class WorkingMemoryItem:
    """A single item in working memory."""
    id: str
    content: Any
    item_type: str = "general"  # "fact", "goal", "task", "thought", "sensory"
    priority: MemoryPriority = MemoryPriority.MEDIUM
    source: str = "system"      # Where this came from
    created_at: float = field(default_factory=time.time)
    last_accessed: float = field(default_factory=time.time)
    access_count: int = 0
    activation: float = 1.0     # Current activation level (0-1)
    decay_rate: float = 0.1     # How fast activation decays
    tags: List[str] = field(default_factory=list)

    @property
    def age_ms(self) -> float:
        """Age of the item in milliseconds."""
        return (time.time() - self.created_at) * 1000

    @property
    def time_since_access_ms(self) -> float:
        """Time since last access in milliseconds."""
        return (time.time() - self.last_accessed) * 1000


def _judge(method: str, params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.working_memory import GLOBAL_SPACE, default_client

    return default_client().call(method, GLOBAL_SPACE, params)


def _raise_refusal(verdict: dict[str, Any], operation: str) -> None:
    """Re-raise a TS judgement refusal as the builtin the
    deleted Python judgement raised, after the caller has
    applied the partial mutations that had already landed."""
    reason = verdict.get("reason")
    if reason == "zero_division":
        raise ZeroDivisionError(
            f"working memory {operation}: float division by zero")
    if reason == "attribute_error":
        raise AttributeError(
            f"working memory {operation}: attribute access refused")
    raise TypeError(f"working memory {operation}: type refused")


def _duration_fact(now: float, then: Any) -> dict[str, Any]:
    """Elapsed milliseconds as a numeric fact; a corrupt
    timestamp crosses as ``other`` so the TS core refuses
    at the same row the deleted Python arithmetic did."""
    from src.dual_engine.working_memory import numeric_fact

    try:
        return numeric_fact((now - then) * 1000)
    except Exception:  # noqa: BLE001 - encoded, TS refuses in order
        return {"other": True}


class WorkingMemory:
    """A limited-capacity working memory buffer.

    Features:
      - Capacity limit (default 7 items, Miller's magic number)
      - Priority-based eviction (low priority drops first)
      - Activation decay (items fade if not accessed)
      - Attentional refresh (accessing an item boosts its activation)
      - Chunking (related items can be grouped into chunks)

    Usage::

        wm = WorkingMemory(capacity=7)

        # Add items
        wm.add("User's name is Alice", item_type="fact",
              priority=MemoryPriority.HIGH)
        wm.add("Goal: write a report", item_type="goal",
              priority=MemoryPriority.CRITICAL)

        # Get active items
        active = wm.active_items()

        # Find items by type/tag
        goals = wm.get_by_type("goal")

        # Periodically decay
        wm.decay()
    """

    def __init__(
        self,
        capacity: int = 7,
        decay_interval_ms: float = 30000,  # Decay every 30 seconds
        min_activation: float = 0.1,       # Drop below this = removed
    ):
        # Capacity judgement (capacity-check): garbage
        # capacity/decay/threshold stored raw and a
        # container capacity rode into tool output.
        from src.common.capacity_value import (
            activation_or_none,
            capacity_or_none,
            decay_or_none,
        )

        judged_capacity = capacity_or_none(capacity)
        judged_decay = decay_or_none(decay_interval_ms)
        judged_min = activation_or_none(min_activation)
        if judged_capacity is None or judged_decay is None \
                or judged_min is None:
            raise ValueError("working memory capacity shape invalid")
        self.capacity = judged_capacity
        self.decay_interval_ms = judged_decay
        self.min_activation = judged_min

        self._items: Dict[str, WorkingMemoryItem] = {}
        self._last_decay: float = time.time()
        self._chunks: Dict[str, List[str]] = {}  # chunk_id -> [item_ids]

    # ------------------------------------------------------------------
    # Fact building / verdict application (no judgement here)
    # ------------------------------------------------------------------

    def _decay_params(
        self, items: list[WorkingMemoryItem], now: float,
    ) -> dict[str, Any]:
        from src.dual_engine.working_memory import (
            numeric_fact,
            priority_fact,
        )

        # String activations/threshold compared
        # lexicographically in the deleted Python; they cross
        # as batch ranks so the comparison survives without
        # the string content crossing IPC.
        strings = sorted({
            value for value in
            [item.activation for item in items] + [self.min_activation]
            if isinstance(value, str)
        })
        rank_of = {value: rank for rank, value in enumerate(strings)}

        def activation_fact(value: Any) -> dict[str, Any]:
            if isinstance(value, str):
                return {"str_rank": rank_of[value]}
            return numeric_fact(value)

        return {
            "capacity": numeric_fact(self.capacity),
            "min_activation": activation_fact(self.min_activation),
            "decay_interval_ms": numeric_fact(self.decay_interval_ms),
            "elapsed_ms": _duration_fact(now, self._last_decay),
            "rows": [
                {
                    "priority": priority_fact(
                        item.priority, MemoryPriority),
                    "activation": activation_fact(item.activation),
                    "decay_rate": numeric_fact(item.decay_rate),
                    "time_since_ms": _duration_fact(
                        now, item.last_accessed),
                }
                for item in items
            ],
        }

    def _apply_decay_verdict(
        self,
        items: list[WorkingMemoryItem],
        verdict: dict[str, Any],
        now: float,
    ) -> None:
        """Apply decay/eviction partials exactly as landed."""
        for item, encoded in zip(
                items, verdict.get("activations") or [],
                strict=False):
            if encoded is not None:
                item.activation = float(encoded)
        for index in (verdict.get("removed_indices") or []) + (
                verdict.get("evict_indices") or []):
            self._items.pop(items[index].id, None)
        if verdict.get("decay_applied"):
            self._last_decay = now

    # ------------------------------------------------------------------
    # Basic operations
    # ------------------------------------------------------------------

    def add(
        self,
        content: Any,
        item_type: str = "general",
        priority: MemoryPriority = MemoryPriority.MEDIUM,
        source: str = "system",
        tags: Optional[List[str]] = None,
    ) -> WorkingMemoryItem:
        """Add an item to working memory.

        If at capacity, the lowest priority item is evicted.
        """
        from src.dual_engine.working_memory import priority_fact

        items = list(self._items.values())
        now = time.time()
        params = self._decay_params(items, now)
        params["new_priority"] = priority_fact(priority, MemoryPriority)
        verdict = _judge("add", params)
        self._apply_decay_verdict(items, verdict, now)
        if not verdict.get("ok"):
            _raise_refusal(verdict, "add")

        item_id = f"wm_{uuid.uuid4().hex[:8]}"
        item = WorkingMemoryItem(
            id=item_id,
            content=content,
            item_type=item_type,
            priority=priority,
            source=source,
            tags=tags or [],
            activation=float(verdict["initial_activation"]),
            decay_rate=float(verdict["decay_rate"]),
        )

        self._items[item_id] = item
        return item

    def get(self, item_id: str) -> Optional[WorkingMemoryItem]:
        """Get an item and refresh its activation."""
        from src.dual_engine.working_memory import numeric_fact

        item = self._items.get(item_id)
        if item is None:
            return None
        verdict = _judge("boost", {
            "kind": "refresh",
            "activation": numeric_fact(item.activation),
            "access_count": numeric_fact(item.access_count),
        })
        # Refresh order in the deleted Python: time, count,
        # then activation -- a refusal at the count or the
        # activation keeps the earlier side effects.
        item.last_accessed = time.time()
        if not verdict.get("ok") and verdict.get("error_step") == "count":
            _raise_refusal(verdict, "get")
        item.access_count += 1
        if not verdict.get("ok"):
            _raise_refusal(verdict, "get")
        item.activation = float(verdict["activation"])
        return item

    def remove(self, item_id: str) -> bool:
        """Remove an item from working memory."""
        if item_id in self._items:
            del self._items[item_id]
            return True
        return False

    def clear(self) -> None:
        """Clear all items."""
        self._items.clear()
        self._chunks.clear()

    # ------------------------------------------------------------------
    # Queries
    # ------------------------------------------------------------------

    def active_items(self, limit: Optional[int] = None) -> List[WorkingMemoryItem]:
        """Get all items above the activation threshold, sorted by priority.

        Items are refreshed as a side effect (attentional refresh).
        """
        from src.dual_engine.working_memory import limit_fact

        items = list(self._items.values())
        now = time.time()
        params = self._decay_params(items, now)
        params["limit"] = limit_fact(limit)
        verdict = _judge("active", params)
        self._apply_decay_verdict(items, verdict, now)
        if not verdict.get("ok"):
            _raise_refusal(verdict, "active_items")
        return [items[index] for index in verdict["ordered_indices"]]

    def _filter(
        self,
        mode: str,
        matches: list[str],
        query_valid: bool = True,
    ) -> list[WorkingMemoryItem]:
        items = list(self._items.values())
        now = time.time()
        params = self._decay_params(items, now)
        for row, match in zip(params["rows"], matches, strict=False):
            row["match"] = match
        params["mode"] = mode
        params["query_valid"] = query_valid
        verdict = _judge("filter", params)
        self._apply_decay_verdict(items, verdict, now)
        if not verdict.get("ok"):
            _raise_refusal(verdict, mode)
        return [items[index] for index in verdict["kept_indices"]]

    def get_by_type(self, item_type: str) -> List[WorkingMemoryItem]:
        """Get all items of a given type."""
        matches = []
        for item in self._items.values():
            try:
                matches.append(
                    "yes" if item.item_type == item_type else "no")
            except Exception:  # noqa: BLE001 - TS refuses in order
                matches.append("error")
        return self._filter("type", matches)

    def get_by_tag(self, tag: str) -> List[WorkingMemoryItem]:
        """Get all items with a given tag (exact tag, never substring)."""
        from src.common.search_value import (
            search_identity_or_none, search_tags_clean)

        judged_tag = search_identity_or_none(tag)
        if judged_tag is None:
            return []
        matches = []
        for item in self._items.values():
            try:
                matches.append(
                    "yes"
                    if judged_tag in search_tags_clean(item.tags)
                    else "no")
            except Exception:  # noqa: BLE001 - TS refuses in order
                matches.append("error")
        return self._filter("tag", matches)

    def search(self, query: str) -> List[WorkingMemoryItem]:
        """Simple text search across item content.

        Empty/garbage query matches nothing (never the whole
        buffer); container content is never str()-ified, so a
        tampered row's secret repr is not searchable.
        """
        from src.common.memory_value import recall_fold
        from src.common.search_value import search_query_or_none

        judged = search_query_or_none(query)
        if judged is None:
            return []
        # Shadow spellings (fullwidth/case/combining) recall the
        # same content (recall-check-b: ＧＰＵ found nothing).
        needle = recall_fold(judged)
        matches = []
        for item in self._items.values():
            try:
                matches.append(
                    "yes"
                    if type(item.content) is str
                    and needle in recall_fold(item.content)
                    else "no")
            except Exception:  # noqa: BLE001 - TS refuses in order
                matches.append("error")
        return self._filter("search", matches, query_valid=True)

    # ------------------------------------------------------------------
    # Attentional operations
    # ------------------------------------------------------------------

    def focus(self, item_id: str) -> Optional[WorkingMemoryItem]:
        """Focus attention on an item — maximise its activation."""
        from src.dual_engine.working_memory import numeric_fact

        item = self._items.get(item_id)
        if item is None:
            return None
        verdict = _judge("boost", {
            "kind": "focus",
            "activation": numeric_fact(item.activation),
            "access_count": numeric_fact(item.access_count),
        })
        if verdict.get("activation") is not None:
            # Focus order: activation, time, then count.
            item.activation = float(verdict["activation"])
            item.last_accessed = time.time()
        if not verdict.get("ok"):
            _raise_refusal(verdict, "focus")
        item.access_count += 1
        return item

    def defocus(self, item_id: str) -> Optional[WorkingMemoryItem]:
        """Defocus an item — reduce its activation."""
        from src.dual_engine.working_memory import numeric_fact

        item = self._items.get(item_id)
        if item is None:
            return None
        verdict = _judge("boost", {
            "kind": "defocus",
            "activation": numeric_fact(item.activation),
        })
        if not verdict.get("ok"):
            _raise_refusal(verdict, "defocus")
        item.activation = float(verdict["activation"])
        return item

    def promote(self, item_id: str, new_priority: MemoryPriority) -> bool:
        """Promote an item to a higher priority."""
        from src.dual_engine.working_memory import (
            numeric_fact,
            priority_fact,
        )

        item = self._items.get(item_id)
        if item is None:
            return False
        verdict = _judge("promote", {
            "priority": priority_fact(item.priority, MemoryPriority),
            "new_priority": priority_fact(new_priority, MemoryPriority),
            "activation": numeric_fact(item.activation),
        })
        if verdict.get("promoted"):
            # The deleted Python set the priority before the
            # activation boost, so it lands even on refusal.
            item.priority = new_priority
        if not verdict.get("ok"):
            _raise_refusal(verdict, "promote")
        if verdict.get("promoted"):
            item.activation = float(verdict["activation"])
        return bool(verdict.get("promoted"))

    def chunk(self, item_ids: List[str], chunk_label: str) -> Optional[str]:
        """Group items into a chunk (memory chunking).

        Chunking is the cognitive strategy of grouping individual items
        into higher-level units, effectively increasing capacity.
        """
        from src.dual_engine.working_memory import numeric_fact

        # Verify all items exist
        for iid in item_ids:
            if iid not in self._items:
                return None

        items = [self._items[iid] for iid in item_ids]
        group_of = {
            item_id: index
            for index, item_id in enumerate(self._items)
        }
        verdict = _judge("chunk", {
            "rows": [
                {
                    "activation": numeric_fact(item.activation),
                    "tags_appendable": isinstance(item.tags, list),
                    "group": group_of[iid],
                }
                for iid, item in zip(item_ids, items, strict=False)
            ],
        })
        chunk_id = f"chunk_{uuid.uuid4().hex[:6]}"
        self._chunks[chunk_id] = list(item_ids)

        # Boost the items (they get attention from being chunked).
        # Per item the deleted Python appended the tag before
        # the boost, so on refusal the error item is tagged
        # (unless the tag append itself refused) and earlier
        # items are tagged and boosted.
        activations = verdict.get("activations") or []
        error_index = verdict.get("error_index")
        for position, item in enumerate(items):
            if not verdict.get("ok") and error_index is not None:
                if position > error_index:
                    break
                if position == error_index:
                    if verdict.get("reason") != "attribute_error":
                        item.tags.append(f"chunk:{chunk_label}")
                    break
            item.tags.append(f"chunk:{chunk_label}")
            item.activation = float(activations[position])
        if not verdict.get("ok"):
            _raise_refusal(verdict, "chunk")
        return chunk_id

    # ------------------------------------------------------------------
    # Decay and maintenance
    # ------------------------------------------------------------------

    def decay(self) -> int:
        """Apply decay to all items. Returns number of items removed."""
        items = list(self._items.values())
        now = time.time()
        verdict = _judge("decay", self._decay_params(items, now))
        self._apply_decay_verdict(items, verdict, now)
        if not verdict.get("ok"):
            _raise_refusal(verdict, "decay")
        return int(verdict["removed_count"])

    def maintenance_rehearsal(self) -> int:
        """Refresh all high-priority items (like mental rehearsal).

        This models the "inner voice" that repeats things to keep them
        in working memory. Returns number of items refreshed.
        """
        from src.dual_engine.working_memory import (
            numeric_fact,
            priority_fact,
        )

        items = list(self._items.values())
        verdict = _judge("maintenance", {
            "rows": [
                {
                    "priority": priority_fact(
                        item.priority, MemoryPriority),
                    "activation": numeric_fact(item.activation),
                    "access_count": numeric_fact(item.access_count),
                }
                for item in items
            ],
        })
        activations = verdict.get("activations") or []
        for index in verdict.get("refreshed_indices") or []:
            item = items[index]
            item.last_accessed = time.time()
            item.access_count += 1
            item.activation = float(activations[index])
        if not verdict.get("ok"):
            # Refresh order per item: time, count, activation;
            # the error item kept whichever side effects landed
            # before the refusing step.
            error_index = verdict.get("error_index")
            if error_index is not None:
                item = items[error_index]
                item.last_accessed = time.time()
                if verdict.get("error_step") == "count":
                    _raise_refusal(verdict, "maintenance_rehearsal")
                item.access_count += 1
            _raise_refusal(verdict, "maintenance_rehearsal")
        return len(verdict.get("refreshed_indices") or [])

    # ------------------------------------------------------------------
    # Stats
    # ------------------------------------------------------------------

    @property
    def item_count(self) -> int:
        return len(self._items)

    @property
    def is_full(self) -> bool:
        from src.dual_engine.working_memory import numeric_fact

        verdict = _judge("is_full", {
            "count": len(self._items),
            "capacity": numeric_fact(self.capacity),
        })
        if not verdict.get("ok"):
            _raise_refusal(verdict, "is_full")
        return bool(verdict["is_full"])

    def stats(self) -> Dict[str, Any]:
        """Get working memory statistics."""
        from src.dual_engine.working_memory import (
            numeric_fact,
            priority_fact,
        )

        items = list(self._items.values())
        # Group indices are structural facts (Python key
        # equality cannot cross IPC); counting, order and
        # rounding are the TS core's judgement. Unhashable
        # keys cross as flags so the core refuses in row
        # order instead of the adapter raising early.
        priority_groups: dict[Any, int] = {}
        type_groups: dict[Any, int] = {}
        rows = []
        for item in items:
            priority_value = getattr(item.priority, "value", None)
            try:
                priority_group = priority_groups.setdefault(
                    priority_value, len(priority_groups))
                priority_unhashable = False
            except TypeError:
                priority_group = -1
                priority_unhashable = True
            try:
                type_group = type_groups.setdefault(
                    item.item_type, len(type_groups))
                type_unhashable = False
            except TypeError:
                type_group = -1
                type_unhashable = True
            rows.append({
                "priority": priority_fact(item.priority, MemoryPriority),
                "priority_has_value": hasattr(item.priority, "value"),
                "priority_group": priority_group,
                "priority_value_unhashable": priority_unhashable,
                "type_group": type_group,
                "type_unhashable": type_unhashable,
                "activation": numeric_fact(item.activation),
            })
        verdict = _judge("stats", {
            "capacity": numeric_fact(self.capacity),
            "rows": rows,
        })
        if not verdict.get("ok"):
            _raise_refusal(verdict, "stats")
        return {
            "item_count": int(verdict["item_count"]),
            "capacity": capacity_or_none(self.capacity) or 0,
            "is_full": bool(verdict["is_full"]),
            "utilization": float(verdict["utilization"]),
            "avg_activation": float(verdict["avg_activation"]),
            "priority_distribution": {
                items[entry["first_index"]].priority.value: entry["count"]
                for entry in verdict["priority_counts"]
            },
            "type_distribution": {
                items[entry["first_index"]].item_type: entry["count"]
                for entry in verdict["type_counts"]
            },
            "chunks": len(self._chunks),
        }
