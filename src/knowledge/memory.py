"""
Jarvis · 贾维斯 - Memory Layer
Integrates Mem0 (mem0ai) as the production-grade long-term memory backend.
Provides unified interface compatible with 10-layer memory architecture.
"""

from __future__ import annotations
import hashlib
import os
import threading
import uuid
from datetime import datetime
from typing import Any, Optional, List, Dict
from dataclasses import dataclass, field
from enum import Enum
from abc import ABC, abstractmethod

from ..common.atomic_write import atomic_write_json, load_json_file
from ..common.memory_value import (
    judged_access_count, judged_embedding, judged_enum, judged_flag,
    judged_identity, judged_metadata, judged_recall_limit,
    judged_score, judged_str_list, judged_text_or_none, recall_fold)
from ..common.search_value import (
    search_identity_or_none, search_limit, search_query_or_none)
from ..common.telemetry_value import telemetry_module_enabled


#: mem0（及其传递依赖 openai / qdrant_client）**按需**导入，绝不在模块导入期拉起。
#: 实测：冷进程 ``import src.knowledge.memory`` 曾因这条链花 8.4 秒，而所有
#: 真实调用方（``src/ai/goal_task_graph.py``、
#: ``src/ai/employee.py``）未配置模型时走本地后端 —— 于是"点了执行才卡 8 秒"
#: 的代价买回来一个根本不会用到的后端。缓存三种结果（可用类 / 不可用 / 未探明），
#: 同一进程只探明一次。
_mem0_class: Any = None
_mem0_probed = False
_mem0_lock = threading.Lock()


def _disable_mem0_telemetry() -> None:
    """写死关闭 mem0 的 PostHog 遥测出网（不接受外部改回 True）。

    mem0 在**导入期**就读 ``MEM0_TELEMETRY`` 并定格为模块常量
    （``mem0/memory/telemetry.py``），所以必须在 ``from mem0 import ...``
    之前设好；只在构造 ``Memory`` 前设已经太晚。本地优先口径下遥测
    没有开启的理由，故无条件写 ``"false"``，覆盖外部环境里的 true。
    """
    os.environ["MEM0_TELEMETRY"] = "false"


def _mem0() -> Any:
    """返回 ``mem0.Memory`` 类；未安装时返回 ``None``（不抛、不重复探测）。"""
    global _mem0_class, _mem0_probed
    if _mem0_probed:
        return _mem0_class
    with _mem0_lock:
        if _mem0_probed:
            return _mem0_class
        _disable_mem0_telemetry()
        # mem0 若在 pin 前已被他人导入且遥测常量定格为开，env
        # 写死已太晚：拒绝交出后端（fail-closed），不带遥测运行。
        if telemetry_module_enabled(
                ("mem0.memory.telemetry", "mem0.telemetry")):
            _mem0_class = None
            _mem0_probed = True
            return _mem0_class
        try:
            from mem0 import Memory as _Memory
        except ImportError:
            _mem0_class = None
        else:
            _mem0_class = _Memory
        finally:
            _mem0_probed = True
        return _mem0_class


def mem0_available() -> bool:
    """mem0 后端是否可用（首次调用才会真正尝试导入）。"""
    return _mem0() is not None


_MEM0_REQUIRED_ENV = (
    "JARVIS_MEM0_LLM_PROVIDER", "JARVIS_MEM0_LLM_MODEL",
    "JARVIS_MEM0_EMBEDDER_PROVIDER", "JARVIS_MEM0_EMBEDDER_MODEL",
)


def mem0_env_configured() -> bool:
    """Hughes 是否已显式配置 mem0 模型四件套（不探测/导入 mem0）。

    面2换开源（2026-12-31）：配置齐才自动启用 mem0 抽取/召回，
    未配置保持本地后端、绝不默认连云；显式 use_mem0=False 仍关。
    """
    return all((os.getenv(name) or "").strip()
               for name in _MEM0_REQUIRED_ENV)


def _mem0_wanted(use_mem0: Any, config: Any = None) -> bool:
    """True 强制开、None 配置齐自动开、其余（含 "false"）关。

    显式传 config dict 是明确启用意图（QG P3）：None 时也开，
    不静默忽略走本地后端。
    """
    if use_mem0 is None:
        return bool(config) or mem0_env_configured()
    return judged_flag(use_mem0)


try:
    from ..ai.observability import observe
except ImportError:
    def observe(phase):
        def _decorator(func):
            return func
        return _decorator


# 旧 DB-backed MemoryService（memory_system/db/contracts）已于
# 2026-12-19 退役删除：无生产写入方、仅 re-export 与测试引用；
# agent 运行记忆唯一权威为 kernels/memory（B-11）。


class KnowledgeMemoryTier(Enum):
    """10-layer memory architecture tiers"""
    WORKING = "working"           # L1: Immediate context (seconds-minutes)
    EPISODIC = "episodic"         # L2: Session episodes (hours-days)
    SEMANTIC = "semantic"         # L3: Facts & concepts (persistent)
    PROCEDURAL = "procedural"     # L4: Skills & procedures (persistent)
    AUTOBIOGRAPHICAL = "autobiographical"  # L5: Life narrative (persistent)
    SOCIAL = "social"             # L6: Persona & relationships (persistent)
    CULTURAL = "cultural"         # L7: Domain knowledge (shared)
    META = "meta"                 # L8: Memory about memory (persistent)
    ARCHIVAL = "archival"         # L9: Cold storage (rarely accessed)
    COLLECTIVE = "collective"     # L10: Swarm/hive memory (distributed)


