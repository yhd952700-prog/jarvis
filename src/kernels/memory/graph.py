"""Memory Kernel — 时序知识图谱后端（Graphiti 嵌入式，单机形态）。

唯一权威关系
------------
``kernels/memory`` 仍是记忆唯一权威：条目面（store/recall/stats）不变，
本模块只是其下的**图谱后端**，承载条目面没有的时序事实
（实体—关系—实体 + ``valid_from``/``valid_to`` 生效区间）。
不建第二记忆真相、不双写条目：事实只经 ``MemoryKernel.store_fact`` /
``recall_facts`` / ``invalidate_fact`` 进出，调用方不直接碰 Graphiti。

为什么是 Graphiti[relate]（2026-12-19 实测，非偏好）
------------------------------------------------------
* graphiti-core 1.0.1（Apache-2.0，wheel 423KB）核心硬依赖与仓内锁版
  逐项相容（openai/numpy/pydantic/httpx/tenacity/certifi/python-dotenv/
  posthog 已在锁内），新增仅 neo4j 驱动（Apache-2.0，Graphiti 核心
  硬依赖，本模块不直连 Neo4j 服务）。
* 1.0.1 已删 Kuzu 驱动；嵌入路只剩两条：falkordblite 许可表达式含
  SSPL-1.0/AGPL-3.0（严守禁，排除）；relate-db 1.0.1（Apache-2.0、
  零核心依赖、win_amd64/cp312 轮在位）为单机嵌入真装法，
  ``RelateDriver(database=<path>)`` 进程内落盘，无常驻服务。
* Cognee 1.6.17 同批实测排除：52 个核心直依赖、structlog<26 与仓内
  锁 26.1.0 硬冲突、硬依赖 litellm；详见 oss-registry cognee 条目。
* Graphiti 遥测默认开（PostHog）：导入前强制
  ``GRAPHITI_TELEMETRY_ENABLED=false``，单机形态零出站（同 Mem0 先例）。
* ``import graphiti_core`` 实测约 27s：本模块**懒导入**——kernel 导入、
  条目读写、stats 状态探针都不触发；首次事实操作才在专用线程加载。

Space 隔离（fail-closed）
------------------------
Graphiti ``group_id`` 是分区键，本模块映射为 ``space:<space_id>``，
global_legacy 桶为 ``legacy:global``（前缀不同，真实 Space 名无法
冒充 legacy 桶）。每次操作只带一个已解析 Space 的 group_id，
无跨 Space 列表/搜索入口；跨 Space 按 fact_id 失效返回未找到。
"""
from __future__ import annotations

import asyncio
import atexit
import importlib.util
import os
import threading
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from src._time import stable_utc_now
from src.common.memory_value import (
    judged_identity, judged_recall_limit, judged_recall_moment,
    judged_text_or_none, recall_fold)
from src.common.telemetry_value import telemetry_module_enabled


def utc_now() -> datetime:
    """防跳变时钟的 aware UTC 版（Graphiti 时间字段均为 aware）。

    kernel 条目面用 naive UTC；图谱面统一 aware，入参 naive 按 UTC 解读。
    """
    return stable_utc_now().replace(tzinfo=timezone.utc)


def _aware(value: Optional[datetime]) -> Optional[datetime]:
    # Garbage stamps read None, never crash tzinfo access
    # (recall-check: tampered valid_at crashed recall_facts).
    return judged_recall_moment(value)


GRAPH_BACKEND_NAME = "graphiti-relate"
GRAPH_DB_ENV = "MEMORY_GRAPH_DB_PATH"
_LEGACY_GROUP_ID = "legacy:global"
_OP_TIMEOUT_SECONDS = 120.0


class GraphBackendUnavailableError(RuntimeError):
    """图谱后端不可用（缺包/打开失败）。如实抛，不静默降级到手写图。"""


