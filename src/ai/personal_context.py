"""KAREN — Personal Context / Personal Intelligence (MASTER-SPEC §22).

十源 DNA 中 KAREN 的落点：在「对话历史」（``conversation_store.py``）与
「个人记忆」（``knowledge/memory.py`` 与 Memory Kernel）之上，提供一层
**结构化的用户画像聚合层**，补上此前缺失的：

    User Profile / User Preferences / Behavior & Task & Relationship Context

能力对齐 §22 的五个词条：

    Personalization           — ``summarize()`` 生成可注入 system prompt 的画像摘要
    Continuity                — 复用 ConversationStore 的多轮历史（跨重启）
    Preference Awareness      — ``set_preference`` / ``get_preference`` 结构化偏好
    Contextual Suggestions    — ``suggest_context()`` 基于画像+偏好给出上下文建议
    User Assistance           — ``get_profile()`` 提供完整画像快照供上层消费

「必须通过 Memory Permission」（§22）：画像写入在结构化落盘（SQLite）的同时，
**写穿下沉到 Memory Kernel**（``PERSISTENT`` tier + ``L1`` scope + ``personal``
tag），因此画像数据自动进入 memory kernel 的 scope 隔离与 ``@kernel_action``
审计体系——而非绕过权限另存一份。下沉为尽力而为（memory kernel 不可用时不影响
画像层的结构化读写）。

存储约定对齐 ``ConversationStore`` / ``AuditStore``：SQLite（DELETE journal，无 mmap）+ 全局单例 +
D 盘默认路径；``principal_id`` 是隔离维度（与 conversation_store 一致，支持多用户）。
"""

from __future__ import annotations

import json
import logging
import os
import sqlite3
import threading
import time
import uuid
from contextlib import nullcontext
from urllib.parse import quote
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from src.common.sqlite_connection import connect_sqlite
from ..common.context_value import (
    MAX_ITEM_CHARS, MAX_KEY_CHARS, judged_epoch,
    judged_identity_or_none, judged_limit, judged_principal_id,
    judged_profile_value, judged_source, judged_text_or_none,
    loads_or_none, render_profile_value, require_identity,
    require_principal_id, require_text,
)
from ..common.data_paths import resolve_store_path
from ..common.ratio_value import ratio_or_default, unit_ratio
from ..common.sqlite_no_mmap import apply_no_mmap
from .observability import observe


def _request_attribution(requested_by: Optional[str]):
    """Attribute the kernel deletion, explicitly, to whoever initiated it.

    * a verified request-side human -> ``kind="human"`` (the HTTP caller);
    * an enclosing agent/sovereign binding -> keep it (do not overwrite);
    * neither -> ``kind="system"``. Background retention and scheduled cleanup
      have no human; recording them as the internal service made them look like
      a service call that *might* have been human-triggered, which is exactly
      the ambiguity this attribution work removes.
    """
    from src.kernels._crosscutting import (
        acting_principal,
        bind_request_principal,
        bind_system_principal,
    )

    judged = judged_principal_id(requested_by) or None
    if judged:
        return bind_request_principal(judged)
    if acting_principal() is not None:
        return nullcontext()
    return bind_system_principal(source="background")


logger = logging.getLogger(__name__)

# 默认落在项目根目录，而非写死某台机器的绝对路径（写死会在 CI 工作区造出
# 名为 "D:" 的目录，导致 upload-artifact 因路径含冒号失败）。
_PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)
_LEGACY_DB_PATH = os.path.join(_PROJECT_ROOT, "personal_context.db")


def _default_db_path() -> str:
    """画像库落盘路径：``PERSONAL_CONTEXT_DB_PATH`` > ``JARVIS_DATA_DIR`` > 历史默认。"""
    return resolve_store_path(
        "personal_context.db",
        _LEGACY_DB_PATH,
        env_var="PERSONAL_CONTEXT_DB_PATH",
    )


DEFAULT_DB_PATH = _default_db_path()

# Stock-row scan bound: garbage/shadow rows before the real
# entries shadowed them past a plain LIMIT 1000
# (personal-check); scan past cheap garbage, output cap same.
_SCAN_ROWS = 100_000
_OUTPUT_CAP = 1000
_LIST_KINDS = frozenset({"interest", "expertise", "behavior"})
_PENDING_STATUSES = frozenset({"pending", "approved", "rejected"})


@dataclass
class Preference:
    """一条结构化偏好（Preference Awareness）。"""

    key: str
    value: Any
    confidence: float = 0.5   # 0.0-1.0，偏好置信度
    source: str = "explicit"  # 来源：explicit（用户明说）/ inferred（推断）
    updated_at: float = field(default_factory=time.time)
    #: 是否已写穿到 Memory Kernel（``profile:{principal}:preference:{key}``）。
    #: 同步失败时为 False（画像本身已落盘，只记 warning）；调用方据此在
    #: 回执里标 ``kernel_synced=false``，而不是把返回值悄悄丢掉（2026-11-12
    #: 审计核实第 13 条：此前两处调用点都丢弃了 _sync_to_memory 的返回值）。
    kernel_synced: bool = True

    def __post_init__(self) -> None:
        # Stored/legacy rows: an unusable confidence must not poison
        # sorting or JSON output (NaN/Inf/>1). New writes are rejected
        # in set_preference before they reach here.
        self.confidence = ratio_or_default(self.confidence, 0.5)
        self.key = judged_identity_or_none(self.key, MAX_KEY_CHARS) or ""
        self.value = judged_profile_value(self.value)
        self.source = judged_source(self.source)
        self.updated_at = judged_epoch(self.updated_at)
        self.kernel_synced = self.kernel_synced is True

    def to_dict(self) -> Dict[str, Any]:
        # Re-judge at render: post-construction mutation put
        # secret/NaN fields straight back on the wire (c).
        return {
            "key": judged_identity_or_none(self.key, MAX_KEY_CHARS) or "",
            "value": judged_profile_value(self.value),
            "confidence": ratio_or_default(self.confidence, 0.5),
            "source": judged_source(self.source),
            "updated_at": judged_epoch(self.updated_at),
            "kernel_synced": self.kernel_synced is True,
        }