@dataclass
class MemoryItem:
    """Unified memory item across all tiers"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    content: str = ""
    tier: KnowledgeMemoryTier = KnowledgeMemoryTier.SEMANTIC
    metadata: Dict[str, Any] = field(default_factory=dict)
    embedding: Optional[List[float]] = None
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    access_count: int = 0
    importance: float = 0.5  # 0.0 - 1.0
    tags: List[str] = field(default_factory=list)
    user_id: str = "default"
    session_id: Optional[str] = None
    agent_id: Optional[str] = None
    #: P0 Space 归属：None/'' = global_legacy（不属于任何 Space）；
    #: 非空 = 只属于该 Space，检索带 space_id 时跨 Space 不可见。
    space_id: Optional[str] = None

    def __post_init__(self):
        # memory-check 20261227: write face judged at construction;
        # container content/id/identity never stored, secret metadata
        # keys dropped, bare-string tags one entry, NaN importance
        # reads the neutral default. Garbage space/session/agent
        # raises instead of widening to global_legacy.
        judged_id = judged_identity(self.id)
        if judged_id is None:
            raise ValueError("invalid memory id")
        self.id = judged_id
        if not isinstance(self.content, str) or \
                judged_text_or_none(self.content) is None and self.content:
            raise ValueError("invalid memory content")
        self.tier = judged_enum(self.tier, KnowledgeMemoryTier, "tier")
        self.metadata = judged_metadata(self.metadata)
        self.embedding = judged_embedding(self.embedding)
        for name in ("created_at", "updated_at"):
            if not isinstance(getattr(self, name), datetime):
                raise ValueError(f"invalid memory {name}")
        self.access_count = judged_access_count(self.access_count)
        self.importance = judged_score(self.importance)
        self.tags = judged_str_list(self.tags)
        # user_id is an opaque scope identity (search authority):
        # traversal spellings are a distinct bucket whose persist
        # filename is hashed, never a path (codeql residual).
        user = search_identity_or_none(self.user_id)
        if user is None:
            raise ValueError("invalid memory user_id")
        self.user_id = user
        for name in ("session_id", "agent_id", "space_id"):
            value = getattr(self, name)
            if value is None or value == "":
                setattr(self, name, None)
            elif judged_identity(value) is None:
                raise ValueError(f"invalid memory {name}")
            else:
                setattr(self, name, judged_identity(value))

    def judged_copy(self) -> "MemoryItem":
        """Re-judged copy; tampered fields raise, never ride along."""
        return MemoryItem(
            id=self.id, content=self.content, tier=self.tier,
            metadata=self.metadata, embedding=self.embedding,
            created_at=self.created_at, updated_at=self.updated_at,
            access_count=self.access_count, importance=self.importance,
            tags=self.tags, user_id=self.user_id,
            session_id=self.session_id, agent_id=self.agent_id,
            space_id=self.space_id)

    def to_mem0_format(self) -> Dict[str, Any]:
        """Convert to Mem0-compatible format (re-judged first)"""
        item = self.judged_copy()
        return {
            "id": item.id,
            "memory": item.content,
            "metadata": {
                **item.metadata,
                "tier": item.tier.value,
                "importance": item.importance,
                "tags": item.tags,
                "user_id": item.user_id,
                "session_id": item.session_id,
                "agent_id": item.agent_id,
                "space_id": item.space_id or "",
                "created_at": item.created_at.isoformat(),
                "updated_at": item.updated_at.isoformat(),
                "access_count": item.access_count,
            }
        }

    @classmethod
    def from_mem0_result(cls, result: Dict[str, Any]) -> "MemoryItem":
        """Create MemoryItem from Mem0 search result.

        search-check-b: a garbage row raises ValueError so search
        callers skip that row instead of crashing the whole list;
        scalar fields are cleaned, never container reprs.
        """
        if not isinstance(result, dict):
            raise ValueError("mem0 result shape invalid")
        meta = result.get("metadata") or {}
        if not isinstance(meta, dict):
            raise ValueError("mem0 metadata shape invalid")
        if "id" in result and \
                search_identity_or_none(result.get("id")) is None:
            raise ValueError("mem0 id shape invalid")
        if "memory" in result and \
                not isinstance(result.get("memory"), str):
            raise ValueError("mem0 memory shape invalid")
        try:
            tier = KnowledgeMemoryTier(meta.get("tier", "semantic"))
        except Exception as exc:
            raise ValueError("mem0 tier shape invalid") from exc
        importance = meta.get("importance", 0.5)
        if isinstance(importance, bool) or not isinstance(
                importance, (int, float)) or importance != importance \
                or importance in (float("inf"), float("-inf")):
            importance = 0.5
        tags = meta.get("tags", [])
        access_count = meta.get("access_count", 0)
        return cls(
            id=search_identity_or_none(result.get("id"))
            or str(uuid.uuid4()),
            content=result.get("memory")
            if isinstance(result.get("memory"), str) else "",
            tier=tier,
            metadata={k: v for k, v in meta.items() if k not in (
                "tier", "importance", "tags", "user_id", "session_id", "agent_id",
                "space_id", "created_at", "updated_at", "access_count"
            )},
            importance=max(0.0, min(1.0, float(importance))),
            tags=[t for t in tags if isinstance(t, str)][:100]
            if isinstance(tags, list) else [],
            # mem0 2.2.1 把 user_id/agent_id 提升到结果顶层（get/search），
            # 不只放在 metadata 里；两处都认，metadata 优先（本层写入的）。
            user_id=search_identity_or_none(meta.get("user_id"))
            or search_identity_or_none(result.get("user_id"))
            or "default",
            session_id=search_identity_or_none(meta.get("session_id")),
            agent_id=search_identity_or_none(meta.get("agent_id"))
            or search_identity_or_none(result.get("agent_id")),
            space_id=search_identity_or_none(meta.get("space_id"))
            or search_identity_or_none(result.get("space_id")),
            access_count=access_count
            if isinstance(access_count, int)
            and not isinstance(access_count, bool)
            and access_count >= 0 else 0,
        )


class MemoryBackend(ABC):
    """Abstract backend interface for memory storage"""

    @abstractmethod
    def add(self, item: MemoryItem) -> str:
        pass

    @abstractmethod
    def search(
        self,
        query: str,
        user_id: str = "default",
        limit: int = 10,
        tier: Optional[KnowledgeMemoryTier] = None,
        filters: Optional[Dict[str, Any]] = None,
        space_id: Optional[str] = None
    ) -> List[MemoryItem]:
        pass

    @abstractmethod
    def get(self, memory_id: str, user_id: str = "default",
            space_id: Optional[str] = None) -> Optional[MemoryItem]:
        pass

    @abstractmethod
    def update(self, item: MemoryItem) -> bool:
        pass

    @abstractmethod
    def delete(self, memory_id: str, user_id: str = "default",
               space_id: Optional[str] = None) -> bool:
        pass

    @abstractmethod
    def get_all(
        self,
        user_id: str = "default",
        tier: Optional[KnowledgeMemoryTier] = None,
        limit: int = 100,
        space_id: Optional[str] = None
    ) -> List[MemoryItem]:
        pass


def _space_matches(item: MemoryItem, space_id: Optional[str]) -> bool:
    """space_id=None 不过滤（旧口径）；给定时须精确相等，
    global_legacy（None/''）不进任何 Space，fail-closed。"""
    if space_id is None:
        return True
    judged = search_identity_or_none(space_id)
    if judged is None:
        return False
    return (item.space_id or "") == judged


def _judged_scope(user_id, tier, space_id):
    """(user, tier, space) judged, or None = fail-closed empty.

    A garbage user/space/tier never widens a search; only an
    explicit space_id=None keeps the legacy unfiltered scope.
    """
    user = search_identity_or_none(user_id)
    if user is None:
        return None
    if tier is not None and type(tier) is not KnowledgeMemoryTier:
        # Backend scope is enum-typed (search-check-b): a tier
        # string is garbage scope, fail-closed empty, never
        # unfiltered.  The manager recall face canonicalises
        # JSON tier strings before delegating here.
        return None
    if space_id is not None and \
            search_identity_or_none(space_id) is None:
        return None
    return user, tier, search_identity_or_none(space_id)


def _judged_filters(filters, user_id, tier, space_id):
    """Recall filters judged, or None = fail-closed empty.

    recall-check 20261228: caller filters were ignored by the
    in-memory backend (unfiltered recall) and rode verbatim into
    mem0 (a caller space_id/tier beside the judged scope).
    Scope keys must agree with the judged scope; tags/session/
    agent are judged identities; other keys are scalar metadata
    equality only, sensitive keys never ride.
    """
    if filters is None:
        return {"tags": [], "session_id": None, "agent_id": None,
                "metadata": {}}
    if type(filters) is not dict:
        # Backend face (search-check-b): garbage filters read
        # as no filters beside the judged scope; the manager
        # recall face refuses them before delegating.
        return {"tags": [], "session_id": None, "agent_id": None,
                "metadata": {}}
    if len(filters) > 100:
        return None
    out = {"tags": [], "session_id": None, "agent_id": None,
           "metadata": {}}
    for key, value in filters.items():
        if type(key) is not str or len(key) > 128:
            return None
        if key == "user_id":
            # Judged scope wins over a caller user_id filter
            # (existing mem0 contract: anti-scope-escape override,
            # never the caller's identity).
            pass
        elif key == "space_id":
            if judged_identity(value) != space_id:
                return None
        elif key == "tier":
            try:
                judged_tier = judged_enum(
                    value, KnowledgeMemoryTier, "tier")
            except ValueError:
                return None
            if tier is not None and judged_tier is not tier:
                return None
            out["tier"] = judged_tier
        elif key == "tags":
            out["tags"] = judged_str_list(value)
            if value not in (None, [], ()) and not out["tags"]:
                return None
        elif key in ("session_id", "agent_id"):
            judged = judged_identity(value)
            if judged is None:
                return None
            out[key] = judged
        else:
            if type(value) not in (str, int, float, bool) \
                    and value is not None:
                return None
            if type(value) is str and \
                    judged_text_or_none(value, cap=1000) is None:
                return None
            if not judged_metadata({key: value}):
                return None
            out["metadata"][key] = value
    return out


def _filters_match(item, judged) -> bool:
    if judged.get("tier") is not None and item.tier is not judged["tier"]:
        return False
    if judged["tags"]:
        folded = {recall_fold(tag) for tag in judged_str_list(item.tags)}
        if not {recall_fold(tag) for tag in judged["tags"]} <= folded:
            return False
    if judged["session_id"] is not None and \
            item.session_id != judged["session_id"]:
        return False
    if judged["agent_id"] is not None and \
            item.agent_id != judged["agent_id"]:
        return False
    metadata = item.metadata if type(item.metadata) is dict else {}
    return all(metadata.get(key) == value
               for key, value in judged["metadata"].items())


def _bump_access(item: MemoryItem) -> None:
    if isinstance(item.access_count, int) and \
            not isinstance(item.access_count, bool):
        item.access_count += 1


class Mem0Backend(MemoryBackend):
    """Mem0-backed memory storage（mem0ai==2.2.1 契约）。

    2.2.1 签名要点（契约测试钉住，见 tests/test_knowledge_memory.py）：
    ``search(query, *, top_k, filters)`` / ``get_all(*, filters, top_k)``
    的作用域只能走 ``filters={"user_id": ...}``，顶层 ``user_id=`` 会被
    拒绝；``delete(memory_id)`` / ``get(memory_id)`` 只收 id；
    ``add(messages, *, user_id, metadata)`` 返回 ``{"results": [...]}``。
    没有 ``limit=`` 参数（旧适配传了会被 **kwargs 静默吞掉、恒用默认 20）。

    配置 fail-closed：不传 ``config`` 时只认环境变量里显式配置的
    本地/已连接模型（见 ``_config_from_env``），缺项直接报错，
    **绝不**默认连 OpenAI 云。遥测在导入 mem0 前已写死关闭，
    构造前再写死一次防外部改回。
    """

    def __init__(
        self,
        config: Optional[Dict[str, Any]] = None,
        user_id: str = "default"
    ):
        judged_user = search_identity_or_none(user_id)
        if judged_user is None:
            raise ValueError("invalid memory user_id")
        if config is not None and not isinstance(config, dict):
            raise ValueError("invalid memory config")
        _disable_mem0_telemetry()
        mem0_class = _mem0()
        if mem0_class is None:
            raise RuntimeError("mem0 not installed. Run: pip install mem0ai==2.2.1")

        self.user_id = judged_user
        self.config = config if config else self._config_from_env()
        _disable_mem0_telemetry()
        self._memory = mem0_class.from_config(self.config)

    @staticmethod
    def _provider_config(prefix: str) -> dict[str, Any]:
        """从 ``JARVIS_MEM0_<prefix>_*`` 环境变量组一个 provider 配置段。"""
        provider = (os.getenv(f"JARVIS_MEM0_{prefix}_PROVIDER") or "").strip()
        model = (os.getenv(f"JARVIS_MEM0_{prefix}_MODEL") or "").strip()
        cfg: dict[str, Any] = {"model": model}
        base_url = (os.getenv(f"JARVIS_MEM0_{prefix}_BASE_URL") or "").strip()
        if not base_url and provider == "ollama":
            # 沿用本仓既有本地 Ollama 约定（src/knowledge/embedding.py 等）
            base_url = (os.getenv("OLLAMA_BASE_URL") or "").strip()
        if base_url:
            # mem0 各 provider 的 base-url 键名不同（2.2.1 configs 实查）
            key = {
                "ollama": "ollama_base_url",
                "lmstudio": "lmstudio_base_url",
                "openai": "openai_base_url",
                "huggingface": "huggingface_base_url",
            }.get(provider, "base_url")
            cfg[key] = base_url
        api_key = (os.getenv(f"JARVIS_MEM0_{prefix}_API_KEY") or "").strip()
        if api_key:
            cfg["api_key"] = api_key
        return {"provider": provider, "config": cfg}

    @classmethod
    def _config_from_env(cls) -> dict[str, Any]:
        """无显式 config 时的唯一配置来源；缺项 fail-closed 明确报错。

        必填：JARVIS_MEM0_LLM_PROVIDER / _LLM_MODEL /
        JARVIS_MEM0_EMBEDDER_PROVIDER / _EMBEDDER_MODEL
        （例：本地 Ollama 两段都填 ollama + 本地模型名）。
        可选：各段 _BASE_URL / _API_KEY；
        JARVIS_MEM0_VECTOR_PROVIDER（默认 qdrant）、
        JARVIS_MEM0_VECTOR_COLLECTION、JARVIS_MEM0_QDRANT_PATH（本地嵌入式
        qdrant 目录，设了就不用 QDRANT_HOST/QDRANT_PORT 服务）。
        非 qdrant 向量库的细项请直接传 config dict，不走环境变量拼凑。
        """
        missing = [name for name in _MEM0_REQUIRED_ENV if not (os.getenv(name) or "").strip()]
        if missing:
            raise RuntimeError(
                "Mem0Backend 未配置模型，拒绝默认连云（fail-closed）。"
                f"缺环境变量: {', '.join(missing)}。"
                "请配置本地/已连接模型（例 JARVIS_MEM0_LLM_PROVIDER=ollama、"
                "JARVIS_MEM0_LLM_MODEL=<本地模型>、"
                "JARVIS_MEM0_EMBEDDER_PROVIDER=ollama、"
                "JARVIS_MEM0_EMBEDDER_MODEL=<本地嵌入模型>），"
                "或给 Mem0Backend 显式传 config dict；"
                "不启用 mem0 时保持 use_mem0=False。"
            )
        vector_provider = (
            os.getenv("JARVIS_MEM0_VECTOR_PROVIDER") or "qdrant"
        ).strip()
        vector_config: dict[str, Any] = {
            "collection_name": (
                os.getenv("JARVIS_MEM0_VECTOR_COLLECTION") or "jarvis_memories"
            ).strip(),
        }
        if vector_provider == "qdrant":
            qdrant_path = (os.getenv("JARVIS_MEM0_QDRANT_PATH") or "").strip()
            if qdrant_path:
                vector_config["path"] = qdrant_path
            else:
                vector_config["host"] = os.getenv("QDRANT_HOST", "localhost")
                vector_config["port"] = int(os.getenv("QDRANT_PORT", "6333"))
                if os.getenv("QDRANT_API_KEY"):
                    vector_config["api_key"] = os.getenv("QDRANT_API_KEY")
        return {
            "llm": cls._provider_config("LLM"),
            "embedder": cls._provider_config("EMBEDDER"),
            "vector_store": {
                "provider": vector_provider,
                "config": vector_config,
            },
            "version": "v1.1",
        }

    # 旧名保留（外部可能引用）；语义已改为上面的 fail-closed 环境配置，
    # 不再有任何硬编码云端默认值。
    _default_config = _config_from_env

    def add(self, item: MemoryItem) -> str:
        """Add memory item to Mem0"""
        if not isinstance(item, MemoryItem):
            raise ValueError("invalid memory item")
        item = item.judged_copy()
        mem0_format = item.to_mem0_format()
        # Mem0 expects messages format
        messages = [
            {"role": "user", "content": item.content}
        ]
        result = self._memory.add(
            messages=messages,
            user_id=item.user_id,
            metadata=mem0_format["metadata"]
        )
        # mem0 2.2.1 返回 {"results": [{"id": ..., "event": "ADD"}]}；
        # 旧 list 形态兼容保留。抽取为空时回落本地 id（调用方语义不变）。
        created = result.get("results") if isinstance(result, dict) else result
        if isinstance(created, list):
            for row in created:
                if isinstance(row, dict):
                    return judged_identity(row.get("id")) or item.id
        return item.id

    def search(
        self,
        query: str,
        user_id: str = "default",
        limit: int = 10,
        tier: Optional[KnowledgeMemoryTier] = None,
        filters: Optional[Dict[str, Any]] = None,
        space_id: Optional[str] = None
    ) -> List[MemoryItem]:
        """Search memories with optional tier filtering"""
        judged_query = search_query_or_none(query)
        scope = _judged_scope(user_id, tier, space_id)
        if judged_query is None or scope is None:
            return []
        user_id, tier, space_id = scope
        judged_filters = _judged_filters(filters, user_id, tier, space_id)
        # search-check-b: backend negative page size clamps to
        # one row; the manager recall face reads negative as
        # none before delegating.
        if type(limit) is int and limit < 0:
            limit = 1
        limit = judged_recall_limit(limit, default=10, cap=1000)
        if judged_filters is None or limit == 0:
            return []
        if tier is None:
            tier = judged_filters.get("tier")
        # 作用域只能走 filters（2.2.1 拒绝顶层 user_id）；作用域键
        # 只写本层判定值，调用方同名键绝不骑行。不改调用方的 dict。
        search_filters: Dict[str, Any] = {"user_id": user_id}
        if tier:
            search_filters["tier"] = tier.value
        if space_id is not None:
            search_filters["space_id"] = space_id
        for key in ("session_id", "agent_id"):
            if judged_filters[key] is not None:
                search_filters[key] = judged_filters[key]
        search_filters.update(judged_filters["metadata"])

        results = self._memory.search(
            query=judged_query,
            top_k=limit,
            filters=search_filters
        )

        rows = results.get("results", []) \
            if type(results) is dict else []
        items = []
        seen_ids = set()
        for r in rows[:10000] if type(rows) is list else []:
            try:
                item = MemoryItem.from_mem0_result(r)
            except ValueError:
                continue
            # Post-filter every scope face: an upstream row that
            # ignored tier/space/user filters never recalls, and
            # duplicate rows recall once (recall-check probe).
            if item.user_id != user_id or item.id in seen_ids:
                continue
            if not _space_matches(item, space_id):
                continue
            if tier is not None and item.tier is not tier:
                continue
            if not _filters_match(item, judged_filters):
                continue
            seen_ids.add(item.id)
            _bump_access(item)
            items.append(item)
            if len(items) >= limit:
                break
        return items

    def get(self, memory_id: str, user_id: str = "default",
            space_id: Optional[str] = None) -> Optional[MemoryItem]:
        """Get specific memory by ID（2.2.1 get 只收 memory_id）。

        上游按 id 直取不带作用域，本层核对归属：结果里 user_id
        （顶层或 metadata）与请求 user_id 不符即当不存在，防跨用户读。
        """
        if search_identity_or_none(memory_id) is None or \
                _judged_scope(user_id, None, space_id) is None:
            return None
        result = self._memory.get(memory_id=memory_id)
        if not isinstance(result, dict) or not result:
            return None
        meta = result.get("metadata")
        owner = result.get("user_id") or (
            meta.get("user_id") if isinstance(meta, dict) else None)
        if owner is not None and owner != user_id:
            return None
        try:
            item = MemoryItem.from_mem0_result(result)
        except ValueError:
            return None
        # An ownerless upstream row defaults to "default" in
        # from_mem0_result; it never reads as another user's
        # memory (recall-check probe: alice read ownerless m9).
        judged_user = search_identity_or_none(user_id)
        if item.user_id != judged_user:
            return None
        if not _space_matches(item, space_id):
            return None
        return item

    def update(self, item: MemoryItem) -> bool:
        """Update existing memory (Mem0 uses add with same ID for upsert)"""
        if not isinstance(item, MemoryItem):
            return False
        try:
            judged = item.judged_copy()
            # ownership first: never upsert over another user's item
            if self.get(judged.id, judged.user_id,
                        space_id=judged.space_id) is None:
                return False
            judged.updated_at = datetime.now()
            self.add(judged)
            return True
        except Exception:
            return False

    def delete(self, memory_id: str, user_id: str = "default",
               space_id: Optional[str] = None) -> bool:
        """Delete memory by ID（2.2.1 delete 只收 memory_id）。

        上游无作用域参数，先用 get 核归属再删，防凭 id 跨用户删；
        不存在/不属于该 user_id 时返回 False 且不调用上游 delete。
        """
        try:
            if self.get(memory_id, user_id, space_id=space_id) is None:
                return False
            self._memory.delete(memory_id=memory_id)
            return True
        except Exception:
            return False

    def get_all(
        self,
        user_id: str = "default",
        tier: Optional[KnowledgeMemoryTier] = None,
        limit: int = 100,
        space_id: Optional[str] = None
    ) -> List[MemoryItem]:
        """Get all memories for user"""
        scope = _judged_scope(user_id, tier, space_id)
        if scope is None:
            return []
        user_id, tier, space_id = scope
        get_filters: dict[str, Any] = {"user_id": user_id}
        if tier:
            get_filters["tier"] = tier.value
        if space_id is not None:
            get_filters["space_id"] = space_id
        results = self._memory.get_all(
            filters=get_filters,
            top_k=search_limit(limit, default=100, high=1000))
        rows = results.get("results", []) \
            if isinstance(results, dict) else []
        items = []
        for r in rows if isinstance(rows, list) else []:
            try:
                item = MemoryItem.from_mem0_result(r)
            except ValueError:
                continue
            if item.user_id != user_id:
                continue
            if not _space_matches(item, space_id):
                continue
            if tier is None or item.tier == tier:
                items.append(item)
        return items


class InMemoryBackend(MemoryBackend):
    """Fallback in-memory backend for development/testing"""

    def __init__(self, user_id: str = "default"):
        self._store: Dict[str, MemoryItem] = {}
        judged_user = search_identity_or_none(user_id)
        if judged_user is None:
            raise ValueError("invalid memory user_id")
        self.user_id = judged_user
        self._load_from_file()

    def add(self, item: MemoryItem) -> str:
        if not isinstance(item, MemoryItem):
            raise ValueError("invalid memory item")
        judged = item.judged_copy()
        self._store[judged.id] = judged
        self._save_to_file()
        return judged.id

    def search(
        self,
        query: str,
        user_id: str = "default",
        limit: int = 10,
        tier: Optional[KnowledgeMemoryTier] = None,
        filters: Optional[Dict[str, Any]] = None,
        space_id: Optional[str] = None
    ) -> List[MemoryItem]:
        # Simple text search fallback; garbage/empty query reads
        # empty (never everything), garbage scope fail-closed.
        # Shadow spellings match (fullwidth/combining query recalls
        # the bare content); filters are judged and applied, never
        # ignored (recall-check probe).
        judged_query = search_query_or_none(query)
        scope = _judged_scope(user_id, tier, space_id)
        if judged_query is None or scope is None:
            return []
        user_id, tier, space_id = scope
        judged_filters = _judged_filters(filters, user_id, tier, space_id)
        # search-check-b: backend negative page size clamps to
        # one row; the manager recall face reads negative as
        # none before delegating.
        if type(limit) is int and limit < 0:
            limit = 1
        limit = judged_recall_limit(limit, default=10, cap=1000)
        if judged_filters is None or limit == 0:
            return []
        if tier is None:
            tier = judged_filters.get("tier")
        folded_query = recall_fold(judged_query)
        results = []
        seen_ids = set()
        for raw in list(self._store.values())[:100000]:
            if type(raw) is not MemoryItem:
                continue
            try:
                item = raw.judged_copy()
            except ValueError:
                continue
            if item.user_id != user_id or item.id in seen_ids:
                continue
            if not _space_matches(item, space_id):
                continue
            if tier and item.tier is not tier:
                continue
            if not _filters_match(item, judged_filters):
                continue
            hay = recall_fold(item.content) + " " + " ".join(
                recall_fold(tag) for tag in item.tags)
            if folded_query and folded_query in hay:
                seen_ids.add(item.id)
                results.append(raw)
                if len(results) >= limit:
                    break
        for item in results:
            _bump_access(item)
        return results

    def get(self, memory_id: str, user_id: str = "default",
            space_id: Optional[str] = None) -> Optional[MemoryItem]:
        judged_id = judged_identity(memory_id)
        if judged_id is None:
            return None
        item = self._store.get(judged_id)
        if item and item.user_id == user_id and _space_matches(item, space_id):
            _bump_access(item)
            return item
        return None

    def update(self, item: MemoryItem) -> bool:
        if not isinstance(item, MemoryItem):
            return False
        try:
            judged = item.judged_copy()
        except ValueError:
            return False
        existing = self._store.get(judged.id)
        # ownership: an update never hijacks another user's item
        if existing is None or existing.user_id != judged.user_id:
            return False
        judged.updated_at = datetime.now()
        self._store[judged.id] = judged
        self._save_to_file()
        return True

    def delete(self, memory_id: str, user_id: str = "default",
               space_id: Optional[str] = None) -> bool:
        judged_id = judged_identity(memory_id)
        if judged_id is None:
            return False
        item = self._store.get(judged_id)
        if item and item.user_id == user_id and _space_matches(item, space_id):
            del self._store[judged_id]
            self._save_to_file()
            return True
        return False

    def _persist_paths(self):
        """持久化路径：文件名只用 user_id 的 SHA-256，绝不拼原始 user_id。

        user_id 可含员工名等外部输入，含路径分隔符时旧拼法会越出
        persist_dir（CodeQL py/path-injection 真残留）。旧文件名仅在
        它本身是安全 basename（无分隔符）时才作为迁移读取来源。
        """
        persist_dir = os.getenv('MEMORY_PERSIST_DIR', 'memory_data')
        digest = hashlib.sha256(str(self.user_id).encode('utf-8')).hexdigest()
        persist_file = os.path.join(persist_dir, f'{digest}_memories.json')
        legacy_name = f'{self.user_id}_memories.json'
        legacy_file = None
        if ('/' not in legacy_name and '\\' not in legacy_name
                and os.path.basename(legacy_name) == legacy_name):
            legacy_file = os.path.join(persist_dir, legacy_name)
        return persist_dir, persist_file, legacy_file

    def _save_to_file(self):
        """将内存存储保存到JSON文件"""
        persist_dir, persist_file, _legacy = self._persist_paths()
        os.makedirs(persist_dir, exist_ok=True)

        # 收集所有内存项并保存（篡改行跳过，密钥 metadata 不落盘）
        data = []
        for item in list(self._store.values()):
            if not isinstance(item, MemoryItem):
                continue
            try:
                item = item.judged_copy()
            except ValueError:
                continue
            data.append({
                'id': item.id,
                'content': item.content,
                'tier': item.tier.value,
                'metadata': item.metadata,
                'embedding': item.embedding,
                'created_at': item.created_at.isoformat(),
                'updated_at': item.updated_at.isoformat(),
                'access_count': item.access_count,
                'importance': item.importance,
                'tags': item.tags,
                'user_id': item.user_id,
                'session_id': item.session_id,
                'agent_id': item.agent_id,
                'space_id': item.space_id,
            })

        atomic_write_json(persist_file, data)

    def _load_from_file(self):
        """从JSON文件加载内存项（哈希文件名优先，旧安全文件名迁移读取）"""
        _persist_dir, persist_file, legacy_file = self._persist_paths()
        from_legacy = False
        if not os.path.exists(persist_file) and legacy_file \
                and os.path.exists(legacy_file):
            persist_file = legacy_file
            from_legacy = True

        if os.path.exists(persist_file):
            try:
                data = load_json_file(persist_file)

                if not isinstance(data, list):
                    data = []
                for item_data in data:
                    # one bad stock row never kills the whole load;
                    # bad rows are skipped, never rewritten
                    if not isinstance(item_data, dict):
                        continue
                    try:
                        item = MemoryItem(
                            id=item_data.get('id', str(uuid.uuid4())),
                            content=item_data.get('content', ''),
                            tier=item_data.get('tier', 'semantic'),
                            metadata=item_data.get('metadata', {}),
                            embedding=item_data.get('embedding'),
                            created_at=datetime.fromisoformat(item_data['created_at']) if isinstance(item_data.get('created_at'), str) else datetime.now(),
                            updated_at=datetime.fromisoformat(item_data['updated_at']) if isinstance(item_data.get('updated_at'), str) else datetime.now(),
                            access_count=item_data.get('access_count', 0),
                            importance=item_data.get('importance', 0.5),
                            tags=item_data.get('tags', []),
                            user_id=item_data.get('user_id', 'default'),
                            session_id=item_data.get('session_id'),
                            agent_id=item_data.get('agent_id'),
                            space_id=item_data.get('space_id'),
                        )
                    except (ValueError, TypeError):
                        continue
                    self._store[item.id] = item
                if from_legacy:
                    # 迁移落盘到哈希文件名；旧文件保留作备份不删。
                    try:
                        self._save_to_file()
                    except Exception:
                        pass
            except Exception as e:
                print(f"[Memory] 从文件加载记忆失败: {e}")

    def get_all(
        self,
        user_id: str = "default",
        tier: Optional[KnowledgeMemoryTier] = None,
        limit: int = 100,
        space_id: Optional[str] = None
    ) -> List[MemoryItem]:
        scope = _judged_scope(user_id, tier, space_id)
        if scope is None:
            return []
        user_id, tier, space_id = scope
        results = []
        for item in self._store.values():
            if item.user_id != user_id:
                continue
            if not _space_matches(item, space_id):
                continue
            if tier and item.tier != tier:
                continue
            results.append(item)
        return results[:search_limit(limit, default=100, high=1000)]


class MemoryManager:
    """
    Unified Memory Manager for Jarvis.
    Supports multiple backends with tiered memory architecture.
    """

    def __init__(
        self,
        backend: Optional[MemoryBackend] = None,
        user_id: str = "default",
        config: Optional[Dict[str, Any]] = None,
        use_mem0: bool | None = None,
        space_id: Optional[str] = None
    ):
        judged_user = search_identity_or_none(user_id)
        if judged_user is None:
            raise ValueError("invalid memory user_id")
        self.user_id = judged_user
        #: 本 Manager 的 Space 上下文：写入默认带、检索默认按此过滤；
        #: None = 旧账号级口径（global_legacy）。垃圾 space 拒绝，
        #: 绝不清洗成 None 扩宽作用域。
        if space_id is not None and judged_identity(space_id) is None:
            raise ValueError("invalid memory space_id")
        self.space_id = judged_identity(space_id)
        if config is not None and not isinstance(config, dict):
            raise ValueError("invalid memory config")
        self.config = config or {}

        # mem0 面2：None=模型四件套配置齐自动开（mem0 抽取/召回
        # 唯一权威），True 强制开，False/"false" 关。开启却装不上/
        # 没配置时直接抛错，不静默降级掩盖问题（fail-closed）。
        if backend is not None:
            if not all(callable(getattr(backend, name, None)) for name in
                       ("add", "search", "get", "update", "delete",
                        "get_all")):
                raise ValueError("invalid memory backend")
            self.backend = backend
        elif _mem0_wanted(use_mem0, self.config):
            self.backend = Mem0Backend(
                config=self.config or None, user_id=user_id
            )
        else:
            self.backend = InMemoryBackend(user_id=user_id)

        # Tier-specific configurations
        self.tier_configs = {
            KnowledgeMemoryTier.WORKING: {"ttl_hours": 1, "max_items": 50},
            KnowledgeMemoryTier.EPISODIC: {"ttl_hours": 72, "max_items": 200},
            KnowledgeMemoryTier.SEMANTIC: {"ttl_hours": 8760, "max_items": 5000},
            KnowledgeMemoryTier.PROCEDURAL: {"ttl_hours": 87600, "max_items": 1000},
            KnowledgeMemoryTier.AUTOBIOGRAPHICAL: {"ttl_hours": 876000, "max_items": 2000},
            KnowledgeMemoryTier.SOCIAL: {"ttl_hours": 876000, "max_items": 500},
            KnowledgeMemoryTier.CULTURAL: {"ttl_hours": 876000, "max_items": 10000},
            KnowledgeMemoryTier.META: {"ttl_hours": 876000, "max_items": 1000},
            KnowledgeMemoryTier.ARCHIVAL: {"ttl_hours": 8760000, "max_items": 50000},
            KnowledgeMemoryTier.COLLECTIVE: {"ttl_hours": 8760000, "max_items": 100000},
        }

    @observe("memory.remember")
    def remember(
        self,
        content: str,
        tier: KnowledgeMemoryTier = KnowledgeMemoryTier.SEMANTIC,
        importance: float = 0.5,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        session_id: Optional[str] = None,
        agent_id: Optional[str] = None,
        space_id: Optional[str] = None
    ) -> str:
        """Store a memory item (all shapes judged in MemoryItem)"""
        item = MemoryItem(
            content=content,
            tier=tier,
            importance=importance,
            tags=tags or [],
            metadata=metadata or {},
            user_id=self.user_id,
            session_id=session_id,
            agent_id=agent_id,
            space_id=self.space_id if space_id is None else space_id
        )
        return self.backend.add(item)

    @observe("memory.recall")
    def recall(
        self,
        query: str,
        tier: Optional[KnowledgeMemoryTier] = None,
        limit: int = 10,
        filters: Optional[Dict[str, Any]] = None,
        space_id: Optional[str] = None
    ) -> List[MemoryItem]:
        """Search and retrieve relevant memories"""
        # recall-check: JSON tier strings canonicalise at the
        # manager face; garbage tier / negative limit recall
        # none, never unfiltered.
        if tier is not None and type(tier) is not KnowledgeMemoryTier:
            if type(tier) is not str:
                return []
            tier = next((t for t in KnowledgeMemoryTier
                         if t.value == tier.strip().lower()), None)
            if tier is None:
                return []
        if type(limit) is int and limit < 0:
            return []
        if filters is not None and type(filters) is not dict:
            return []
        return self.backend.search(
            query=query,
            user_id=self.user_id,
            limit=limit,
            tier=tier,
            filters=filters,
            space_id=self.space_id if space_id is None else space_id
        )

    def get_memory(self, memory_id: str) -> Optional[MemoryItem]:
        """Retrieve specific memory by ID"""
        return self.backend.get(memory_id, self.user_id, space_id=self.space_id)

    def update_memory(self, item: MemoryItem) -> bool:
        """Update existing memory"""
        return self.backend.update(item)

    def forget(self, memory_id: str) -> bool:
        """Delete a memory"""
        return self.backend.delete(memory_id, self.user_id, space_id=self.space_id)

    def get_tier_memories(
        self,
        tier: KnowledgeMemoryTier,
        limit: int = 100
    ) -> List[MemoryItem]:
        """Get all memories for a specific tier"""
        return self.backend.get_all(user_id=self.user_id, tier=tier, limit=limit,
                                    space_id=self.space_id)

    def get_stats(self) -> Dict[str, Any]:
        """Get memory statistics across tiers"""
        stats = {"total": 0, "by_tier": {}}
        for tier in KnowledgeMemoryTier:
            items = self.get_tier_memories(tier, limit=10000)
            stats["by_tier"][tier.value] = len(items)
            stats["total"] += len(items)
        return stats

    def export_memories(self, tier: Optional[KnowledgeMemoryTier] = None) -> List[Dict[str, Any]]:
        """Export memories for backup/migration"""
        items = []
        if tier is not None:
            tier = judged_enum(tier, KnowledgeMemoryTier, "tier")
        tiers = [tier] if tier else list(KnowledgeMemoryTier)
        for t in tiers:
            for raw in self.get_tier_memories(t):
                if not isinstance(raw, MemoryItem):
                    continue
                try:
                    item = raw.judged_copy()
                except ValueError:
                    continue
                items.append({
                    "id": item.id,
                    "content": item.content,
                    "tier": item.tier.value,
                    "metadata": item.metadata,
                    "importance": item.importance,
                    "tags": item.tags,
                    "user_id": item.user_id,
                    "session_id": item.session_id,
                    "agent_id": item.agent_id,
                    "space_id": item.space_id,
                    "created_at": item.created_at.isoformat(),
                    "updated_at": item.updated_at.isoformat(),
                    "access_count": item.access_count,
                })
        return items


# Convenience function for quick setup
def create_memory_manager(
    user_id: str = "default",
    use_mem0: bool | None = None,
    config: Optional[Dict[str, Any]] = None,
    space_id: Optional[str] = None
) -> MemoryManager:
    """Factory function to create configured MemoryManager.

    ``use_mem0`` 默认 None：模型四件套配置齐自动启用 mem0，
    未配置本地后端；True 强制、False 强制关。开启时 mem0 未装/
    未配置模型直接抛错，不静默降级。
    """
    if _mem0_wanted(use_mem0, config):
        backend: MemoryBackend = Mem0Backend(config=config, user_id=user_id)
    else:
        backend = InMemoryBackend(user_id=user_id)
    return MemoryManager(backend=backend, user_id=user_id, config=config,
                         space_id=space_id)


if __name__ == "__main__":
    # Quick test
    print("Testing MemoryManager...")

    # Test with in-memory backend
    mm = create_memory_manager(user_id="test_user", use_mem0=False)

    # Store some memories
    id1 = mm.remember(
        "User prefers Chinese responses",
        tier=KnowledgeMemoryTier.SEMANTIC,
        importance=0.9,
        tags=["preference", "language"]
    )
    id2 = mm.remember(
        "Current project: Jarvis Y1 implementation",
        tier=KnowledgeMemoryTier.EPISODIC,
        importance=0.8,
        tags=["project", "status"]
    )
    id3 = mm.remember(
        "Working on Mem0 integration for memory layer",
        tier=KnowledgeMemoryTier.WORKING,
        importance=0.7,
        tags=["task", "mem0"]
    )

    print(f"Stored memories: {id1}, {id2}, {id3}")

    # Search
    results = mm.recall("Mem0 integration", limit=5)
    print(f"\nSearch 'Mem0 integration': {len(results)} results")
    for r in results:
        print(f"  - [{r.tier.value}] {r.content[:60]}... (importance: {r.importance})")

    # Stats
    stats = mm.get_stats()
    print(f"\nMemory stats: {stats}")

    # 记忆整理唯一权威在 kernels/memory 睡眠整理
    # （MemoryKernel.sleep_consolidate），此处不再自带手写晋升面。

    print("\n✅ MemoryManager test passed")