class GraphBusyError(GraphBackendUnavailableError):
    """在途图谱操作已满（含已超时未返回的）：快速失败，可重试。

    与缺包/打开失败同属 unavailable 口径（调用方既有 except 不漏），
    但 ``retryable``/``code`` 明说这是并发满、稍后重试即可，不是
    后端坏了。本次操作未触碰后端，事实未保存/未读取。
    """

    retryable = True
    code = "graph_busy"


# Bounded in-flight admission (I/J v57): _run's caller timeout only
# abandons the wait -- the coroutine keeps running on the dedicated
# loop, so repeated timeouts against a hung backend accumulated
# in-flight operations without limit (probe: 6 timed-out calls = 6
# coroutines still running, each later writing/recalling against the
# driver concurrently).  A slot is taken before submit and released
# only when the future truly ends, so a timed-out operation keeps
# occupying its slot until it actually returns; full admission fails
# fast retryable instead of queueing another operation.
_graph_inflight_count = 0
_GRAPH_INFLIGHT_LOCK = threading.Lock()
_GRAPH_MAX_IN_FLIGHT_DEFAULT = 16


def _graph_max_in_flight() -> int:
    raw = os.environ.get("JARVIS_GRAPH_MAX_IN_FLIGHT", "")
    try:
        value = int(raw)
    except (TypeError, ValueError):
        return _GRAPH_MAX_IN_FLIGHT_DEFAULT
    return max(1, min(1024, value))


def _acquire_graph_slot() -> bool:
    global _graph_inflight_count
    cap = _graph_max_in_flight()
    with _GRAPH_INFLIGHT_LOCK:
        if _graph_inflight_count >= cap:
            return False
        _graph_inflight_count += 1
        return True


def _release_graph_slot(_future: Any = None) -> None:
    global _graph_inflight_count
    with _GRAPH_INFLIGHT_LOCK:
        _graph_inflight_count = max(0, _graph_inflight_count - 1)


def group_id_for_space(resolved_space: str) -> str:
    """已解析 Space -> Graphiti group_id（legacy 桶与真实 Space 不碰撞）。"""
    space = str(resolved_space or "").strip()
    return f"space:{space}" if space else _LEGACY_GROUP_ID


def graph_package_available() -> bool:
    """graphiti-core + relate-db 是否已安装（find_spec 不执行包代码）。"""
    try:
        return (
            importlib.util.find_spec("graphiti_core") is not None
            and importlib.util.find_spec("relate") is not None
        )
    except (ImportError, ValueError):
        return False


@dataclass
class TemporalFact:
    """一条时序事实：subject --relation--> object，[valid_from, valid_to)。"""

    id: str
    subject: str
    relation: str
    object: str
    fact: str
    valid_from: Optional[datetime]
    valid_to: Optional[datetime]
    created_at: Optional[datetime]
    space_id: str = ""

    def is_active_at(self, moment: datetime) -> bool:
        moment = _aware(moment)
        if moment is None:
            return False
        valid_from = _aware(self.valid_from)
        if self.valid_from is not None and \
                (valid_from is None or moment < valid_from):
            return False
        valid_to = _aware(self.valid_to)
        if self.valid_to is not None and \
                (valid_to is None or moment >= valid_to):
            return False
        return True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "subject": self.subject,
            "relation": self.relation,
            "object": self.object,
            "fact": self.fact,
            "valid_from": self.valid_from.isoformat() if self.valid_from else None,
            "valid_to": self.valid_to.isoformat() if self.valid_to else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "space_id": self.space_id,
            "space_scope": "space" if self.space_id else "global_legacy",
        }


