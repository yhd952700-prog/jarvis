"""Memory Kernel — Multi-tier + scoping

The Memory Kernel provides multi-tier memory storage with L0-L7 scope filtering
and CRUD-style access (store / recall / scope-filter / stats) for context
augmentation and state persistence. There is deliberately no single-entry
update/delete: mutating stored state is done via ``compress`` (which deletes the
entries it consolidates) or ``clear`` (which wipes the store).

依据 Definition Lock §112: Memory Kernel 必须能够
- store(data, scope, tags, ttl)
- recall(query, scope, tags)
- scope_filter(query, max_scope)
- Support multi-tier: short-term, mid-term, long-term
- Correlation with event system for audit trails
"""
from __future__ import annotations
from src.kernels._base import Kernel, KernelLifecycle

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
# 时间回拨不能让已过期的记忆"复活"：TTL 判断走防跳变时钟。
from src._time import stable_utc_now as utc_now
from enum import Enum
from typing import Any, Callable, Dict, Iterator, List, Optional, Set
import contextlib
import contextvars
import uuid
import threading
import json

from src.common.global_legacy import legacy_deadline, legacy_visible
from src.common.memory_value import (
    judged_access_count, judged_enum, judged_identity, judged_limit,
    judged_metadata, judged_recall_enum, judged_recall_moment,
    judged_recall_tags, judged_str_list,
    judged_text, judged_text_or_none, recall_fold,
)

from src.kernels._crosscutting import kernel_action
from src.kernels.memory.graph import (
    GRAPH_DB_ENV,
    GraphBackendUnavailableError,
    GraphBusyError,
    TemporalFact,
    TemporalFactGraph,
)
from src.kernels.memory.sleep import (
    DEFAULT_SIMILARITY_THRESHOLD,
    duplicate_clusters,
    entry_text,
    is_preference_or_decision,
    pack_items,
)
from src.kernels.memory.store import MemoryStore


class MemoryTier(str, Enum):
    """Memory storage tiers."""
    SHORT_TERM = "short_term"  # < 5 minutes
    MID_TERM = "mid_term"      # 5 minutes - 24 hours
    LONG_TERM = "long_term"    # 24 hours - 30 days
    PERSISTENT = "persistent"  # > 30 days


class MemoryScope(str, Enum):
    """Memory scope L0-L7."""
    L0 = "L0"
    L1 = "L1"
    L2 = "L2"
    L3 = "L3"
    L4 = "L4"
    L5 = "L5"
    L6 = "L6"
    L7 = "L7"


class MemoryType(str, Enum):
    """Logical memory types (Phase 4), mapped onto the existing tier model.

    These are a *convention layer* over ``MemoryTier`` + tags — no new storage
    engine and no new ``MemoryTier`` member (which would break existing callers).
    """
    SHORT_TERM = "short_term"
    EPISODIC = "episodic"
    SEMANTIC = "semantic"
    PROCEDURAL = "procedural"
    IDENTITY = "identity"


# MemoryType -> (tier, tag). See docs/MEMORY-SYSTEM-DESIGN.md §4.
_TYPE_MAP: Dict[MemoryType, tuple] = {
    MemoryType.SHORT_TERM: (MemoryTier.SHORT_TERM, "short_term"),
    MemoryType.EPISODIC: (MemoryTier.MID_TERM, "episodic"),
    MemoryType.SEMANTIC: (MemoryTier.LONG_TERM, "semantic"),
    MemoryType.PROCEDURAL: (MemoryTier.LONG_TERM, "procedural"),
    MemoryType.IDENTITY: (MemoryTier.PERSISTENT, "identity"),
}

#: Bound on the in-memory entry cache (R1 follow-up fix, 2026-11-27).
#:
#: ``_entries`` used to hold every persisted row in memory: ~1KB per entry,
#: ~12MB at 11,653 entries, projecting to ~190MB at 100k rows. The cap
#: bounds the cache to ~4MB. ``_entries`` is now an LRU cache over the
#: SQLite store, not the authoritative copy: eviction only drops the cached
#: entry (the persisted row stays), and ``recall`` reloads a missed entry
#: from the store on demand, so a stored memory stays retrievable.
#: Eviction only happens when the backing store offers a single-entry
#: ``load`` (the default ``MemoryStore`` does); backends without it keep
#: the old unbounded behaviour rather than silently losing recall.
_MAX_ENTRIES = 4096

#: 当前 Space 上下文（服务端校验后由调用方设置，如聊天会话的 Bot
#: 所属 Space）。显式 space_id 参数优先于上下文；两者皆无 =
#: global_legacy 桶（fail-closed，不进任何 Space）。
_space_context: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar(
    "jarvis_memory_space_id", default=None
)


@contextlib.contextmanager
def memory_space_context(space_id: Optional[str]) -> Iterator[None]:
    """在上下文内把 kernel 读写绑定到 ``space_id``（None/'' = legacy 桶）。"""
    token = _space_context.set(judged_identity(space_id))
    try:
        yield
    finally:
        _space_context.reset(token)


def current_memory_space_id() -> Optional[str]:
    """当前上下文 Space；None = 无 Space 上下文。"""
    return _space_context.get()


def _resolve_space(space_id: Optional[str]) -> str:
    """解析一次调用的 Space：显式参数 > 上下文 > ''（global_legacy）。"""
    if space_id is not None:
        if isinstance(space_id, str) and not space_id.strip():
            return ""
        judged = judged_identity(space_id)
        if judged is None:
            raise ValueError("invalid memory space")
        return judged
    return judged_identity(_space_context.get()) or ""


def _key_hash(tier: MemoryTier, key: str, space_id: str) -> str:
    """主键：legacy 沿用存量 ``tier:key``；Space 内加 Space 前缀，
    同 key 在不同 Space 互不覆盖、互不可见。"""
    if space_id:
        return f"space:{space_id}:{tier.value}:{key}"
    return f"{tier.value}:{key}"


def _entry_visible(entry: "MemoryEntry", resolved_space: str, now: datetime) -> bool:
    """条目对一次已解析 Space 的调用是否可见。

    精确相等 fail-closed：跨 Space 与 global_legacy 互不可见；
    legacy 桶内逾期（登记满 30 天未认领）默认不可见。
    """
    if (judged_identity(entry.space_id) or "") != resolved_space:
        return False
    if resolved_space:
        return True
    return legacy_visible("", entry.legacy_registered_at, now=now)


@dataclass
class MemoryEntry:
    """A single memory entry with scope and tier information."""
    id: str
    key: str
    value: Any
    tier: MemoryTier
    scope: MemoryScope
    created_at: datetime
    expires_at: Optional[datetime]
    tags: Set[str] = field(default_factory=set)
    correlation_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    access_count: int = 0
    last_accessed: Optional[datetime] = None
    provenance: Optional[Dict[str, Any]] = None  # consolidation lineage (source ids)
    #: B-11 Space 归属：'' = global_legacy（归属未定，不进任何 Space，
    #: 带 Space 上下文读不到）；非空 = 只属于该 Space（global 只代表
    #: 当前 Space 内共享，非跨公司）。生产调用必须带 space_id 或处于
    #: memory_space_context 内；两者皆无时落 global_legacy 桶，
    #: 绝不落进某个 Space、也绝不跨 Space 可见（fail-closed）。
    space_id: str = ""
    #: global_legacy 清单登记时刻；登记后 30 天未认领默认不可见
    #: （旧口径也不显示），数据保留、认领后恢复（Hughes 2026-12-18 裁定）。
    legacy_registered_at: Optional[datetime] = None