@dataclass
class UserProfile:
    """一个用户的完整画像快照（§22 User Profile）。"""

    principal_id: str
    display_name: Optional[str] = None
    preferences: Dict[str, Preference] = field(default_factory=dict)
    facts: Dict[str, Any] = field(default_factory=dict)          # 事实性画像（城市/角色/语言…）
    interests: List[str] = field(default_factory=list)
    expertise: List[str] = field(default_factory=list)
    relationships: Dict[str, str] = field(default_factory=dict)  # 关系上下文（who → relation）
    behavior_patterns: List[str] = field(default_factory=list)
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)

    def to_dict(self) -> Dict[str, Any]:
        prefs = {}
        if isinstance(self.preferences, dict):
            for k, v in list(dict.items(self.preferences))[:10000]:
                if len(prefs) >= 1000:
                    break
                key = judged_identity_or_none(k, MAX_KEY_CHARS)
                if key and key not in prefs and isinstance(v, Preference):
                    prefs[key] = v.to_dict()
        facts = {}
        if isinstance(self.facts, dict):
            for k, v in list(dict.items(self.facts))[:10000]:
                if len(facts) >= 1000:
                    break
                key = judged_identity_or_none(k, MAX_KEY_CHARS)
                if key and key not in facts:
                    facts[key] = judged_profile_value(v)
        rels = {}
        if isinstance(self.relationships, dict):
            for k, v in list(dict.items(self.relationships))[:10000]:
                if len(rels) >= 1000:
                    break
                who = judged_identity_or_none(k, MAX_ITEM_CHARS)
                rel = judged_text_or_none(v, MAX_ITEM_CHARS)
                if who and rel and who not in rels:
                    rels[who] = rel

        def items(value: Any) -> List[str]:
            if not isinstance(value, (list, tuple)):
                return []
            out = []
            base = list if isinstance(value, list) else tuple
            # Scan past a garbage/duplicate prefix to the
            # output cap; the raw slice hid real items
            # (context-check-f).
            seen = set()
            for index in range(min(base.__len__(value), 10000)):
                if len(out) >= 1000:
                    break
                item = base.__getitem__(value, index)
                judged = judged_text_or_none(item, MAX_ITEM_CHARS)
                if judged and judged not in seen:
                    seen.add(judged)
                    out.append(judged)
            return out

        created = judged_epoch(self.created_at)
        return {
            "principal_id": judged_principal_id(self.principal_id),
            "display_name": judged_identity_or_none(
                self.display_name, MAX_ITEM_CHARS),
            "preferences": prefs,
            "facts": facts,
            "interests": items(self.interests),
            "expertise": items(self.expertise),
            "relationships": rels,
            "behavior_patterns": items(self.behavior_patterns),
            "created_at": created,
            # Updated never predates creation (context-check-e).
            "updated_at": max(created, judged_epoch(self.updated_at)),
        }