class TemporalFactGraph:
    """Graphiti[relate] 嵌入图谱的同步门面（专用事件循环线程）。

    构造零导入、零打开：``status()`` 只报包在位与是否已打开；
    首次事实操作才懒加载 Graphiti 并打开 relate 落盘库。
    """

    def __init__(self, db_path: str) -> None:
        self._db_path = db_path
        self._lock = threading.Lock()
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._thread: Optional[threading.Thread] = None
        self._driver: Any = None
        self._opened = False
        self._open_error: Optional[str] = None
        # In-flight operation tasks, so close() can cancel them
        # instead of stopping the loop under them (which left their
        # slots held forever and the driver closing mid-operation).
        # Tasks, not the concurrent futures: cancelling a running
        # concurrent future is a no-op, it never reaches the task.
        self._inflight_tasks: set = set()
        self._futures_lock = threading.Lock()

    # ---------------------------- 状态 ----------------------------
    @property
    def db_path(self) -> str:
        return self._db_path

    @property
    def opened(self) -> bool:
        return self._opened

    def status(self) -> Dict[str, Any]:
        """如实状态（不触发导入/打开）：包在位、是否已打开、打开错误。"""
        return {
            "backend": GRAPH_BACKEND_NAME,
            "available": graph_package_available(),
            "opened": self._opened,
            "db_path": self._db_path,
            "error": self._open_error,
        }

    # ---------------------------- 生命周期 ----------------------------
    def _ensure_loop(self) -> asyncio.AbstractEventLoop:
        with self._lock:
            if self._loop is not None:
                return self._loop
            loop = asyncio.new_event_loop()
            thread = threading.Thread(
                target=loop.run_forever, name="memory-graph", daemon=True
            )
            thread.start()
            self._loop, self._thread = loop, thread
            return loop

    def _run(self, coro: Any) -> Any:
        if not _acquire_graph_slot():
            # Full admission (incl. timed-out operations still
            # running): fail fast without touching the backend --
            # queueing another coroutine is exactly the
            # accumulation being capped.  Close the never-started
            # coroutine so it does not warn as never awaited.
            coro.close()
            raise GraphBusyError(
                "时序图谱在途操作已满（含已超时未返回的），"
                "本次未执行，请稍后重试。")

        async def _tracked() -> Any:
            task = asyncio.current_task()
            with self._futures_lock:
                self._inflight_tasks.add(task)
            try:
                return await coro
            finally:
                with self._futures_lock:
                    self._inflight_tasks.discard(task)

        try:
            loop = self._ensure_loop()
            future = asyncio.run_coroutine_threadsafe(_tracked(), loop)
        except BaseException:
            _release_graph_slot()
            coro.close()
            raise
        # Slot frees only when the operation truly ends: a caller
        # timeout abandons the wait, not the operation.
        future.add_done_callback(_release_graph_slot)
        return future.result(timeout=_OP_TIMEOUT_SECONDS)

    async def _open_driver(self) -> Any:
        if self._driver is not None:
            return self._driver
        # 遥测开关在 Graphiti 导入期定格，导入前强制关（零出站）。
        os.environ["GRAPHITI_TELEMETRY_ENABLED"] = "false"
        # 已被他人预导入且遥测定格为开：pin 已太晚，拒绝打开。
        if telemetry_module_enabled(
                ("graphiti_core.telemetry", "graphiti_core.utils.telemetry")):
            self._open_error = "TelemetryEnabledError"
            raise GraphBackendUnavailableError(
                "时序图谱后端遥测已被预导入开启，拒绝打开"
                "（零出站口径）。本次事实未保存，已有记忆保持不变。")
        try:
            from graphiti_core.driver.relate_driver import RelateDriver
        except ImportError as exc:
            self._open_error = type(exc).__name__
            raise GraphBackendUnavailableError(
                "时序图谱后端未安装：需要 graphiti-core[relate]（含 "
                "relate-db 嵌入驱动）。"
            ) from exc
        try:
            if self._db_path != ":memory:":
                parent = os.path.dirname(os.path.abspath(self._db_path))
                os.makedirs(parent, exist_ok=True)
            driver = RelateDriver(database=self._db_path)
            await driver.graph_ops.build_indices_and_constraints(driver)
        except Exception as exc:
            self._open_error = type(exc).__name__
            raise GraphBackendUnavailableError(
                "无法打开时序图谱库。"
                "本次事实未保存，已有记忆保持不变。"
            ) from exc
        self._driver = driver
        self._opened = True
        # relate 原生层在解释器关机后被守护线程触碰会 panic：
        # 打开即登记 atexit 关闭（close 幂等）。
        atexit.register(self.close)
        self._open_error = None
        return driver

    def close(self) -> None:
        with self._lock:
            loop, thread = self._loop, self._thread
            self._loop, self._thread = None, None
        if loop is None:
            return
        # Cancel in-flight operations before closing the driver /
        # stopping the loop: stopping under them abandoned their
        # coroutines mid-await, held their admission slots forever,
        # and raced the driver close.  Bounded wait for the
        # cancellations to truly end; a coroutine that ignores
        # cancellation keeps its slot honestly.
        with self._futures_lock:
            pending = [t for t in self._inflight_tasks
                       if not t.done()]
        for pending_task in pending:
            loop.call_soon_threadsafe(pending_task.cancel)
        if pending:
            import time as _time

            deadline = _time.monotonic() + 5.0
            while _time.monotonic() < deadline:
                with self._futures_lock:
                    if not self._inflight_tasks:
                        break
                _time.sleep(0.01)
        if self._driver is not None:
            try:
                future = asyncio.run_coroutine_threadsafe(
                    self._driver.close(), loop
                )
                future.result(timeout=30.0)
            except Exception:  # noqa: BLE001 - 关闭失败不掩盖调用方结果
                pass
            self._driver = None
            self._opened = False
            # relate 连接 __del__ 触原生层：解释器存活期强制回收，
            # 避免关机后析构 panic 噪声（exit code 不受影响）。
            import gc

            gc.collect()
        loop.call_soon_threadsafe(loop.stop)
        if thread is not None:
            thread.join(timeout=5.0)

    # ---------------------------- 事实读写 ----------------------------
    def store_fact(
        self,
        subject: str,
        relation: str,
        object_: str,
        *,
        resolved_space: str,
        fact: Optional[str] = None,
        valid_from: Optional[datetime] = None,
        valid_to: Optional[datetime] = None,
    ) -> TemporalFact:
        subject = str(subject or "").strip()
        relation = str(relation or "").strip()
        object_ = str(object_ or "").strip()
        if not subject or not relation or not object_:
            raise ValueError("时序事实的 subject/relation/object 均不能为空")
        valid_from, valid_to = _aware(valid_from), _aware(valid_to)
        if valid_from is not None and valid_to is not None and valid_to <= valid_from:
            raise ValueError("valid_to 必须晚于 valid_from（生效区间为空）")
        return self._run(
            self._store_fact(
                subject, relation, object_,
                resolved_space=resolved_space, fact=fact,
                valid_from=valid_from, valid_to=valid_to,
            )
        )

    async def _entity(self, driver: Any, name: str, group_id: str) -> Any:
        from graphiti_core.nodes import EntityNode

        existing = await driver.entity_node_ops.get_by_names(
            driver, [name], [group_id]
        )
        for node in existing or []:
            if node.name == name and node.group_id == group_id:
                return node
        node = EntityNode(
            name=name, group_id=group_id, labels=["Entity"],
            created_at=utc_now(), summary="", attributes={},
        )
        await driver.entity_node_ops.save(driver, node)
        return node

    async def _store_fact(self, subject, relation, object_, *,
                          resolved_space, fact, valid_from, valid_to):
        from graphiti_core.edges import EntityEdge

        driver = await self._open_driver()
        group_id = group_id_for_space(resolved_space)
        now = utc_now()
        source = await self._entity(driver, subject, group_id)
        target = await self._entity(driver, object_, group_id)
        edge = EntityEdge(
            group_id=group_id,
            source_node_uuid=source.uuid,
            target_node_uuid=target.uuid,
            created_at=now,
            name=relation,
            fact=fact or f"{subject} {relation} {object_}",
            episodes=[],
            valid_at=valid_from or now,
            invalid_at=valid_to,
            expired_at=valid_to,
            reference_time=now,
            attributes={},
        )
        await driver.entity_edge_ops.save(driver, edge)
        return TemporalFact(
            id=edge.uuid, subject=subject, relation=relation,
            object=object_, fact=edge.fact,
            valid_from=edge.valid_at, valid_to=edge.invalid_at,
            created_at=edge.created_at, space_id=resolved_space,
        )

    def recall_facts(
        self,
        *,
        resolved_space: str,
        subject: Optional[str] = None,
        relation: Optional[str] = None,
        as_of: Optional[datetime] = None,
        include_invalidated: bool = False,
        limit: int = 100,
    ) -> List[TemporalFact]:
        return self._run(
            self._recall_facts(
                resolved_space=resolved_space, subject=subject,
                relation=relation, as_of=as_of,
                include_invalidated=include_invalidated, limit=limit,
            )
        )

    async def _recall_facts(self, *, resolved_space, subject, relation,
                            as_of, include_invalidated, limit):
        # recall-check 20261228: garbage limit/as_of/subject never
        # crash, include_invalidated="false" never truthy-reads,
        # tampered/duplicate/secret rows never ride recall, and a
        # duplicate node uuid never rewrites the subject (mallory).
        limit = judged_recall_limit(limit, default=100, cap=1000)
        if limit == 0:
            return []
        if as_of is not None and judged_recall_moment(as_of) is None:
            return []
        if subject is not None and \
                judged_text_or_none(subject, cap=1000) is None:
            return []
        if relation is not None and \
                judged_text_or_none(relation, cap=1000) is None:
            return []
        driver = await self._open_driver()
        group_id = group_id_for_space(resolved_space)
        edges = await driver.entity_edge_ops.get_by_group_ids(
            driver, [group_id]
        )
        nodes = await driver.entity_node_ops.get_by_group_ids(
            driver, [group_id]
        )
        names: Dict[str, str] = {}
        for node in (nodes or [])[:10000] \
                if type(nodes) is list else []:
            node_id = judged_identity(getattr(node, "uuid", None))
            node_name = judged_text_or_none(
                getattr(node, "name", None), cap=1000)
            if node_id is None or node_name is None:
                continue
            if getattr(node, "group_id", None) != group_id:
                continue
            names.setdefault(node_id, node_name)
        moment = _aware(as_of) or utc_now()
        out: List[TemporalFact] = []
        seen_ids = set()
        for edge in (edges or [])[:10000] \
                if type(edges) is list else []:
            # 双保险：驱动按 group 过滤后仍逐条核 group_id（fail-closed）。
            if getattr(edge, "group_id", None) != group_id:
                continue
            edge_id = judged_identity(getattr(edge, "uuid", None))
            relation_name = judged_text_or_none(
                getattr(edge, "name", None), cap=1000)
            fact_text = judged_text_or_none(
                getattr(edge, "fact", None), cap=10000)
            source_id = judged_identity(
                getattr(edge, "source_node_uuid", None))
            target_id = judged_identity(
                getattr(edge, "target_node_uuid", None))
            if edge_id is None or edge_id in seen_ids or \
                    relation_name is None or fact_text is None or \
                    source_id not in names or target_id not in names:
                continue
            valid_from = getattr(edge, "valid_at", None)
            valid_to = getattr(edge, "invalid_at", None)
            if (valid_from is not None and _aware(valid_from) is None) \
                    or (valid_to is not None
                        and _aware(valid_to) is None):
                continue
            if valid_from is not None and valid_to is not None and \
                    _aware(valid_to) <= _aware(valid_from):
                continue
            seen_ids.add(edge_id)
            created = judged_recall_moment(
                getattr(edge, "created_at", None))
            item = TemporalFact(
                id=edge_id,
                subject=names[source_id],
                relation=relation_name,
                object=names[target_id],
                fact=fact_text,
                valid_from=_aware(valid_from),
                valid_to=_aware(valid_to),
                created_at=created,
                space_id=resolved_space,
            )
            if subject is not None and \
                    recall_fold(item.subject) != recall_fold(subject):
                continue
            if relation is not None and \
                    recall_fold(item.relation) != recall_fold(relation):
                continue
            if include_invalidated is not True and \
                    not item.is_active_at(moment):
                continue
            out.append(item)
        epoch = datetime.min.replace(tzinfo=timezone.utc)
        out.sort(key=lambda f: f.created_at or epoch, reverse=True)
        return out[:limit]

    def invalidate_fact(
        self,
        fact_id: str,
        *,
        resolved_space: str,
        valid_to: Optional[datetime] = None,
    ) -> Optional[TemporalFact]:
        """把一条事实的生效区间收口到 valid_to（默认现在）。

        跨 Space / 不存在一律返回 None（不泄露他 Space 事实存在性）。
        """
        return self._run(
            self._invalidate_fact(
                str(fact_id or ""), resolved_space=resolved_space,
                valid_to=valid_to,
            )
        )

    async def _invalidate_fact(self, fact_id, *, resolved_space, valid_to):
        driver = await self._open_driver()
        group_id = group_id_for_space(resolved_space)
        try:
            edge = await driver.entity_edge_ops.get_by_uuid(
                driver, fact_id, group_id
            )
        except Exception:  # noqa: BLE001 - 未找到/跨组统一按未找到
            return None
        if edge is None or edge.group_id != group_id:
            return None
        moment = _aware(valid_to) or utc_now()
        edge.invalid_at = moment
        edge.expired_at = moment
        await driver.entity_edge_ops.save(driver, edge)
        nodes = await driver.entity_node_ops.get_by_group_ids(
            driver, [group_id]
        )
        names = {node.uuid: node.name for node in nodes or []}
        return TemporalFact(
            id=edge.uuid,
            subject=names.get(edge.source_node_uuid, ""),
            relation=edge.name,
            object=names.get(edge.target_node_uuid, ""),
            fact=edge.fact,
            valid_from=edge.valid_at,
            valid_to=edge.invalid_at,
            created_at=edge.created_at,
            space_id=resolved_space,
        )

    def counts(self, *, resolved_space: str) -> Dict[str, Any]:
        """本 Space 实体/事实计数（打开图谱；未打开前由 status 报 opened）。"""
        return self._run(self._counts(resolved_space=resolved_space))

    async def _counts(self, *, resolved_space):
        driver = await self._open_driver()
        group_id = group_id_for_space(resolved_space)
        nodes = await driver.entity_node_ops.get_by_group_ids(
            driver, [group_id]
        )
        edges = await driver.entity_edge_ops.get_by_group_ids(
            driver, [group_id]
        )
        now = utc_now()
        active = 0
        for edge in edges or []:
            if edge.group_id != group_id:
                continue
            if edge.valid_at is not None and now < edge.valid_at:
                continue
            if edge.invalid_at is not None and now >= edge.invalid_at:
                continue
            active += 1
        return {
            "backend": GRAPH_BACKEND_NAME,
            "available": True,
            "opened": True,
            "entities": len([n for n in nodes or []
                             if n.group_id == group_id]),
            "facts": len([e for e in edges or []
                          if e.group_id == group_id]),
            "active_facts": active,
            "space_id": resolved_space,
            "space_scope": "space" if resolved_space else "global_legacy",
        }

    # ---------------------------- 清空 ----------------------------
    def clear_space(self, *, resolved_space: str) -> None:
        """删本 Space 全部实体/事实（他 Space 不受影响）。"""
        self._run(self._clear_space(resolved_space=resolved_space))

    async def _clear_space(self, *, resolved_space):
        driver = await self._open_driver()
        group_id = group_id_for_space(resolved_space)
        await driver.entity_edge_ops.delete_by_group_id(driver, group_id)
        await driver.entity_node_ops.delete_by_group_id(driver, group_id)

    def clear_all(self) -> None:
        """删全部 Space 的实体/事实（系统级重置，与 kernel 全清同口径）。"""
        self._run(self._clear_all())

    async def _clear_all(self):
        driver = await self._open_driver()
        await driver.graph_ops.clear_data(driver)