@dataclass
class MemoryCompression:
    """Result of consolidating multiple entries into a single summary entry.

    ``source_ids`` is the provenance lineage: the ids of the entries that were
    compressed away. The target entry can be retrieved via ``target_key`` at
    ``target_tier``.
    """
    source_ids: List[str]
    source_tier: MemoryTier
    target_tier: MemoryTier
    target_key: str
    target_id: str
    source_count: int
    value: Any


# Tier promotion order (fast/volatile -> slow/durable).
_TIER_ORDER: List[MemoryTier] = [
    MemoryTier.SHORT_TERM,
    MemoryTier.MID_TERM,
    MemoryTier.LONG_TERM,
    MemoryTier.PERSISTENT,
]


def _default_summarizer(entries: List[MemoryEntry]) -> Any:
    """Default lossless consolidator.

    Packs every source entry's key/value/scope/tags into an inspectable dict so
    no information is dropped. This is a *lossless* consolidation (N entries ->
    1 entry), not a semantic summary — inject a custom ``summarizer`` (e.g. an
    LLM callable) for genuine semantic compression.
    """
    # 无损打包单出口在 sleep.pack_items（compress 与睡眠整理共用，
    # 旧手写打包已删，不留第二实现）。
    return pack_items([
        {"key": e.key, "value": e.value, "scope": e.scope.value,
         "tags": e.tags}
        for e in entries
    ])


def _tier_ttl(tier: MemoryTier) -> timedelta:
    """Default time-to-live for a tier (mirrors ``store`` default expiry)."""
    return {
        MemoryTier.SHORT_TERM: timedelta(minutes=5),
        MemoryTier.MID_TERM: timedelta(hours=1),
        MemoryTier.LONG_TERM: timedelta(days=1),
        MemoryTier.PERSISTENT: timedelta(days=30),
    }[tier]


def auto_cleanup() -> Dict[str, int]:
    """Evict expired entries from the canonical memory kernel.

    Delegates to ``MemoryKernel.auto_cleanup``. The previous module-level
    implementation routed through a ``MemoryTierManager`` singleton whose
    per-tier dicts nothing ever populated, so it returned all-zero forever and
    left every expired row in place -- a silent no-op reported as success.
    """
    return get_memory_kernel().auto_cleanup()


def _entry_to_row(entry: MemoryEntry, key_hash: str) -> Dict[str, Any]:
    """把一条 MemoryEntry 序列化为持久化字段字典（约定见 store.py docstring）。"""
    return {
        "key_hash": key_hash,
        "entry_id": entry.id,
        "key": judged_text(entry.key, "key", cap=1000),
        "value": json.dumps(entry.value, ensure_ascii=False, default=str),
        "tier": judged_enum(entry.tier, MemoryTier, "tier").value,
        "scope": judged_enum(entry.scope, MemoryScope, "scope").value,
        "created_at": entry.created_at.isoformat(),
        "expires_at": entry.expires_at.isoformat() if entry.expires_at else None,
        "tags": json.dumps(sorted(judged_str_list(entry.tags))),
        "correlation_id": entry.correlation_id,
        "access_count": judged_access_count(entry.access_count),
        "last_accessed": entry.last_accessed.isoformat() if entry.last_accessed else None,
        "provenance": json.dumps(judged_metadata(entry.provenance)) if entry.provenance else None,
        "space_id": judged_identity(entry.space_id) or "",
        "legacy_registered_at": (
            entry.legacy_registered_at.isoformat()
            if entry.legacy_registered_at else None
        ),
    }


def _entry_from_row(row: Dict[str, Any]) -> MemoryEntry:
    """从持久化字段字典重建一条 MemoryEntry。"""
    def _load(value: Any) -> Any:
        return json.loads(value) if isinstance(value, str) and value else None

    return MemoryEntry(
        id=judged_text(row["entry_id"], "id", cap=256),
        key=judged_text(row["key"], "key", cap=1000),
        value=_load(row["value"]),
        tier=judged_enum(row["tier"], MemoryTier, "tier"),
        scope=judged_enum(row["scope"], MemoryScope, "scope"),
        created_at=datetime.fromisoformat(row["created_at"]),
        expires_at=datetime.fromisoformat(row["expires_at"]) if row["expires_at"] else None,
        tags=set(judged_str_list(_load(row["tags"]))),
        correlation_id=judged_text_or_none(row["correlation_id"], cap=256) or "",
        access_count=judged_access_count(row["access_count"]),
        last_accessed=datetime.fromisoformat(row["last_accessed"]) if row["last_accessed"] else None,
        provenance=(judged_metadata(_load(row["provenance"]))
                    if isinstance(_load(row["provenance"]), dict) else None),
        space_id=judged_identity(row.get("space_id")) or "",
        legacy_registered_at=(
            datetime.fromisoformat(row["legacy_registered_at"])
            if row.get("legacy_registered_at") else None
        ),
    )