class PersonalContextManager:
    """结构化用户画像管理器（按 principal_id 隔离）。

    持久化到 SQLite（对齐 ``ConversationStore``）；同时把偏好/事实写穿下沉到
    Memory Kernel（``personal`` tag），以满足 §22「必须通过 Memory Permission」。
    """

    def __init__(
        self,
        db_path: Optional[str] = None,
        memory_kernel: Any = None,
    ) -> None:
        self._db_path = db_path or _default_db_path()
        self._lock = threading.RLock()
        self._conn: Optional[sqlite3.Connection] = None
        # memory kernel 引用（可选注入，便于测试替换；None 则懒加载全局单例）。
        self._memory_kernel = memory_kernel
        self._init_db()

    # ------------------------------------------------------------------ #
    # 持久化
    # ------------------------------------------------------------------ #
    def _init_db(self) -> None:
        os.makedirs(os.path.dirname(os.path.abspath(self._db_path)), exist_ok=True)
        self._conn = connect_sqlite(str(self._db_path), check_same_thread=False, timeout=5.0)
        apply_no_mmap(self._conn)  # charter decision 2: never WAL (-shm mmap + quota = SIGBUS)
        # 取舍：这里只存可重建的偏好上下文（置信度、来源均可重新学习），
        # 因此用 NORMAL 换取写入吞吐。进程被杀不会丢已提交数据（回滚日志可恢复），
        # 但**突然断电**可能丢最近几次提交；若以后改为存不可重建的用户设置，
        # 必须提升到 FULL。
        self._conn.execute("PRAGMA synchronous=NORMAL")
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS profile_preferences (
                principal_id TEXT NOT NULL,
                key TEXT NOT NULL,
                value_json TEXT NOT NULL,
                confidence REAL NOT NULL DEFAULT 0.5,
                source TEXT NOT NULL DEFAULT 'explicit',
                updated_at REAL NOT NULL,
                PRIMARY KEY (principal_id, key)
            );
            CREATE TABLE IF NOT EXISTS profile_facts (
                principal_id TEXT NOT NULL,
                key TEXT NOT NULL,
                value_json TEXT NOT NULL,
                source TEXT NOT NULL DEFAULT 'explicit',
                updated_at REAL NOT NULL,
                PRIMARY KEY (principal_id, key)
            );
            CREATE TABLE IF NOT EXISTS profile_lists (
                principal_id TEXT NOT NULL,
                kind TEXT NOT NULL,
                item TEXT NOT NULL,
                PRIMARY KEY (principal_id, kind, item)
            );
            CREATE TABLE IF NOT EXISTS profile_relationships (
                principal_id TEXT NOT NULL,
                who TEXT NOT NULL,
                relation TEXT NOT NULL,
                PRIMARY KEY (principal_id, who)
            );
            CREATE TABLE IF NOT EXISTS profile_meta (
                principal_id TEXT NOT NULL,
                key TEXT NOT NULL,
                value_json TEXT NOT NULL,
                PRIMARY KEY (principal_id, key)
            );
            CREATE TABLE IF NOT EXISTS profile_pending_facts (
                id TEXT PRIMARY KEY,
                principal_id TEXT NOT NULL,
                key TEXT NOT NULL,
                value_json TEXT NOT NULL,
                source TEXT NOT NULL DEFAULT 'assistant',
                created_at REAL NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending'
            );
            CREATE INDEX IF NOT EXISTS idx_profile_pending_principal
                ON profile_pending_facts(principal_id, status, created_at);
            """
        )
        self._conn.commit()

    def _memory(self) -> Any:
        """懒加载全局 memory kernel（供写穿下沉）。"""
        if self._memory_kernel is None:
            from src.kernels.memory import get_memory_kernel

            self._memory_kernel = get_memory_kernel()
        return self._memory_kernel

    # Kernel key segments are quoted: a colon principal
    # (``alice:bob``) beside ``alice`` made clear()'s prefix
    # delete the other principal's kernel copies, and a colon
    # key collided across the kind boundary (personal-check).
    # Plain ids keep the historical ``profile:u1:fact:city``
    # spelling; exact delete also tries the legacy spelling.
    @staticmethod
    def _kernel_key(principal_id: str, kind: str, key: str) -> str:
        return (f"profile:{quote(principal_id, safe='-._~')}:"
                f"{kind}:{quote(key, safe='-._~')}")

    @staticmethod
    def _kernel_prefix(principal_id: str) -> str:
        return f"profile:{quote(principal_id, safe='-._~')}:"

    def _sync_to_memory(self, principal_id: str, kind: str,
                        key: str, value: Any) -> bool:
        """写穿下沉到 memory kernel，并把结果回给调用方（MEM-011）。

        写穿失败不再静默：返回 ``False`` 并记 warning，调用方可在回执/审计里
        标 ``kernel_synced=false``。画像层本身仍不阻断（SQLite 已提交），但
        "数据库有、记忆没有" 从此能在日志与返回值里被看见。
        """
        try:
            from src.kernels.memory import MemoryScope, MemoryTier

            # 画像是账号级（principal 隔离），kernel 副本显式落
            # global_legacy 桶：不进任何 Space、带 Space 会话读不到，
            # 登记后 30 天可认领（B-11）。画像权威仍是本模块 SQLite。
            self._memory().store(
                key=self._kernel_key(principal_id, kind, key),
                value=value,
                tier=MemoryTier.PERSISTENT,
                scope=MemoryScope.L1,
                tags={"personal", "profile"},
                space_id="",
            )
            return True
        except Exception as exc:  # noqa: BLE001 - 内核不可用不能拖垮画像写入
            logger.warning(
                "profile kernel write-through failed principal=%s key=%s: %s",
                principal_id,
                key,
                exc,
                exc_info=True,
            )
            return False

    # ------------------------------------------------------------------ #
    # Preference Awareness
    # ------------------------------------------------------------------ #
    @observe("personal.set_preference")
    def set_preference(
        self,
        principal_id: str,
        key: str,
        value: Any,
        confidence: float = 0.5,
        source: str = "explicit",
    ) -> Preference:
        """设置/覆盖一条偏好。"""
        clean_confidence = unit_ratio(confidence)
        if clean_confidence is None:
            raise ValueError("confidence must be a finite ratio in [0, 1]")
        principal_id = require_principal_id(principal_id)
        key = require_identity(key, MAX_KEY_CHARS, "key")
        source = judged_source(source)
        value = judged_profile_value(value)
        now = time.time()
        pref = Preference(key=key, value=value, confidence=clean_confidence,
                          source=source, updated_at=now)
        with self._lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO profile_preferences "
                "(principal_id, key, value_json, confidence, source, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (principal_id, key, json.dumps(value, ensure_ascii=False),
                 clean_confidence, source, now),
            )
            self._conn.commit()
        synced = self._sync_to_memory(principal_id, "preference", key, value)
        pref.kernel_synced = synced
        return pref

    def get_preference(self, principal_id: str, key: str) -> Optional[Preference]:
        """读取一条偏好（不存在返回 None）。

        profile-check-b: garbage principal/key reads None (container
        used to crash sqlite binding on the read face)."""
        principal_id = judged_principal_id(principal_id) or None
        key = judged_identity_or_none(key, MAX_KEY_CHARS)
        if not principal_id or not key:
            return None
        # Stock shadow-spelling rows match their canonical key;
        # first canonical row wins (personal-check).
        with self._lock:
            rows = self._conn.execute(
                "SELECT key, value_json, confidence, source, updated_at "
                "FROM profile_preferences WHERE principal_id = ? "
                "ORDER BY key LIMIT ?",
                (principal_id, _SCAN_ROWS),
            ).fetchall()
        for row in rows:
            if judged_identity_or_none(row[0], MAX_KEY_CHARS) != key:
                continue
            value, ok = loads_or_none(row[1])
            if not ok:
                return None
            return Preference(
                key=key, value=value, confidence=row[2],
                source=row[3], updated_at=row[4])
        return None

    def get_all_preferences(self, principal_id: str) -> Dict[str, Preference]:
        """返回该主体全部偏好（按 key 排序）。垃圾主体读空。"""
        principal_id = judged_principal_id(principal_id) or None
        if not principal_id:
            return {}
        with self._lock:
            rows = self._conn.execute(
                "SELECT key, value_json, confidence, source, updated_at "
                "FROM profile_preferences WHERE principal_id = ? "
                "ORDER BY key LIMIT ?",
                (principal_id, _SCAN_ROWS),
            ).fetchall()
        out: Dict[str, Preference] = {}
        for r in rows:
            if len(out) >= _OUTPUT_CAP:
                break
            key = judged_identity_or_none(r[0], MAX_KEY_CHARS)
            if not key or key in out:
                continue
            value, ok = loads_or_none(r[1])
            if ok:
                out[key] = Preference(key=key, value=value, confidence=r[2],
                                      source=r[3], updated_at=r[4])
        return out

    # ------------------------------------------------------------------ #
    # User Profile (facts)
    # ------------------------------------------------------------------ #
    def record_fact(
        self,
        principal_id: str,
        key: str,
        value: Any,
        source: str = "explicit",
    ) -> bool:
        """记录一条事实性画像（城市/角色/语言等）。

        返回是否写穿到 Memory Kernel（``profile:{principal}:fact:{key}``）；
        同步失败时返回 False（画像本身已落盘，只记 warning），调用方据此
        在回执里标 ``kernel_synced=false``。
        """
        principal_id = require_principal_id(principal_id)
        key = require_identity(key, MAX_KEY_CHARS, "key")
        source = judged_source(source)
        value = judged_profile_value(value)
        now = time.time()
        with self._lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO profile_facts "
                "(principal_id, key, value_json, source, updated_at) VALUES (?, ?, ?, ?, ?)",
                (principal_id, key, json.dumps(value, ensure_ascii=False),
                 source, now),
            )
            self._conn.commit()
        return self._sync_to_memory(principal_id, "fact", key, value)

    def get_facts(self, principal_id: str) -> Dict[str, Any]:
        """返回该主体全部事实。垃圾主体读空。"""
        principal_id = judged_principal_id(principal_id) or None
        if not principal_id:
            return {}
        with self._lock:
            rows = self._conn.execute(
                "SELECT key, value_json FROM profile_facts "
                "WHERE principal_id = ? ORDER BY key LIMIT ?",
                (principal_id, _SCAN_ROWS),
            ).fetchall()
        out: Dict[str, Any] = {}
        for r in rows:
            if len(out) >= _OUTPUT_CAP:
                break
            key = judged_identity_or_none(r[0], MAX_KEY_CHARS)
            if not key or key in out:
                continue
            value, ok = loads_or_none(r[1])
            if ok:
                out[key] = judged_profile_value(value)
        return out

    def get_fact(self, principal_id: str, key: str) -> Optional[Any]:
        """读取单条事实。垃圾主体/key 读 None。"""
        principal_id = judged_principal_id(principal_id) or None
        key = judged_identity_or_none(key, MAX_KEY_CHARS)
        if not principal_id or not key:
            return None
        with self._lock:
            rows = self._conn.execute(
                "SELECT key, value_json FROM profile_facts "
                "WHERE principal_id = ? ORDER BY key LIMIT ?",
                (principal_id, _SCAN_ROWS),
            ).fetchall()
        for row in rows:
            if judged_identity_or_none(row[0], MAX_KEY_CHARS) != key:
                continue
            value, ok = loads_or_none(row[1])
            return judged_profile_value(value) if ok else None
        return None

    def delete_fact(
        self, principal_id: str, key: str, *, requested_by: Optional[str] = None
    ) -> bool:
        """删除单条事实，并删穿 memory kernel 里的 PERSISTENT 副本。

        顺序：本地先 DELETE 但**不提交** → 再删穿内核 → 两边都成功才 ``commit``。
        内核拒绝（``PolicyDeferredError`` / ``PolicyDeniedError``，如武装 HIGH
        后需人工主权）时 ``rollback`` 并原样上抛，画像层保持原样——用户看到的
        是一次「需要审批 / 被拒绝」，而不是「报错但数据已经删了一半」。

        为什么选「两边都成功才提交」而不是把内核门控前移：内核策略拒绝是这条
        路径上唯一可预期的失败点，SQLite 未提交的 DELETE 天然可回滚，因此用本地
        事务包裹就能让该失败路径两侧完全一致，无需引入「补偿写回」这类会再失败
        一次的路径。残余风险只剩「内核已删、SQLite 提交失败」（如磁盘满），跨
        两种存储无法真正两阶段提交。
        """
        return self._delete_profile_entry(
            "profile_facts", "fact", principal_id, key,
            requested_by=requested_by)

    def delete_preference(
        self, principal_id: str, key: str, *, requested_by: Optional[str] = None
    ) -> bool:
        """删除单条偏好，并删穿 memory kernel 里的 PERSISTENT 副本。

        与 :meth:`delete_fact` 相同的两侧一致策略：两边都成功才提交。
        """
        return self._delete_profile_entry(
            "profile_preferences", "preference", principal_id, key,
            requested_by=requested_by)

    def _delete_profile_entry(
        self, table: str, kind: str, principal_id: str, key: str,
        *, requested_by: Optional[str] = None,
    ) -> bool:
        """delete_fact/preference 唯一判定（backend-five22）：表名/kind
        只来自内部常量绑定；两侧一致策略见 delete_fact docstring。

        profile-check 2026-12-27: garbage principal/key reads False
        (container key used to crash sqlite binding)."""
        if table not in ("profile_facts", "profile_preferences") or \
                kind not in ("fact", "preference"):
            return False
        principal_id = judged_principal_id(principal_id) or None
        key = judged_identity_or_none(key, MAX_KEY_CHARS)
        if not principal_id or not key:
            return False
        requested_by = judged_principal_id(requested_by) or None
        with self._lock:
            # Stock shadow-spelling rows delete by canonical key
            # too, or the shadow copy survives deletion.
            raw_keys = [r[0] for r in self._conn.execute(
                f"SELECT key FROM {table} WHERE principal_id = ? "
                "ORDER BY key LIMIT ?",
                (principal_id, _SCAN_ROWS)).fetchall()
                if judged_identity_or_none(r[0], MAX_KEY_CHARS) == key]
            if not raw_keys:
                return False
            for raw_key in raw_keys:
                self._conn.execute(
                    f"DELETE FROM {table} "
                    "WHERE principal_id = ? AND key = ?",
                    (principal_id, raw_key),
                )
            try:
                self._delete_kernel_key(
                    principal_id, kind, key,
                    requested_by=requested_by,
                )
            except Exception:
                self._conn.rollback()
                raise
            self._conn.commit()
            return True

    def _delete_kernel(
        self, method: str, key: str, *, requested_by: Optional[str] = None
    ) -> int:
        """删穿内核唯一判定（backend-five25）：精确 key 与前缀两路此前
        逐字复制策略异常口径——策略类异常原样上抛，让网关按类型映射
        成 409（需人工审批）或 403（被拒绝），而不是被包成
        ``RuntimeError`` 落进 500。``requested_by`` 只影响审计归因
        （human / system），不参与策略判定。"""
        from src.kernels._crosscutting import PolicyDeniedError

        try:
            with _request_attribution(requested_by):
                return int(getattr(self._memory(), method)(key, space_id=""))
        except PolicyDeniedError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError(f"内核记忆删除失败：{exc}") from exc

    def _delete_kernel_key(
        self, principal_id: str, kind: str, key: str,
        *, requested_by: Optional[str] = None
    ) -> int:
        """精确删穿内核单条 key（删除单条事实/偏好必须用它）。

        前缀删会把同前缀的兄弟 key 一起删掉（``...:fact:city`` 命中
        ``...:fact:city_code``），对用户是静默丢数据，所以单条删除走精确匹配。
        编码拼写与历史拼写不同时两路精确删（历史拼写精确删不跨主体）。
        """
        encoded = self._kernel_key(principal_id, kind, key)
        deleted = self._delete_kernel(
            "delete_by_key", encoded, requested_by=requested_by)
        legacy = f"profile:{principal_id}:{kind}:{key}"
        if legacy != encoded:
            deleted += self._delete_kernel(
                "delete_by_key", legacy, requested_by=requested_by)
        return deleted

    def _delete_kernel_prefix(
        self, prefix: str, *, requested_by: Optional[str] = None
    ) -> int:
        """删穿内核；失败抛错（调用方必须把删除失败如实告诉用户）。

        :meth:`clear` 已保证「内核成功才提交 SQLite」，因此策略类拒绝
        到达用户时两侧数据都保持原样。
        """
        return self._delete_kernel(
            "delete_by_key_prefix", prefix, requested_by=requested_by)

    # ------------------------------------------------------------------ #
    # Pending facts（模型写入长期事实必须先待确认）
    # ------------------------------------------------------------------ #
    def propose_fact(
        self,
        principal_id: str,
        key: str,
        value: Any,
        source: str = "assistant",
    ) -> Dict[str, Any]:
        """把模型提议的事实写进待审区，不直接进入长期记忆。"""
        principal_id = require_principal_id(principal_id)
        key = require_identity(key, MAX_KEY_CHARS, "key")
        source = judged_source(source, "assistant")
        value = judged_profile_value(value)
        pending_id = uuid.uuid4().hex
        now = time.time()
        with self._lock:
            self._conn.execute(
                "INSERT INTO profile_pending_facts "
                "(id, principal_id, key, value_json, source, created_at, status) "
                "VALUES (?, ?, ?, ?, ?, ?, 'pending')",
                (
                    pending_id,
                    principal_id,
                    key,
                    json.dumps(value, ensure_ascii=False),
                    source,
                    now,
                ),
            )
            self._conn.commit()
        return {
            "id": pending_id,
            "key": key,
            "value": value,
            "status": "pending",
            "created_at": now,
        }

    def list_pending_facts(
        self, principal_id: str, status: str = "pending"
    ) -> List[Dict[str, Any]]:
        principal_id = judged_principal_id(principal_id) or None
        status = judged_text_or_none(status, 32)
        if not principal_id or status not in _PENDING_STATUSES:
            return []
        with self._lock:
            rows = self._conn.execute(
                "SELECT id, key, value_json, source, created_at, status "
                "FROM profile_pending_facts "
                "WHERE principal_id = ? ORDER BY created_at LIMIT ?",
                (principal_id, _SCAN_ROWS),
            ).fetchall()
        out = []
        for row in rows:
            if len(out) >= _OUTPUT_CAP:
                break
            # Stock shadow status/id/key rows read as their
            # canonical selves, never invisible (personal-check).
            if judged_text_or_none(row[5], 32) != status:
                continue
            item_id = judged_identity_or_none(row[0], 128)
            key = judged_identity_or_none(row[1], MAX_KEY_CHARS)
            value, ok = loads_or_none(row[2])
            if not ok or not key or not item_id:
                continue
            out.append({
                "id": item_id,
                "key": key,
                "value": judged_profile_value(value),
                "source": judged_source(row[3], "assistant"),
                "created_at": judged_epoch(row[4]),
                "status": status,
            })
        return out

    def _resolve_pending(self, principal_id: str, pending_id: str, status: str) -> Optional[Dict[str, Any]]:
        # profile-check 2026-12-27: validate the row before consuming
        # it -- a bad-JSON/key row used to be marked approved/rejected
        # first, then read as "not found" with the fact never recorded.
        principal_id = judged_principal_id(principal_id) or None
        pending_id = judged_identity_or_none(pending_id, 128)
        if not principal_id or not pending_id or \
                status not in ("approved", "rejected"):
            return None
        with self._lock:
            rows = self._conn.execute(
                "SELECT id, key, value_json, status "
                "FROM profile_pending_facts WHERE principal_id = ? "
                "ORDER BY created_at LIMIT ?",
                (principal_id, _SCAN_ROWS),
            ).fetchall()
            row = next(
                (r for r in rows
                 if judged_identity_or_none(r[0], 128) == pending_id),
                None)
            if row is None or judged_text_or_none(row[3], 32) != "pending":
                return None
            item_id = judged_identity_or_none(row[0], 128)
            key = judged_identity_or_none(row[1], MAX_KEY_CHARS)
            value, ok = loads_or_none(row[2])
            if not item_id or not key or not ok:
                return None
            self._conn.execute(
                "UPDATE profile_pending_facts SET status = ? "
                "WHERE id = ? AND principal_id = ?",
                (status, row[0], principal_id),
            )
            self._conn.commit()
        return {"id": item_id, "key": key, "_raw_id": row[0],
                "value": judged_profile_value(value)}

    def approve_pending_fact(self, principal_id: str, pending_id: str) -> Optional[Dict[str, Any]]:
        """用户确认后才真正写入长期事实（来源标记 confirmed）。"""
        item = self._resolve_pending(principal_id, pending_id, "approved")
        if item is None:
            return None
        raw_id = item.pop("_raw_id", item["id"])
        try:
            self.record_fact(principal_id, item["key"], item["value"],
                             source="confirmed")
        except Exception:
            # Record failed after consuming the pending row:
            # restore pending so the fact is not silently lost
            # behind an approved status (c).
            with self._lock:
                self._conn.execute(
                    "UPDATE profile_pending_facts SET status = 'pending' "
                    "WHERE id = ? AND status = 'approved'",
                    (raw_id,),
                )
                self._conn.commit()
            raise
        return {**item, "status": "approved"}

    def reject_pending_fact(self, principal_id: str, pending_id: str) -> Optional[Dict[str, Any]]:
        item = self._resolve_pending(principal_id, pending_id, "rejected")
        if item is None:
            return None
        item.pop("_raw_id", None)
        return {**item, "status": "rejected"}

    # ------------------------------------------------------------------ #
    # Interests / Expertise / Relationships / Behavior
    # ------------------------------------------------------------------ #
    def add_interest(self, principal_id: str, item: str) -> None:
        self._add_list_item(principal_id, "interest", item)

    def add_expertise(self, principal_id: str, item: str) -> None:
        self._add_list_item(principal_id, "expertise", item)

    def add_behavior_pattern(self, principal_id: str, item: str) -> None:
        self._add_list_item(principal_id, "behavior", item)

    def _add_list_item(self, principal_id: str, kind: str, item: str) -> None:
        principal_id = require_principal_id(principal_id)
        kind = judged_text_or_none(kind, 32)
        if kind not in _LIST_KINDS:
            raise ValueError("invalid kind")
        if isinstance(item, str):
            # Exact copy + raw bound first: evil strip hooks
            # threw (c) and megabyte padding was strip-scanned
            # unbounded (personal-check); truncation contract
            # for long items within the bound is kept.
            text = str.__str__(item)
            if type(text) is not str or len(text) > 100_000:
                raise ValueError("invalid item")
            item = text.strip()[:MAX_ITEM_CHARS]
        item = require_text(item, MAX_ITEM_CHARS, "item")
        with self._lock:
            self._conn.execute(
                "INSERT OR IGNORE INTO profile_lists (principal_id, kind, item) VALUES (?, ?, ?)",
                (principal_id, kind, item),
            )
            self._conn.commit()

    def _list_items(self, principal_id: str, kind: str) -> List[str]:
        principal_id = judged_principal_id(principal_id) or None
        kind = judged_text_or_none(kind, 32)
        if not principal_id or kind not in _LIST_KINDS:
            return []
        with self._lock:
            rows = self._conn.execute(
                "SELECT kind, item FROM profile_lists "
                "WHERE principal_id = ? ORDER BY item LIMIT ?",
                (principal_id, _SCAN_ROWS),
            ).fetchall()
        out = []
        for r in rows:
            if len(out) >= _OUTPUT_CAP:
                break
            if judged_text_or_none(r[0], 32) != kind:
                continue
            judged = judged_text_or_none(r[1], MAX_ITEM_CHARS)
            if judged and judged not in out:
                out.append(judged)
        return out

    def add_relationship(self, principal_id: str, who: str, relation: str) -> None:
        """记录一条关系上下文（who → relation）。"""
        principal_id = require_principal_id(principal_id)
        who = require_identity(who, MAX_ITEM_CHARS, "who")
        relation = require_text(relation, MAX_ITEM_CHARS, "relation")
        with self._lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO profile_relationships "
                "(principal_id, who, relation) VALUES (?, ?, ?)",
                (principal_id, who, relation),
            )
            self._conn.commit()

    def _relationships(self, principal_id: str) -> Dict[str, str]:
        principal_id = judged_principal_id(principal_id) or None
        if not principal_id:
            return {}
        with self._lock:
            rows = self._conn.execute(
                "SELECT who, relation FROM profile_relationships "
                "WHERE principal_id = ? ORDER BY who LIMIT ?",
                (principal_id, _SCAN_ROWS),
            ).fetchall()
        out = {}
        for r in rows:
            if len(out) >= _OUTPUT_CAP:
                break
            who = judged_identity_or_none(r[0], MAX_ITEM_CHARS)
            rel = judged_text_or_none(r[1], MAX_ITEM_CHARS)
            if who and rel and who not in out:
                out[who] = rel
        return out

    def set_display_name(self, principal_id: str, name: str) -> None:
        principal_id = require_principal_id(principal_id)
        name = require_identity(name, MAX_ITEM_CHARS, "name")
        with self._lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO profile_meta (principal_id, key, value_json) "
                "VALUES (?, ?, ?)",
                (principal_id, "display_name", json.dumps(name, ensure_ascii=False)),
            )
            self._conn.commit()

    def _display_name(self, principal_id: str) -> Optional[str]:
        principal_id = judged_principal_id(principal_id) or None
        if not principal_id:
            return None
        with self._lock:
            row = self._conn.execute(
                "SELECT value_json FROM profile_meta WHERE principal_id = ? AND key = 'display_name'",
                (principal_id,),
            ).fetchone()
        if row is None:
            return None
        value, ok = loads_or_none(row[0])
        return judged_identity_or_none(value, MAX_ITEM_CHARS) if ok else None

    # ------------------------------------------------------------------ #
    # 聚合：Profile / Summarize / Suggest
    # ------------------------------------------------------------------ #
    @observe("personal.get_profile")
    def get_profile(self, principal_id: str) -> UserProfile:
        """返回该主体的完整画像快照。垃圾主体读空画像。"""
        principal_id = judged_principal_id(principal_id)
        return UserProfile(
            principal_id=principal_id,
            display_name=self._display_name(principal_id),
            preferences=self.get_all_preferences(principal_id),
            facts=self.get_facts(principal_id),
            interests=self._list_items(principal_id, "interest"),
            expertise=self._list_items(principal_id, "expertise"),
            relationships=self._relationships(principal_id),
            behavior_patterns=self._list_items(principal_id, "behavior"),
        )

    def has_profile(self, principal_id: str) -> bool:
        """该主体是否已存在任何画像内容。

        供调用方（如对话链路注入 system prompt）判断「要不要加画像段」——
        ``summarize()`` 对空画像也会返回兜底说明串，不能直接当判据。
        """
        profile = self.get_profile(principal_id)
        return bool(
            profile.display_name
            or profile.facts
            or profile.preferences
            or profile.interests
            or profile.expertise
            or profile.relationships
            or profile.behavior_patterns
        )

    def summarize(self, principal_id: str, max_items: int = 8) -> str:
        """生成画像摘要（Personalization —— 可注入 system prompt）。

        按「称呼 → 背景 → 偏好 → 专长/关注 → 关系」组织，偏好按置信度降序取前
        ``max_items``。
        """
        max_items = judged_limit(max_items, 8)
        profile = self.get_profile(principal_id)
        parts: List[str] = []

        if profile.display_name:
            parts.append(f"称呼：{profile.display_name}")

        if profile.facts and max_items:
            facts = "；".join(
                f"{k}={render_profile_value(v)}"
                for k, v in list(profile.facts.items())[:max_items]
            )
            parts.append(f"背景：{facts}")

        if profile.preferences and max_items:
            prefs = sorted(
                profile.preferences.values(),
                key=lambda p: (-p.confidence, p.key),
            )[:max_items]
            parts.append("偏好：" + "；".join(
                f"{p.key}={render_profile_value(p.value)}" for p in prefs))

        tags: List[str] = []
        if profile.expertise and max_items:
            tags.append("专长：" + "、".join(profile.expertise[:max_items]))
        if profile.interests and max_items:
            tags.append("关注：" + "、".join(profile.interests[:max_items]))
        if tags:
            parts.append("；".join(tags))

        if profile.relationships and max_items:
            rels = "；".join(
                f"{w}:{r}" for w, r in list(profile.relationships.items())[:max_items]
            )
            parts.append(f"关系：{rels}")

        if not parts:
            if profile.facts or profile.preferences \
                    or profile.interests or profile.expertise \
                    or profile.relationships \
                    or profile.behavior_patterns:
                return ""
            who = judged_principal_id(principal_id) or "用户"
            return f"（{who} 暂无个人画像）"
        return "；".join(parts)

    def suggest_context(self, principal_id: str, query: str, limit: int = 5) -> List[str]:
        """Contextual Suggestions —— 基于画像与偏好给出上下文建议。

        简单诚实的实现：把 query 与画像中的偏好键/值、事实键/值、兴趣、专长做
        子串匹配，返回命中的上下文提示（不伪装成 LLM 推理）。
        """
        judged_q = judged_text_or_none(query, MAX_ITEM_CHARS)
        if not judged_q:
            return []
        limit = judged_limit(limit, 5)
        profile = self.get_profile(principal_id)
        q = judged_q.lower()
        suggestions: List[str] = []

        for p in profile.preferences.values():
            rendered = render_profile_value(p.value)
            if q in p.key.lower() or q in rendered.lower():
                suggestions.append(f"偏好 {p.key}={rendered}")

        for k, v in profile.facts.items():
            rendered = render_profile_value(v)
            if q in k.lower() or q in rendered.lower():
                suggestions.append(f"背景 {k}={rendered}")

        for item in profile.interests:
            if q in item.lower():
                suggestions.append(f"关注领域 {item}")

        for item in profile.expertise:
            if q in item.lower():
                suggestions.append(f"专长 {item}")

        return suggestions[:limit]

    # ------------------------------------------------------------------ #
    # 维护
    # ------------------------------------------------------------------ #
    def clear(self, principal_id: str, *, requested_by: Optional[str] = None) -> int:
        """清空该主体的画像，并同步删穿 memory kernel，返回内核删除条数。

        MEM-002：只清 SQLite 会让 PERSISTENT 副本继续被 ``search_memory``
        检索到（用户以为删了、其实没删）。这里先做内核删穿，再提交 SQLite；
        任一失败都回滚 SQLite 并抛错，绝不“假成功”。
        """
        principal_id = require_principal_id(principal_id)
        requested_by = judged_principal_id(requested_by) or None
        kernel_deleted = 0
        with self._lock:
            try:
                self._conn.execute(
                    "DELETE FROM profile_preferences WHERE principal_id = ?", (principal_id,)
                )
                self._conn.execute(
                    "DELETE FROM profile_facts WHERE principal_id = ?", (principal_id,)
                )
                self._conn.execute(
                    "DELETE FROM profile_lists WHERE principal_id = ?", (principal_id,)
                )
                self._conn.execute(
                    "DELETE FROM profile_relationships WHERE principal_id = ?", (principal_id,)
                )
                self._conn.execute(
                    "DELETE FROM profile_meta WHERE principal_id = ?", (principal_id,)
                )
                self._conn.execute(
                    "DELETE FROM profile_pending_facts WHERE principal_id = ?",
                    (principal_id,),
                )
                kernel_deleted = self._delete_kernel_prefix(
                    self._kernel_prefix(principal_id),
                    requested_by=requested_by
                )
                self._conn.commit()
            except Exception:
                self._conn.rollback()
                raise
        return kernel_deleted

    def stats(self, principal_id: Optional[str] = None) -> Dict[str, Any]:
        """返回画像存储统计（给定 principal 时只看该主体）。

        只计判定有效的规范条目：垃圾/影子重复行此前照计，
        统计把不存在的画像报成存在（personal-check）。扫描有界。
        """
        if principal_id is not None:
            principal_id = judged_principal_id(principal_id) or None
            if not principal_id:
                return {"preferences": 0, "facts": 0,
                        "list_items": 0, "relationships": 0}
        where = "WHERE principal_id = ?" if principal_id else ""
        params = (principal_id, _SCAN_ROWS) if principal_id \
            else (_SCAN_ROWS,)
        with self._lock:
            pref_rows = self._conn.execute(
                "SELECT principal_id, key, value_json "
                f"FROM profile_preferences {where} LIMIT ?",
                params).fetchall()
            fact_rows = self._conn.execute(
                "SELECT principal_id, key, value_json "
                f"FROM profile_facts {where} LIMIT ?",
                params).fetchall()
            list_rows = self._conn.execute(
                "SELECT principal_id, kind, item "
                f"FROM profile_lists {where} LIMIT ?",
                params).fetchall()
            rel_rows = self._conn.execute(
                "SELECT principal_id, who, relation "
                f"FROM profile_relationships {where} LIMIT ?",
                params).fetchall()

        def keyed(rows):
            seen = set()
            for pid, key, raw in rows:
                owner = judged_principal_id(pid)
                judged = judged_identity_or_none(key, MAX_KEY_CHARS)
                if not owner or not judged:
                    continue
                if principal_id and owner != principal_id:
                    continue
                if (owner, judged) in seen:
                    continue
                _value, ok = loads_or_none(raw)
                if ok:
                    seen.add((owner, judged))
            return len(seen)

        seen_lists = set()
        for pid, kind, item in list_rows:
            owner = judged_principal_id(pid)
            judged_kind = judged_text_or_none(kind, 32)
            judged = judged_text_or_none(item, MAX_ITEM_CHARS)
            if owner and judged and judged_kind in _LIST_KINDS \
                    and (not principal_id or owner == principal_id):
                seen_lists.add((owner, judged_kind, judged))
        seen_rels = set()
        for pid, who, relation in rel_rows:
            owner = judged_principal_id(pid)
            judged_who = judged_identity_or_none(who, MAX_ITEM_CHARS)
            if owner and judged_who \
                    and judged_text_or_none(relation, MAX_ITEM_CHARS) \
                    and (not principal_id or owner == principal_id):
                seen_rels.add((owner, judged_who))
        return {
            "preferences": keyed(pref_rows),
            "facts": keyed(fact_rows),
            "list_items": len(seen_lists),
            "relationships": len(seen_rels),
        }


# ---------------------------------------------------------------------- #
# 全局单例
# ---------------------------------------------------------------------- #
_personal_context: Optional[PersonalContextManager] = None


@observe("personal.get_personal_context")
def get_personal_context() -> PersonalContextManager:
    """获取或创建全局个人画像管理器实例。"""
    global _personal_context
    if _personal_context is None:
        _personal_context = PersonalContextManager()
    return _personal_context