@dataclass
class MemoryKernel(Kernel):
    """Complete Memory Kernel implementation.

    持久化：``db_path=None`` 时走默认落盘路径（env ``MEMORY_DB_PATH``，兜底
    ``data/memory_store.db``；安装版为 ``%LOCALAPPDATA%\\Jarvis\\data``），
    跨进程重启保留记忆；传 ``":memory:"`` 为纯内存（测试隔离用）。
    """

    _entries: Dict[str, MemoryEntry] = field(default_factory=dict, init=False)
    _lock: threading.RLock = field(default_factory=threading.RLock)
    db_path: Optional[str] = None
    backend: Optional[Any] = field(default=None, repr=False)
    #: 时序图谱库路径；None 时按 env MEMORY_GRAPH_DB_PATH > 条目库同目录
    #: memory_graph.relate > ":memory:"（条目库为 :memory: 时）派生。
    #: 图谱懒打开：构造 kernel 不导入 Graphiti、不打开图谱库。
    graph_db_path: Optional[str] = None
    _store: Optional[Any] = field(default=None, init=False, repr=False)
    _graph: Optional[TemporalFactGraph] = field(
        default=None, init=False, repr=False
    )

    def __post_init__(self) -> None:
        self.lifecycle = KernelLifecycle.UNINITIALIZED
        # Phase 4: injectable backend. When ``backend`` is None (default) this
        # reproduces historical behaviour byte-for-byte — a SQLite MemoryStore
        # at ``db_path`` (with the same env/default path resolution).
        self._store = self.backend if self.backend is not None else MemoryStore(db_path=self.db_path)
        self._load_persisted()

    def _load_persisted(self) -> None:
        """启动时从持久化后端重建 ``_entries``（坏条目诚实跳过，不拖垮启动）。"""
        with self._lock:
            for row in self._store.load_all():
                try:
                    self._entries[row["key_hash"]] = _entry_from_row(row)
                except Exception:
                    continue
            # 启动即按 cap 修剪（load_all 按落盘顺序返回，头部最旧）。
            self._evict_to_cap()

    def _touch_entry(self, key_hash: str) -> None:
        """Mark ``key_hash`` as most recently used (LRU touch).

        ``_entries`` is insertion-ordered, so moving an entry to the end
        marks it newest. The caller must hold ``self._lock``.
        """
        entry = self._entries.pop(key_hash, None)
        if entry is not None:
            self._entries[key_hash] = entry

    def _evict_to_cap(self) -> None:
        """Evict least-recently-used entries until the cache fits the cap.

        Eviction only drops the cached copy; the persisted row stays in the
        store and ``recall`` reloads it on demand. When the backing store
        offers no single-entry ``load``, eviction is skipped entirely --
        correctness (recall) outranks the bound. The caller must hold
        ``self._lock``.
        """
        if getattr(self._store, "load", None) is None:
            return
        while len(self._entries) > _MAX_ENTRIES:
            oldest = next(iter(self._entries), None)
            if oldest is None:
                break
            self._entries.pop(oldest, None)

    def _refill_from_store(
        self,
        key: str,
        allowed_tiers: set[MemoryTier] | None,
        space_id: str = "",
    ) -> list[MemoryEntry]:
        """Load one entry per candidate tier from the backing store.

        Cache-miss refill for ``recall``: tries each tier's ``key_hash``
        (``f"{tier}:{key}"``) via the store's single-entry ``load``. Returns
        the loaded entries (unfiltered; the caller applies the same
        expiry/scope/tag filters as the in-memory scan). A store without
        ``load`` yields nothing. The caller must hold ``self._lock``.
        """
        load = getattr(self._store, "load", None)
        if load is None:
            return []
        tiers = (
            list(allowed_tiers)
            if allowed_tiers is not None
            else list(MemoryTier)
        )
        refilled: list[MemoryEntry] = []
        for tier in tiers:
            try:
                row = load(_key_hash(tier, key, space_id))
            except Exception:
                continue
            if row is None:
                continue
            try:
                refilled.append(_entry_from_row(row))
            except Exception:
                continue
        return refilled

    @kernel_action("memory.store")
    def store(
        self,
        key: str,
        value: Any,
        tier: MemoryTier = MemoryTier.MID_TERM,
        scope: MemoryScope = MemoryScope.L1,
        tags: Optional[Set[str]] = None,
        ttl: Optional[timedelta] = None,
        space_id: Optional[str] = None,
    ) -> MemoryEntry:
        """Store a memory entry.

        ``space_id``：生产调用必须显式带 Space 或处于
        :func:`memory_space_context` 内；无 Space 上下文落
        global_legacy 桶（登记时刻 = 本次写入，30 天内可认领，
        逾期默认不可见、绝不自动删除），不进任何 Space。
        """
        key = judged_text(key, "key", cap=1000)
        tier = judged_enum(tier, MemoryTier, "tier")
        scope = judged_enum(scope, MemoryScope, "scope")
        tags = set(judged_str_list(tags))
        with self._lock:
            expires_at = None
            if ttl is not None:
                from src.common.ttl_value import judged_ttl_timedelta

                judged_ttl = judged_ttl_timedelta(ttl)
                if judged_ttl is None:
                    raise ValueError(
                        "memory ttl must be finite TTL seconds")
                expires_at = utc_now() + judged_ttl
            elif tier == MemoryTier.SHORT_TERM:
                expires_at = utc_now() + timedelta(minutes=5)
            elif tier == MemoryTier.MID_TERM:
                expires_at = utc_now() + timedelta(hours=1)
            elif tier == MemoryTier.LONG_TERM:
                expires_at = utc_now() + timedelta(days=1)
            elif tier == MemoryTier.PERSISTENT:
                # PERSISTENT is defined as "> 30 days" (see MemoryTier). A
                # 30-day expiry would delete it exactly at that boundary and
                # make the *most* durable tier the first to vanish, so
                # persistent memory carries no automatic expiry.
                expires_at = None

            resolved_space = _resolve_space(space_id)
            entry = MemoryEntry(
                id=str(uuid.uuid4())[:8],
                key=key,
                value=value,
                tier=tier,
                scope=scope,
                created_at=utc_now(),
                expires_at=expires_at,
                tags=tags,
                space_id=resolved_space,
                legacy_registered_at=utc_now() if not resolved_space else None,
            )

            # Store in appropriate tier. Pop-then-insert moves the key to the
            # end (LRU touch); eviction runs after a successful persist.
            key_hash = _key_hash(tier, key, resolved_space)
            previous = self._entries.pop(key_hash, None)
            self._entries[key_hash] = entry

            # 写穿落盘（跨进程重启保留记忆）。失败时把内存态回滚到写之前：
            # 否则"调用方收到失败、但内存里却认为已记住"，重启前后行为不一致。
            try:
                self._store.persist(_entry_to_row(entry, key_hash))
            except Exception:
                self._entries.pop(key_hash, None)
                if previous is not None:
                    self._entries[key_hash] = previous
                raise
            self._evict_to_cap()

            return entry

    def recall(
        self,
        key: str,
        scope: MemoryScope = MemoryScope.L1,
        tier_filter: Optional[List[MemoryTier]] = None,
        tags: Optional[Set[str]] = None,
        space_id: Optional[str] = None,
    ) -> Optional[MemoryEntry]:
        """Recall a memory entry by key.

        *tier_filter* selects which tiers are eligible. It may be:
          - ``None``                -> any tier,
          - a single ``MemoryTier`` -> only that tier,
          - a list/set/tuple        -> only the listed tiers.
        This makes same-key entries stored in different tiers independently
        recallable (the previous ``key_hash`` computation here was dead
        code that never filtered by tier).

        Expired entries (``expires_at <= now``) are never returned: a ``ttl``
        is enforced on read, not merely by an explicit ``auto_cleanup``.

        recall-check 20261228: shadow spellings of the key/tags
        (fullwidth/case/combining) recall the same entry -- exact
        key matches still win over shadow matches -- tampered rows
        never crash recall, and a garbage/future created stamp
        never wins by forgery.
        """
        judged_key = judged_text_or_none(key, cap=1000)
        if judged_key is None:
            return None
        key = judged_key
        scope = judged_recall_enum(scope, MemoryScope)
        if scope is None:
            return None
        # Garbage tag filter fails closed, never widens to
        # unfiltered (recall-check-b).
        folded_tags = judged_recall_tags(tags) \
            if tags is not None else None
        if tags is not None and folded_tags is None:
            return None
        resolved_space = _resolve_space(space_id)
        with self._lock:
            now = utc_now()
            now_aware = judged_recall_moment(now)
            # Normalize tier_filter into a set of admissible tiers (or None).
            # Exact containers only: an evil list __iter__ hook crashed
            # recall (recall-check probe); garbage items never widen.
            allowed_tiers: Optional[Set[MemoryTier]] = None
            if tier_filter is not None:
                if type(tier_filter) in (list, tuple, set, frozenset):
                    raw = list(tier_filter)[:100]
                elif type(tier_filter) in (MemoryTier, str):
                    raw = [tier_filter]
                else:
                    return None
                allowed_tiers = set()
                for item in raw:
                    tier = judged_recall_enum(item, MemoryTier)
                    if tier is not None:
                        allowed_tiers.add(tier)

            def _admissible(entry: Any) -> bool:
                if type(entry) is not MemoryEntry:
                    return False
                if type(entry.key) is not str or \
                        type(entry.tier) is not MemoryTier:
                    return False
                if entry.key != key and \
                        recall_fold(entry.key) != recall_fold(key):
                    return False
                if not _entry_visible(entry, resolved_space, now):
                    return False
                if entry.expires_at is not None:
                    expires = judged_recall_moment(entry.expires_at)
                    if expires is None or expires <= now_aware:
                        return False
                if allowed_tiers is not None and \
                        entry.tier not in allowed_tiers:
                    return False
                if not self._scope_matches(entry.scope, scope):
                    return False
                if folded_tags is not None:
                    entry_tags = {recall_fold(tag) for tag in
                                  judged_str_list(entry.tags)}
                    if not folded_tags.issubset(entry_tags):
                        return False
                return True

            candidates: List[MemoryEntry] = [
                entry for entry in list(self._entries.values())[:100000]
                if _admissible(entry)
            ]

            if not candidates:
                # Cache miss: refill from the backing store (an evicted
                # entry's persisted row is still there). Apply the same
                # filters as the in-memory scan.
                candidates = [
                    entry for entry in self._refill_from_store(
                        key, allowed_tiers, resolved_space)
                    if _admissible(entry)
                ]

            if not candidates:
                return None

            # Exact key spelling wins over shadow spellings; among
            # peers the most recently created wins, with garbage or
            # far-future stamps read as epoch (never forged newest).
            exact = [e for e in candidates if e.key == key]
            pool = exact or candidates

            def _created(entry: MemoryEntry):
                moment = judged_recall_moment(entry.created_at)
                if moment is None or moment > now_aware:
                    from datetime import timezone as _tz
                    return datetime.min.replace(tzinfo=_tz.utc)
                return moment

            chosen = max(pool, key=_created)
            chosen.access_count = judged_access_count(chosen.access_count) + 1
            chosen.last_accessed = utc_now()
            # Cache the chosen entry (a refilled one lands here; an
            # in-memory hit is touched) so a repeat recall is a cache hit.
            key_hash = _key_hash(chosen.tier, chosen.key, chosen.space_id)
            if key_hash not in self._entries:
                self._entries[key_hash] = chosen
                self._evict_to_cap()
            else:
                self._touch_entry(key_hash)
            return chosen

    # ------------------------------------------------------------------ #
    # Phase 4 — typed memory convenience layer (additive; design §4)
    # ------------------------------------------------------------------ #
    def remember(
        self,
        memory_type: MemoryType,
        key: str,
        value: Any,
        scope: MemoryScope = MemoryScope.L1,
        tags: Optional[Set[str]] = None,
        ttl: Optional[timedelta] = None,
        space_id: Optional[str] = None,
    ) -> MemoryEntry:
        """Store an entry under a logical memory type (tier+tag convention)."""
        judged_type = judged_recall_enum(memory_type, MemoryType)
        if judged_type is None:
            raise ValueError("invalid memory type")
        tier, tag = _TYPE_MAP[judged_type]
        merged = set(judged_str_list(tags)) | {tag}
        return self.store(
            key, value, tier=tier, scope=scope, tags=merged, ttl=ttl,
            space_id=space_id,
        )

    def recall_type(
        self,
        memory_type: MemoryType,
        key: str,
        scope: MemoryScope = MemoryScope.L1,
        space_id: Optional[str] = None,
    ) -> Optional[MemoryEntry]:
        """Recall an entry stored via ``remember`` for the same memory type."""
        judged_type = judged_recall_enum(memory_type, MemoryType)
        if judged_type is None:
            return None
        tier, tag = _TYPE_MAP[judged_type]
        entry = self.recall(key, scope=scope, tier_filter=[tier], space_id=space_id)
        if entry is None or recall_fold(tag) not in {
                recall_fold(t) for t in judged_str_list(entry.tags)}:
            return None
        return entry

    def _scope_matches(self, entry_scope: MemoryScope, query_scope: MemoryScope) -> bool:
        """Check if entry scope satisfies query scope constraint."""
        scope_order = {s: i for i, s in enumerate(MemoryScope)}
        entry_judged = judged_recall_enum(entry_scope, MemoryScope)
        query_judged = judged_recall_enum(query_scope, MemoryScope)
        if entry_judged is None or query_judged is None:
            return False
        return scope_order[entry_judged] >= scope_order[query_judged]

    def scope_filter(
        self,
        query_scope: MemoryScope,
        max_access_count: Optional[int] = None,
        min_age: Optional[timedelta] = None,
        max_age: Optional[timedelta] = None,
        space_id: Optional[str] = None,
    ) -> List[MemoryEntry]:
        """Filter memory entries by scope and optional criteria.

        *min_age* keeps entries **at least** that old; *max_age* keeps entries
        **at most** that old. (Those two comparisons used to run the wrong way
        round -- ``min_age`` returned only entries *younger* than the bound and
        ``max_age`` only *older* ones, the exact inverse of the names.) Expired
        entries are excluded, consistent with ``recall``.
        """
        query_scope = judged_recall_enum(query_scope, MemoryScope)
        if query_scope is None:
            return []
        if max_access_count is not None and (
                type(max_access_count) is not int
                or max_access_count < 0):
            return []
        for age in (min_age, max_age):
            # Exact timedelta only, non-negative; a huge age is
            # clamped below instead of overflowing now-age
            # (recall-check-b: tampered rows/ages crashed here).
            if age is not None and (
                    type(age) is not timedelta
                    or age < timedelta(0)):
                return []
        with self._lock:
            now = utc_now()
            now_aware = judged_recall_moment(now)
            resolved_space = _resolve_space(space_id)
            max_age_delta = timedelta(days=36500)
            results = []
            for entry in list(self._entries.values())[:100000]:
                if type(entry) is not MemoryEntry:
                    continue
                if not self._scope_matches(entry.scope, query_scope):
                    continue
                if entry.expires_at is not None:
                    expires = judged_recall_moment(entry.expires_at)
                    if expires is None or expires <= now_aware:
                        continue
                if not _entry_visible(entry, resolved_space, now):
                    continue
                if max_access_count is not None and \
                        judged_access_count(entry.access_count) \
                        > max_access_count:
                    continue
                created = judged_recall_moment(entry.created_at)
                if min_age is not None and (
                        created is None or created > now_aware
                        or now_aware - created
                        < min(min_age, max_age_delta)):
                    continue
                if max_age is not None and (
                        created is None or created > now_aware
                        or now_aware - created
                        > min(max_age, max_age_delta)):
                    continue
                results.append(entry)
            epoch = datetime.min.replace(tzinfo=timezone.utc)
            return sorted(
                results,
                key=lambda e: judged_recall_moment(e.created_at)
                if judged_recall_moment(e.created_at) is not None
                and judged_recall_moment(e.created_at) <= now_aware
                else epoch,
                reverse=True)

    def stats(self, space_id: Optional[str] = None) -> Dict[str, Any]:
        """Get memory kernel statistics for one Space (default legacy bucket).

        只统计本次解析 Space 内可见条目：跨 Space 条目数不泄露。
        """
        resolved_space = _resolve_space(space_id)
        with self._lock:
            now = utc_now()
            by_tier = {}
            by_scope = {}
            total_access = 0
            visible = [
                e for e in self._entries.values()
                if _entry_visible(e, resolved_space, now)
            ]

            for entry in visible:
                try:
                    tier_name = judged_enum(entry.tier, MemoryTier, "tier").value
                    scope_name = judged_enum(entry.scope, MemoryScope, "scope").value
                except ValueError:
                    continue
                by_tier[tier_name] = by_tier.get(tier_name, 0) + 1
                by_scope[scope_name] = by_scope.get(scope_name, 0) + 1
                total_access += judged_access_count(entry.access_count)

            return {
                "total_entries": len(visible),
                "by_tier": by_tier,
                "by_scope": by_scope,
                "total_access_count": total_access,
                "avg_access_per_entry": total_access / len(visible) if visible else 0,
                "space_id": resolved_space,
                "space_scope": "space" if resolved_space else "global_legacy",
                # 图谱状态只报包在位/是否已打开，不为计数触发懒打开；
                # 真计数走 graph_counts()（前端记忆面单通道消费）。
                "graph": self.graph_status(),
            }

    # ------------------------------------------------------------------ #
    # 时序知识图谱（Graphiti[relate] 嵌入后端，唯一权威下增强）
    # ------------------------------------------------------------------ #
    def _graph_backend(self) -> TemporalFactGraph:
        if self._graph is None:
            with self._lock:
                if self._graph is None:
                    self._graph = TemporalFactGraph(self._resolve_graph_path())
        return self._graph

    def _resolve_graph_path(self) -> str:
        if self.graph_db_path:
            return self.graph_db_path
        import os

        env_path = (os.environ.get(GRAPH_DB_ENV) or "").strip()
        if env_path:
            return env_path
        if self.db_path == ":memory:":
            return ":memory:"
        store_path = getattr(self._store, "_db_path", None) or self.db_path
        if store_path and store_path != ":memory:":
            return os.path.join(
                os.path.dirname(os.path.abspath(store_path)),
                "memory_graph.relate",
            )
        return ":memory:"

    def graph_status(self) -> Dict[str, Any]:
        """图谱后端状态（不导入 Graphiti、不打开库）：available/opened。"""
        if self._graph is not None:
            return self._graph.status()
        # 未构造门面前也如实报包在位与将用路径，不假装已打开。
        return TemporalFactGraph(self._resolve_graph_path()).status()

    def graph_counts(
        self, space_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """本 Space 实体/事实/生效事实计数（打开图谱后端）。"""
        resolved_space = _resolve_space(space_id)
        return self._graph_backend().counts(resolved_space=resolved_space)

    def store_fact(
        self,
        subject: str,
        relation: str,
        object_: str,
        *,
        fact: Optional[str] = None,
        valid_from: Optional[datetime] = None,
        valid_to: Optional[datetime] = None,
        space_id: Optional[str] = None,
    ) -> TemporalFact:
        """写一条时序事实（实体—关系—实体 + 生效区间）。

        Space 语义与条目面一致：显式 space_id > 上下文 > global_legacy
        桶，跨 Space 互不可见（fail-closed）。后端未装/打不开时抛
        GraphBackendUnavailableError，不静默降级。
        """
        resolved_space = _resolve_space(space_id)
        return self._graph_backend().store_fact(
            subject, relation, object_,
            resolved_space=resolved_space, fact=fact,
            valid_from=valid_from, valid_to=valid_to,
        )

    def recall_facts(
        self,
        *,
        subject: Optional[str] = None,
        relation: Optional[str] = None,
        as_of: Optional[datetime] = None,
        include_invalidated: bool = False,
        limit: int = 100,
        space_id: Optional[str] = None,
    ) -> List[TemporalFact]:
        """查本 Space 时序事实（默认只回 as_of 时刻生效中的）。"""
        resolved_space = _resolve_space(space_id)
        return self._graph_backend().recall_facts(
            resolved_space=resolved_space, subject=subject,
            relation=relation, as_of=as_of,
            include_invalidated=include_invalidated, limit=limit,
        )

    def invalidate_fact(
        self,
        fact_id: str,
        *,
        valid_to: Optional[datetime] = None,
        space_id: Optional[str] = None,
    ) -> Optional[TemporalFact]:
        """收口一条事实的生效区间；跨 Space/不存在返回 None。"""
        resolved_space = _resolve_space(space_id)
        return self._graph_backend().invalidate_fact(
            fact_id, resolved_space=resolved_space, valid_to=valid_to
        )

    @kernel_action("memory.compress")
    def compress(
        self,
        source_tier: MemoryTier = MemoryTier.SHORT_TERM,
        target_tier: Optional[MemoryTier] = None,
        scope: MemoryScope = MemoryScope.L1,
        summarizer: Optional[Callable[[List[MemoryEntry]], Any]] = None,
        max_entries: Optional[int] = None,
        older_than: Optional[timedelta] = None,
        target_key: Optional[str] = None,
        space_id: Optional[str] = None,
    ) -> Optional[MemoryCompression]:
        """Consolidate ``source_tier`` entries into a single summary at ``target_tier``.

        Compression = tier promotion: many entries in a fast, volatile tier are
        packed (or, with a custom ``summarizer``, semantically summarized) into
        one entry in a slower, longer-lived tier. Source entries are removed and
        their ids recorded as provenance on the target entry.

        Scope safety: consolidation only ever merges entries of *the same*
        scope (``scope``, default L1). Mixing scopes would leak higher-scope
        content to lower-scope recall, so it is deliberately forbidden here.

        Returns ``None`` (honest "nothing to do") when there are no candidates
        or when ``source_tier`` has no higher tier to promote into.
        """
        source_tier = judged_enum(source_tier, MemoryTier, "tier")
        scope = judged_enum(scope, MemoryScope, "scope")
        if target_tier is not None:
            target_tier = judged_enum(target_tier, MemoryTier, "tier")
        if older_than is not None and not isinstance(older_than, timedelta):
            raise ValueError("invalid memory older_than")
        if summarizer is not None and not callable(summarizer):
            raise ValueError("invalid memory summarizer")
        target_key = judged_text_or_none(target_key, cap=1000)
        if target_tier is None:
            idx = _TIER_ORDER.index(source_tier)
            if idx + 1 >= len(_TIER_ORDER):
                return None  # PERSISTENT has nowhere to promote
            target_tier = _TIER_ORDER[idx + 1]

        with self._lock:
            now = utc_now()
            resolved_space = _resolve_space(space_id)
            candidates = [
                e for e in self._entries.values()
                if e.tier == source_tier
                and e.scope == scope
                and _entry_visible(e, resolved_space, now)
                and (older_than is None or (e.created_at is not None and e.created_at <= now - older_than))
            ]
            # Newest first, then cap.
            candidates.sort(key=lambda e: e.created_at, reverse=True)
            if max_entries is not None:
                if type(max_entries) is int and max_entries <= 0:
                    return None
                candidates = candidates[:judged_limit(max_entries, default=0)]

            if not candidates:
                return None

            fn = summarizer or _default_summarizer
            value = fn(candidates)

            source_ids = [e.id for e in candidates]
            key = target_key or f"consolidated:{source_tier.value}:{len(source_ids)}"

            entry = MemoryEntry(
                id=str(uuid.uuid4())[:8],
                key=key,
                value=value,
                tier=target_tier,
                scope=scope,
                created_at=now,
                expires_at=now + _tier_ttl(target_tier),
                tags={"consolidated"},
                provenance={
                    "consolidated_from": source_ids,
                    "source_tier": source_tier.value,
                    "count": len(source_ids),
                },
                space_id=resolved_space,
                legacy_registered_at=now if not resolved_space else None,
            )

            # Store the target, then remove the compressed-away sources.
            target_key_hash = _key_hash(target_tier, key, resolved_space)
            previous_target = self._entries.get(target_key_hash)
            removed = {
                _key_hash(e.tier, e.key, e.space_id): self._entries.pop(
                    _key_hash(e.tier, e.key, e.space_id), None
                )
                for e in candidates
            }
            self._entries[target_key_hash] = entry

            # 落盘：写入合并后的 target，删除被合并的 source。失败时整体回滚，
            # 绝不出现"内存里已合并、库里还是旧的分条记忆"的撕裂状态。
            try:
                self._store.persist(_entry_to_row(entry, target_key_hash))
                for e in candidates:
                    self._store.delete(_key_hash(e.tier, e.key, e.space_id))
            except Exception:
                if previous_target is None:
                    self._entries.pop(target_key_hash, None)
                else:
                    self._entries[target_key_hash] = previous_target
                for key_hash, old in removed.items():
                    if old is not None:
                        self._entries[key_hash] = old
                raise

            return MemoryCompression(
                source_ids=source_ids,
                source_tier=source_tier,
                target_tier=target_tier,
                target_key=key,
                target_id=entry.id,
                source_count=len(source_ids),
                value=value,
            )

    @kernel_action("memory.delete_by_key_prefix", system_actor=True)
    def delete_by_key_prefix(
        self, prefix: str, space_id: Optional[str] = None
    ) -> int:
        """按 key 前缀删除条目（内存 + 持久化同事务语义），返回删除条数。

        用于「删除画像 / 纠正记忆」的删穿：画像 SQLite 清空后，PERSISTENT
        副本也必须一起消失，否则 ``search_memory`` 仍能检索到已删除事实。
        """
        prefix = judged_text_or_none(prefix, cap=1000) or ""
        if not prefix:
            return 0
        resolved_space = _resolve_space(space_id)
        with self._lock:
            targets = [
                key_hash
                for key_hash, entry in self._entries.items()
                if (judged_text_or_none(entry.key, cap=1000) or "").startswith(prefix)
                and (judged_identity(entry.space_id) or "") == resolved_space
            ]
            if not targets:
                return 0
            removed = {
                key_hash: self._entries.pop(key_hash)
                for key_hash in targets
                if key_hash in self._entries
            }
            try:
                for key_hash in targets:
                    self._store.delete(key_hash)
            except Exception:
                # 与 auto_cleanup 一致：删库失败就还原内存，绝不假成功。
                self._entries.update(removed)
                raise
            return len(removed)

    @kernel_action("memory.delete_by_key", system_actor=True)
    def delete_by_key(self, key: str, space_id: Optional[str] = None) -> int:
        """精确删除单个 key（内存 + 持久化同事务语义），返回 0/1。

        与 ``delete_by_key_prefix`` 的区别是**不做前缀匹配**：
        ``profile:u:fact:city`` 与 ``profile:u:fact:city_code`` 必须互不影响。
        画像里「删除单条事实/偏好」走这里，「清空整份画像」才走前缀删。
        """
        key = judged_text_or_none(key, cap=1000) or ""
        if not key:
            return 0
        resolved_space = _resolve_space(space_id)
        with self._lock:
            target = next(
                (
                    key_hash
                    for key_hash, entry in self._entries.items()
                    if judged_text_or_none(entry.key, cap=1000) == key
                    and (judged_identity(entry.space_id) or "") == resolved_space
                ),
                None,
            )
            if target is None:
                return 0
            entry = self._entries.pop(target)
            try:
                self._store.delete(target)
            except Exception:
                # 与 auto_cleanup / 前缀删一致：删库失败就还原，绝不假成功。
                self._entries[target] = entry
                raise
            return 1

    @kernel_action("memory.auto_cleanup", system_actor=True)
    def auto_cleanup(self) -> Dict[str, int]:
        """Evict expired entries from every tier (memory and persistence).

        Walks the same ``_entries`` that ``store``/``recall`` use and deletes
        the matching persisted rows, so the returned per-tier counts are rows
        that are actually gone. ``PERSISTENT`` entries carry no expiry (see
        ``store``) and so are never evicted here.
        """
        with self._lock:
            now = utc_now()
            per_tier: Dict[str, int] = {t.value: 0 for t in MemoryTier}
            dead: List[str] = []
            for key_hash, entry in self._entries.items():
                if entry.expires_at is not None and entry.expires_at <= now:
                    dead.append(key_hash)
                    try:
                        per_tier[judged_enum(entry.tier, MemoryTier, "tier").value] += 1
                    except ValueError:
                        pass
            removed = {key_hash: self._entries.pop(key_hash, None) for key_hash in dead}
            try:
                for key_hash in dead:
                    self._store.delete(key_hash)
            except Exception:
                # 清理失败：把内存态还原，避免"内存里已删、库里还在"。
                for key_hash, old in removed.items():
                    if old is not None:
                        self._entries[key_hash] = old
                raise
            return per_tier

    # ------------------------------------------------------------------ #
    # 记忆睡眠整理（V3-V10 前五项之二，2026-12-19）
    # ------------------------------------------------------------------ #
    def space_ids(self) -> List[str]:
        """全部 Space 桶（含 '' legacy）；夜间作业逐桶跑，绝不跨桶合并。"""
        with self._lock:
            rows = self._store.load_all()
            return sorted({judged_identity(r.get("space_id")) or "" for r in rows if isinstance(r, dict)})

    @kernel_action("memory.sleep_consolidate", system_actor=True)
    def sleep_consolidate(
        self,
        space_id: Optional[str] = None,
        *,
        threshold: float = DEFAULT_SIMILARITY_THRESHOLD,
        max_entries: int = 2000,
    ) -> Dict[str, Any]:
        """夜间睡眠整理一个 Space 桶（精确隔离，跨 Space 绝不合并）。

        判定归 sleep.py 单出口（regex 分词 + numpy 余弦）；本方法只
        落盘：过期条目删除、近重复合并（保最新/高访问，来源进
        provenance）、重复偏好/决定沉淀为 persistent 条目、状态写
        ``sleep:last-run``（可经 delete_by_key 删除）。全量行整理
        （不只 LRU 缓存）；落盘失败整体回滚内存态，绝不假成功。
        """
        if isinstance(max_entries, bool) or not isinstance(max_entries, int) \
                or max_entries < 1:
            raise ValueError(f"max_entries 必须是正整数，实际 {max_entries!r}")
        resolved_space = _resolve_space(space_id)
        with self._lock:
            now = utc_now()
            run_id = str(uuid.uuid4())[:8]
            entries: List[MemoryEntry] = []
            bad_rows = 0
            for row in self._store.load_all():
                if str(row.get("space_id") or "") != resolved_space:
                    continue
                try:
                    entries.append(_entry_from_row(row))
                except Exception:
                    bad_rows += 1
            entries.sort(key=lambda e: e.created_at or now, reverse=True)
            entries = entries[:max_entries]
            scanned = len(entries)

            expired = [
                e for e in entries
                if e.expires_at is not None and e.expires_at <= now
                and e.key != "sleep:last-run"
            ]
            expired_ids = {e.id for e in expired}
            live = [e for e in entries if e.id not in expired_ids
                    and e.key != "sleep:last-run"]

            # 近重复聚类只在同 tier+scope 内（混 scope 会泄漏高 scope 内容）。
            to_delete: Dict[str, MemoryEntry] = {
                _key_hash(e.tier, e.key, e.space_id): e for e in expired
            }
            to_persist: Dict[str, MemoryEntry] = {}
            merged_clusters = 0
            merged_away = 0
            sedimented = 0
            groups: Dict[tuple, List[MemoryEntry]] = {}
            for entry in live:
                groups.setdefault((entry.tier, entry.scope), []).append(entry)
            for (tier, scope), group in groups.items():
                texts = [entry_text(e.value) for e in group]
                for cluster in duplicate_clusters(texts, threshold=threshold):
                    members = [group[i] for i in cluster]
                    members.sort(
                        key=lambda e: (e.access_count, e.created_at or now),
                        reverse=True,
                    )
                    canonical, duplicates = members[0], members[1:]
                    merged_clusters += 1
                    merged_away += len(duplicates)
                    pref = any(
                        is_preference_or_decision(e.key, sorted(e.tags))
                        for e in members
                    )
                    source_ids = [e.id for e in members]
                    if pref and tier is not MemoryTier.PERSISTENT:
                        # 重复偏好/决定沉淀：persistent 新条目承接，
                        # 全部来源删除，provenance 可追溯。
                        sedimented += 1
                        key = f"sleep:preference:{canonical.key}"
                        target = MemoryEntry(
                            id=str(uuid.uuid4())[:8],
                            key=key,
                            value=pack_items([
                                {"key": e.key, "value": e.value,
                                 "scope": e.scope.value, "tags": e.tags}
                                for e in members
                            ]),
                            tier=MemoryTier.PERSISTENT,
                            scope=scope,
                            created_at=now,
                            expires_at=None,
                            tags=set().union(*(e.tags for e in members))
                            | {"sleep-consolidated", "preference"},
                            provenance={
                                "consolidated_from": source_ids,
                                "sleep_run_id": run_id,
                                "kind": "preference_sediment",
                            },
                            space_id=resolved_space,
                            legacy_registered_at=(
                                now if not resolved_space else None
                            ),
                        )
                        to_persist[_key_hash(target.tier, target.key,
                                             resolved_space)] = target
                        for e in members:
                            to_delete[_key_hash(e.tier, e.key,
                                                e.space_id)] = e
                    else:
                        canonical.tags = set(canonical.tags) | {
                            "sleep-consolidated"
                        }
                        prior = []
                        if isinstance(canonical.provenance, dict):
                            prior = list(
                                canonical.provenance.get(
                                    "consolidated_from") or []
                            )
                        canonical.provenance = {
                            "consolidated_from": prior + [
                                e.id for e in duplicates
                            ],
                            "sleep_run_id": run_id,
                            "kind": "duplicate_merge",
                        }
                        canonical.access_count += sum(
                            e.access_count for e in duplicates
                        )
                        to_persist[_key_hash(canonical.tier, canonical.key,
                                             resolved_space)] = canonical
                        for e in duplicates:
                            to_delete[_key_hash(e.tier, e.key,
                                                e.space_id)] = e

            status = {
                "run_id": run_id,
                "ran_at": now.isoformat(),
                "space_scope": "space" if resolved_space else "global_legacy",
                "scanned": scanned,
                "expired_removed": len(expired),
                "merged_clusters": merged_clusters,
                "merged_away": merged_away,
                "preference_sedimented": sedimented,
                "bad_rows_skipped": bad_rows,
                "threshold": float(threshold),
            }
            status_entry = MemoryEntry(
                id=str(uuid.uuid4())[:8],
                key="sleep:last-run",
                value=status,
                tier=MemoryTier.PERSISTENT,
                scope=MemoryScope.L1,
                created_at=now,
                expires_at=None,
                tags={"sleep-status"},
                provenance={"sleep_run_id": run_id},
                space_id=resolved_space,
                legacy_registered_at=now if not resolved_space else None,
            )
            status_hash = _key_hash(
                status_entry.tier, status_entry.key, resolved_space
            )
            to_persist[status_hash] = status_entry
            # 同一 key_hash 既删又写时以写为准（沉淀目标与来源同名等）。
            for key_hash in list(to_persist):
                to_delete.pop(key_hash, None)

            snapshot = dict(self._entries)
            for key_hash in to_delete:
                self._entries.pop(key_hash, None)
            for key_hash, entry in to_persist.items():
                self._entries[key_hash] = entry
            try:
                for key_hash, entry in to_persist.items():
                    self._store.persist(_entry_to_row(entry, key_hash))
                for key_hash in to_delete:
                    self._store.delete(key_hash)
            except Exception:
                self._entries = snapshot
                raise
            self._evict_to_cap()
            return status

    def sleep_status(
        self, space_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """睡眠整理状态（计数 only，不摊记忆内容；Space 精确隔离）。"""
        resolved_space = _resolve_space(space_id)
        with self._lock:
            row = None
            load = getattr(self._store, "load", None)
            if load is not None:
                row = load(_key_hash(
                    MemoryTier.PERSISTENT, "sleep:last-run", resolved_space
                ))
            total = sum(
                1 for r in self._store.load_all()
                if str(r.get("space_id") or "") == resolved_space
            )
            if not row:
                return {
                    "ran": False,
                    "space_scope": (
                        "space" if resolved_space else "global_legacy"
                    ),
                    "total_entries": total,
                }
            try:
                entry = _entry_from_row(row)
                value = entry.value if isinstance(entry.value, dict) else {}
            except Exception:
                value = {}
            return {
                "ran": True,
                "space_scope": "space" if resolved_space else "global_legacy",
                "total_entries": total,
                "run_id": value.get("run_id"),
                "ran_at": value.get("ran_at"),
                "scanned": int(value.get("scanned") or 0),
                "expired_removed": int(value.get("expired_removed") or 0),
                "merged_clusters": int(value.get("merged_clusters") or 0),
                "merged_away": int(value.get("merged_away") or 0),
                "preference_sedimented": int(
                    value.get("preference_sedimented") or 0
                ),
                "bad_rows_skipped": int(value.get("bad_rows_skipped") or 0),
            }

    def clear(self, space_id: Optional[str] = None) -> None:
        """清空记忆条目（内存 + 持久化后端）。

        ``space_id=None`` 且无上下文 = 全清（重置会话/测试隔离的
        旧口径，系统级动作）；显式给 Space（含 '' legacy 桶）或
        处于 memory_space_context 内时只清该 Space，绝不跨 Space
        连带删除。身份/审计等其它 kernel 不受影响。
        """
        scoped = space_id is not None or _space_context.get() is not None
        resolved_space = _resolve_space(space_id)
        # 图谱事实与条目同属本 kernel 权威：先清图（失败则条目不动），
        # 再清条目。图谱未打开且为 :memory: 时必为空，不为清空触发导入；
        # 落盘图谱跨重启可能有事实，必须打开真删。
        graph = self._graph_backend()
        if graph.opened or graph.db_path != ":memory:":
            import os

            from src.kernels.memory.graph import graph_package_available

            if graph_package_available():
                if scoped:
                    graph.clear_space(resolved_space=resolved_space)
                else:
                    graph.clear_all()
            elif os.path.exists(graph.db_path):
                # 图谱库在盘上但后端包缺失：删不掉就如实失败，
                # 绝不报"已清空"却留事实。
                raise GraphBackendUnavailableError(
                    f"时序图谱库 {graph.db_path} 存在但 graphiti-core[relate] "
                    "未安装，无法清空图谱事实；条目未动。"
                )
        with self._lock:
            if not scoped:
                snapshot = dict(self._entries)
                self._entries.clear()
                try:
                    self._store.clear()
                except Exception:
                    # 清库失败：内存态还原，内存与库保持一致。
                    self._entries.update(snapshot)
                    raise
                return
            targets = [
                key_hash
                for key_hash, entry in self._entries.items()
                if (judged_identity(entry.space_id) or "") == resolved_space
            ]
            removed = {
                key_hash: self._entries.pop(key_hash) for key_hash in targets
            }
            try:
                for key_hash in targets:
                    self._store.delete(key_hash)
            except Exception:
                self._entries.update(removed)
                raise

    # ------------------------------------------------------------------ #
    # B-11 global_legacy 认领清单（kernel 域）
    # ------------------------------------------------------------------ #
    def list_global_legacy(self, limit: int = 200) -> List[Dict[str, Any]]:
        """认领清单：全部 global_legacy 条目（含逾期默认不可见的）。

        读持久化后端全量（缓存淘汰不影响清单完整性）；数据绝不
        因逾期被删除，逾期只影响旧口径默认可见性。
        """
        now = utc_now()
        items: List[Dict[str, Any]] = []
        with self._lock:
            rows = self._store.load_all()
        for row in rows:
            if judged_identity(row.get("space_id")):
                continue
            try:
                entry = _entry_from_row(row)
            except Exception:
                continue
            deadline = legacy_deadline(entry.legacy_registered_at)
            items.append({
                "kind": "kernel_entry",
                "id": entry.id,
                "key": entry.key,
                "value": entry.value,
                "tier": entry.tier.value,
                "scope": entry.scope.value,
                "tags": sorted(judged_str_list(entry.tags)),
                "created_at": entry.created_at.isoformat(),
                "space_id": "",
                "space_scope": "global_legacy",
                "legacy_registered_at": (
                    entry.legacy_registered_at.isoformat()
                    if entry.legacy_registered_at else None
                ),
                "claim_deadline": deadline.isoformat() if deadline else None,
                "overdue": not legacy_visible(
                    "", entry.legacy_registered_at, now=now
                ),
            })
        items.sort(key=lambda item: item["created_at"], reverse=True)
        return items[: max(1, judged_limit(limit, default=200))]

    @kernel_action("memory.claim_global_legacy", system_actor=True)
    def claim_global_legacy(self, entry_id: str, space_id: str) -> Optional[MemoryEntry]:
        """把一条 global_legacy 条目认领到 ``space_id``，恢复可见。

        只改归属不改内容；认领后按该 Space 隔离（其它 Space 与
        legacy 桶都读不到）。条目不存在或已认领返回 None。
        """
        target_space = judged_identity(space_id) or ""
        if not target_space:
            raise ValueError("认领必须指定目标 Space")
        with self._lock:
            found: Optional[MemoryEntry] = None
            old_hash: Optional[str] = None
            for key_hash, entry in self._entries.items():
                if entry.id == judged_text_or_none(entry_id, cap=256) and not judged_identity(entry.space_id):
                    found, old_hash = entry, key_hash
                    break
            if found is None:
                for row in self._store.load_all():
                    if judged_identity(row.get("space_id")):
                        continue
                    if judged_text_or_none(row.get("entry_id"), cap=256) == judged_text_or_none(entry_id, cap=256):
                        found = _entry_from_row(row)
                        old_hash = str(row["key_hash"])
                        break
            if found is None or old_hash is None:
                return None
            new_hash = _key_hash(found.tier, found.key, target_space)
            existing = self._entries.get(new_hash)
            if existing is not None and existing.id != found.id:
                # 目标 Space 已有同 tier:key：认领绝不静默覆盖。
                raise ValueError(
                    "目标 Space 已有同 key 记忆，认领会覆盖，已拒绝"
                )
            previous_space = found.space_id
            found.space_id = target_space
            cached = self._entries.pop(old_hash, None)
            previous_target = self._entries.get(new_hash)
            self._entries[new_hash] = found
            try:
                self._store.persist(_entry_to_row(found, new_hash))
                if new_hash != old_hash:
                    self._store.delete(old_hash)
            except Exception:
                found.space_id = previous_space
                self._entries.pop(new_hash, None)
                if previous_target is not None:
                    self._entries[new_hash] = previous_target
                if cached is not None:
                    self._entries[old_hash] = cached
                raise
            return found


# Global memory kernel instance
_global_kernel: Optional[MemoryKernel] = None
#: 冷会话构造并发化后可能多线程同时首次取内核；不加锁会各自开一个 sqlite
#: 内核实例（多份连接、互相覆盖初始化）。
_global_kernel_lock = threading.Lock()


def get_memory_kernel(db_path: Optional[str] = None) -> MemoryKernel:
    """Get or create the global memory kernel instance.

    ``db_path`` 仅在首次创建单例时生效（之后调用幂等忽略）；``None`` 走默认
    落盘路径。
    """
    global _global_kernel
    if _global_kernel is None:
        with _global_kernel_lock:
            if _global_kernel is None:
                _global_kernel = MemoryKernel(db_path=db_path)
                _global_kernel.initialize()  # 存在即 READY：构造完成即视为就绪
    return _global_kernel


def store_memory(
    key: str,
    value: Any,
    tier: MemoryTier = MemoryTier.MID_TERM,
    scope: MemoryScope = MemoryScope.L1,
    tags: Optional[Set[str]] = None,
    ttl: Optional[timedelta] = None,
    space_id: Optional[str] = None,
) -> MemoryEntry:
    """Store a memory entry (space_id/context 必带，见 MemoryKernel.store)."""
    return get_memory_kernel().store(
        key, value, tier, scope, tags, ttl, space_id=space_id
    )


def recall_memory(
    key: str,
    scope: MemoryScope = MemoryScope.L1,
    tier_filter: Optional[List[MemoryTier]] = None,
    tags: Optional[Set[str]] = None,
    space_id: Optional[str] = None,
) -> Optional[MemoryEntry]:
    """Recall a memory entry (跨 Space 读不到，见 MemoryKernel.recall)."""
    return get_memory_kernel().recall(
        key, scope, tier_filter, tags, space_id=space_id
    )


def filter_memory(
    query_scope: MemoryScope,
    max_access_count: Optional[int] = None,
    min_age: Optional[timedelta] = None,
    max_age: Optional[timedelta] = None,
    space_id: Optional[str] = None,
) -> List[MemoryEntry]:
    """Filter memory entries by scope within one Space."""
    return get_memory_kernel().scope_filter(
        query_scope, max_access_count, min_age, max_age, space_id=space_id
    )


def memory_stats(space_id: Optional[str] = None) -> Dict[str, Any]:
    """Get memory kernel statistics for one Space."""
    return get_memory_kernel().stats(space_id=space_id)


def compress_memory(
    source_tier: MemoryTier = MemoryTier.SHORT_TERM,
    target_tier: Optional[MemoryTier] = None,
    scope: MemoryScope = MemoryScope.L1,
    summarizer: Optional[Callable[[List[MemoryEntry]], Any]] = None,
    max_entries: Optional[int] = None,
    older_than: Optional[timedelta] = None,
    target_key: Optional[str] = None,
    space_id: Optional[str] = None,
) -> Optional[MemoryCompression]:
    """Consolidate entries across memory tiers (see ``MemoryKernel.compress``)."""
    return get_memory_kernel().compress(
        source_tier, target_tier, scope, summarizer, max_entries,
        older_than, target_key, space_id=space_id,
    )


def store_fact(
    subject: str,
    relation: str,
    object_: str,
    *,
    fact: Optional[str] = None,
    valid_from: Optional[datetime] = None,
    valid_to: Optional[datetime] = None,
    space_id: Optional[str] = None,
) -> TemporalFact:
    """写一条时序事实到图谱后端（space_id/context 必带，见 MemoryKernel.store_fact）。"""
    return get_memory_kernel().store_fact(
        subject, relation, object_, fact=fact,
        valid_from=valid_from, valid_to=valid_to, space_id=space_id,
    )


def recall_facts(
    *,
    subject: Optional[str] = None,
    relation: Optional[str] = None,
    as_of: Optional[datetime] = None,
    include_invalidated: bool = False,
    limit: int = 100,
    space_id: Optional[str] = None,
) -> List[TemporalFact]:
    """查本 Space 时序事实（跨 Space 读不到，见 MemoryKernel.recall_facts）。"""
    return get_memory_kernel().recall_facts(
        subject=subject, relation=relation, as_of=as_of,
        include_invalidated=include_invalidated, limit=limit,
        space_id=space_id,
    )


def sleep_consolidate_memory(
    space_id: Optional[str] = None,
    *,
    threshold: float = DEFAULT_SIMILARITY_THRESHOLD,
) -> Dict[str, Any]:
    """夜间睡眠整理一个 Space（见 ``MemoryKernel.sleep_consolidate``）。"""
    return get_memory_kernel().sleep_consolidate(
        space_id=space_id, threshold=threshold
    )


def memory_sleep_status(space_id: Optional[str] = None) -> Dict[str, Any]:
    """睡眠整理状态计数（见 ``MemoryKernel.sleep_status``）。"""
    return get_memory_kernel().sleep_status(space_id=space_id)
