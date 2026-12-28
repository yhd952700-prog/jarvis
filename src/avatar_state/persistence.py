"""吉祥物 13 状态持久化（mascot-persist）：事件日志 + 快照压缩。

设计（真生产者事件原样落盘，不 mock、不 timer 冒充）：
- 每一次 apply（生效或被拒：duplicate/stale/blocked_locked/
  unknown_type/expired）都在引擎锁内同步写一行事件日志，meta 的
  next_seq 同事务推进——事件序号跨重启不回退、不重复（被拒事件
  消耗的 seq 也不回收）；event_id 主键使去重跨重启有效。
- 启动恢复：载入最近压缩快照（export_state），再按 (seq, rowid)
  重放快照之后的 applied 事件；重放时引擎逻辑时钟 = 事件时间戳，
  确定性复现截止/更新时间。随后 expire_transient_on_restore：
  锁定态（Waiting/Blocked 等）保留，瞬时执行态过期回 idle。
- 过期清理（compact）：写新快照后删超保留期（默认 7 天）或超硬
  上限的日志行；快照 seen_event_ids 只保留去重窗内（默认最近
  10000 个 seq）的 id——更旧的 seq 携带事件仍被员工 seq 高水位
  以 stale 拦截。终态任务作用域超保留期清理；锁定态永不清。
- 单写者假设：网关进程是引擎唯一写者（与既有单例一致）；SQLite
  WAL + busy_timeout 防偶发并发读。落盘失败隔离计数并记日志，
  不拖垮状态面，但 status() 暴露错误数供核查，绝不假装已持久。
"""

from __future__ import annotations

import json
import logging
import sqlite3
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from .engine import AvatarApplyResult, AvatarStateEngine, AvatarEvent
from src.common.duration_value import bounded_duration
from src.common.mascot_value import (
    applied_flag, epoch_or_none, mascot_event_type_or_none,
    mascot_id_or_none, meta_seq_or_none,
    next_seq_or_none, past_epoch_or_none, payload_or_none,
    persist_path_or_none, seen_ids_or_empty, seq_or_none)
from src.common.sqlite_store import SqliteCloseMixin

logger = logging.getLogger(__name__)


def _strict_json_loads(text):
    """Strict JSON: duplicate keys / NaN / Infinity reject whole
    (mascot-check-b: duplicate-key snapshot last-wins hid the
    journal behind a tampered max_seq)."""
    def _pairs(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate key")
            result[key] = value
        return result

    def _constant(value):
        raise ValueError("non-finite constant")

    return json.loads(text, object_pairs_hook=_pairs,
                      parse_constant=_constant)


__all__ = ["AvatarStateStore", "attach_persistence", "DEFAULT_RETENTION_SECONDS"]

DEFAULT_RETENTION_SECONDS = 7 * 24 * 3600.0
DEFAULT_DEDUP_WINDOW = 10000
DEFAULT_MAX_JOURNAL_ROWS = 50000
#: 日志行数超过此值时在 record 后顺带压缩（低频事件，成本可忽略）。
COMPACT_AFTER_ROWS = 2000

_SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS events (
    event_id TEXT PRIMARY KEY,
    seq INTEGER NOT NULL,
    agent_id TEXT NOT NULL,
    type TEXT NOT NULL,
    task_id TEXT,
    session_id TEXT,
    run_id TEXT,
    timestamp REAL NOT NULL,
    payload TEXT NOT NULL,
    applied INTEGER NOT NULL,
    reason TEXT NOT NULL,
    recorded_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_events_seq ON events(seq);
CREATE TABLE IF NOT EXISTS snapshot (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    state TEXT NOT NULL,
    max_seq INTEGER NOT NULL,
    created_at REAL NOT NULL
);
"""


def _snapshot_consistent(state, snap_seq) -> bool:
    """Snapshot max_seq reconciles with the state it covers:
    compact writes max_seq = next_seq - 1 and no agent
    high-water mark exceeds it. A tampered max_seq must not
    hide journal rows from replay (mascot-check-b)."""
    next_seq = next_seq_or_none(state.get("next_seq"))
    if next_seq is None or next_seq < 1 or snap_seq != next_seq - 1:
        return False
    agents = state.get("agents")
    if type(agents) is not dict:
        return False
    for raw in list(agents.values())[:20000]:
        if type(raw) is not dict:
            continue
        last_seq = seq_or_none(raw.get("last_seq"))
        if last_seq is not None and last_seq > snap_seq:
            return False
    return True


class AvatarStateStore(SqliteCloseMixin):
    """SQLite 事件日志 + 快照存储；一个网关进程一个实例。"""

    def __init__(
        self,
        db_path: str,
        *,
        retention_seconds: float = DEFAULT_RETENTION_SECONDS,
        dedup_window: int = DEFAULT_DEDUP_WINDOW,
        max_journal_rows: int = DEFAULT_MAX_JOURNAL_ROWS,
        clock: Callable[[], float] | None = None,
    ) -> None:
        judged_path = persist_path_or_none(db_path)
        if judged_path is None:
            raise ValueError("db_path must be a bounded path string")
        self._path = judged_path
        if clock is not None and not callable(clock):
            raise ValueError("clock must be callable or None")
        retention = bounded_duration(retention_seconds, low=0.0)
        if retention is None:
            raise ValueError(
                'retention_seconds must be finite and >= 0')
        self._retention = retention
        from src.common.limit_value import clamped_limit
        self._dedup_window = clamped_limit(dedup_window, default=DEFAULT_DEDUP_WINDOW, low=0, high=1000000)
        self._max_rows = clamped_limit(max_journal_rows, default=DEFAULT_MAX_JOURNAL_ROWS, high=10000000)
        self._clock = clock or time.time
        self._lock = threading.Lock()
        self._engine: AvatarStateEngine | None = None
        self._recorded = 0
        self._record_errors = 0
        self._compactions = 0
        self._restore_info: dict[str, Any] = {}
        Path(self._path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self._path, check_same_thread=False)
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA synchronous=FULL")
        self._conn.execute("PRAGMA busy_timeout=5000")
        self._conn.executescript(_SCHEMA)
        self._conn.commit()

    def _now(self) -> float:
        """Judged clock reading; garbage (inf/nan/str/bool/huge or
        a raising clock) falls back to real time, never persists
        and never purges the journal via an infinite cutoff."""
        try:
            judged = epoch_or_none(self._clock())
        except Exception:  # noqa: BLE001 - clock is a collaborator
            judged = None
        if judged is not None:
            return judged
        return epoch_or_none(time.time()) or 0.0

    # ------------------------------------------------------------------ #
    # 恢复：快照 + 日志重放 + 瞬时态过期
    # ------------------------------------------------------------------ #
    def restore_into(self, engine: AvatarStateEngine) -> dict[str, Any]:
        """把落盘状态恢复进 engine（须在挂 sink 前调用）。"""
        with self._lock:
            row = self._conn.execute(
                "SELECT state, max_seq FROM snapshot WHERE id=1"
            ).fetchone()
            snap_seq = -1
            if row is not None:
                # 存量坏快照（损坏 JSON/非映射/max_seq 垃圾）只跳过
                # 快照，日志照常重放，不拖垮整面恢复
                # （mascot-check 2026-12-26）。
                try:
                    state = _strict_json_loads(row[0]) \
                        if type(row[0]) is str \
                        and len(row[0]) <= 16 * 1024 * 1024 else None
                except (ValueError, TypeError):
                    state = None
                judged_snap_seq = seq_or_none(row[1])
                if (isinstance(state, dict)
                        and judged_snap_seq is not None
                        and _snapshot_consistent(state, judged_snap_seq)):
                    engine.import_state(state)
                    snap_seq = judged_snap_seq
                else:
                    logger.warning(
                        "avatar snapshot unreadable, replaying journal")
            meta = self._conn.execute(
                "SELECT value FROM meta WHERE key='next_seq'"
            ).fetchone()
            rows = self._conn.execute(
                "SELECT event_id, seq, agent_id, type, task_id,"
                " session_id, run_id, timestamp, payload, applied"
                " FROM events WHERE seq > ? ORDER BY seq, rowid",
                (snap_seq,),
            )
            # 重放时钟 = 事件时间戳：截止/updated_at 确定性复现。
            replay_now = [self._now()]
            original_clock = engine._clock
            engine._clock = lambda: replay_now[0]  # noqa: SLF001
            replayed = 0
            skipped = 0
            rows_seen = 0
            try:
                for (event_id, seq, agent_id, etype, task_id,
                     session_id, run_id, ts, payload, applied) in rows:
                    rows_seen += 1
                    judged_seq = seq_or_none(seq)
                    if judged_seq is None:
                        skipped += 1
                        continue
                    if not applied_flag(applied):
                        # 被拒事件不重放状态，但 seen/seq 须保留。
                        engine.remember_event_id(event_id)
                        engine._next_seq = max(  # noqa: SLF001
                            engine._next_seq,
                            min(judged_seq + 1, 2**63 - 1))
                        continue
                    judged_ts = past_epoch_or_none(ts, self._now())
                    try:
                        parsed_payload = _strict_json_loads(payload) \
                            if type(payload) is str and payload \
                            and len(payload) <= 1024 * 1024 else (
                                {} if not payload else None)
                    except (ValueError, TypeError):
                        parsed_payload = None
                    if judged_ts is None or parsed_payload is None:
                        skipped += 1
                        continue
                    replay_now[0] = judged_ts
                    try:
                        result = engine.apply(AvatarEvent(
                            agent_id=agent_id, type=etype,
                            event_id=event_id, seq=judged_seq,
                            task_id=task_id, session_id=session_id,
                            run_id=run_id, timestamp=judged_ts,
                            payload=parsed_payload,
                        ))
                    except (TypeError, ValueError):
                        # 存量坏行（空 agent/坏 UUID/坏 payload 形状）
                        # 只跳本行，好行照常重放。
                        skipped += 1
                        continue
                    if result.applied:
                        replayed += 1
                    else:
                        logger.warning(
                            "avatar replay rejected seq=%s type=%s"
                            " reason=%s", seq, etype, result.reason.value)
            finally:
                engine._clock = original_clock  # noqa: SLF001
            if meta is not None:
                meta_seq = meta_seq_or_none(meta[0])
                if meta_seq is not None:
                    engine._next_seq = max(  # noqa: SLF001
                        engine._next_seq, meta_seq)  # noqa: SLF001
            counts = engine.expire_transient_on_restore(
                now=self._now())
            self._restore_info = {
                "snapshot_seq": snap_seq,
                "journal_rows_replayed": replayed,
                "journal_rows_skipped": skipped,
                "journal_rows_seen": rows_seen,
                "next_seq": engine._next_seq,  # noqa: SLF001
                **counts,
            }
            return dict(self._restore_info)

    # ------------------------------------------------------------------ #
    # 落盘：引擎 event_sink
    # ------------------------------------------------------------------ #
    def record(self, event: AvatarEvent, result: AvatarApplyResult) -> None:
        """同步写一行日志 + 推进 meta next_seq（同事务）。

        duplicate 事件 INSERT OR IGNORE（原行保留），但 meta 仍
        推进——被拒消耗的 seq 不回收，序号永不重复。
        """
        now = self._now()
        # Tampered event/result shapes fail neutrally before any
        # write; a mid-transaction failure rolls back so the next
        # record cannot commit a partial row.
        seq = seq_or_none(getattr(event, "seq", None))
        payload = payload_or_none(getattr(event, "payload", None))
        reason = mascot_id_or_none(
            getattr(getattr(result, "reason", None), "value", None))
        judged_ts = epoch_or_none(getattr(event, "timestamp", None))
        judged_event_id = mascot_id_or_none(
            getattr(event, "event_id", None))
        judged_agent_id = mascot_id_or_none(
            getattr(event, "agent_id", None))
        judged_type = mascot_event_type_or_none(getattr(event, "type", None))
        if (seq is None or payload is None or reason is None
                or judged_event_id is None
                or judged_agent_id is None
                or judged_type is None):
            with self._lock:
                self._record_errors += 1
            raise ValueError("event shape is not persistable")
        with self._lock:
            try:
                self._conn.execute(
                    "INSERT OR IGNORE INTO events (event_id, seq,"
                    " agent_id, type, task_id, session_id, run_id,"
                    " timestamp, payload, applied, reason, recorded_at)"
                    " VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                    (judged_event_id, seq, judged_agent_id,
                     judged_type,
                     mascot_id_or_none(event.task_id),
                     mascot_id_or_none(event.session_id),
                     mascot_id_or_none(event.run_id),
                     judged_ts if judged_ts is not None else now,
                     json.dumps(payload, ensure_ascii=False),
                     1 if result.applied is True else 0, reason,
                     now),
                )
                self._conn.execute(
                    "INSERT INTO meta (key, value) VALUES ('next_seq', ?)"
                    " ON CONFLICT(key) DO UPDATE SET value ="
                    " MAX(CAST(value AS INTEGER), CAST(excluded.value"
                    " AS INTEGER))",
                    (str(seq + 1),),
                )
                self._conn.commit()
                self._recorded += 1
            except Exception:
                self._record_errors += 1
                try:
                    self._conn.rollback()
                except Exception:  # noqa: BLE001 - closed conn
                    pass
                logger.warning("avatar event persist failed seq=%s",
                               seq, exc_info=True)
                raise
            rows = self._conn.execute(
                "SELECT COUNT(*) FROM events").fetchone()[0]
        if rows > COMPACT_AFTER_ROWS and self._engine is not None:
            try:
                self.compact(self._engine)
            except Exception:  # noqa: BLE001 - 压缩失败下轮再试
                logger.warning("avatar compact failed", exc_info=True)

    def attach(self, engine: AvatarStateEngine) -> dict[str, Any]:
        """恢复 + 挂 sink，返回恢复信息。"""
        info = self.restore_into(engine)
        self._engine = engine
        engine.set_event_sink(self.record)
        return info

    # ------------------------------------------------------------------ #
    # 过期清理 / 压缩
    # ------------------------------------------------------------------ #
    def compact(self, engine: AvatarStateEngine) -> dict[str, Any]:
        """写快照并清理过期日志/终态作用域；锁定态永不清。"""
        now = self._now()
        engine.prune_terminal(now - self._retention)
        state = engine.export_state()
        if not isinstance(state, dict):
            state = {}
        judged_next = next_seq_or_none(state.get("next_seq"))
        max_seq = (judged_next - 1) if judged_next else 0
        state["next_seq"] = max_seq + 1
        with self._lock:
            # seen 只保留去重窗内 id（按日志 seq 判定）；窗外旧
            # seq 事件由员工高水位 stale 拦截。
            keep_from = max_seq - self._dedup_window
            recent_ids = {
                r[0] for r in self._conn.execute(
                    "SELECT event_id FROM events WHERE seq > ?"
                    " ORDER BY seq DESC, rowid DESC LIMIT ?",
                    (keep_from, max(self._dedup_window, 0)))
            }
            state["seen_event_ids"] = sorted(
                set(seen_ids_or_empty(state.get("seen_event_ids")))
                & recent_ids)
            self._conn.execute(
                "INSERT INTO snapshot (id, state, max_seq, created_at)"
                " VALUES (1, ?, ?, ?)"
                " ON CONFLICT(id) DO UPDATE SET state=excluded.state,"
                " max_seq=excluded.max_seq,"
                " created_at=excluded.created_at",
                (json.dumps(state, ensure_ascii=False), max_seq, now),
            )
            # 删已被快照覆盖且超保留期的行；超硬上限时删最旧的
            # 窗外行（状态已在快照内）。
            cur = self._conn.execute(
                "DELETE FROM events WHERE seq <= ? AND recorded_at < ?",
                (max_seq, now - self._retention),
            )
            deleted = cur.rowcount
            total = self._conn.execute(
                "SELECT COUNT(*) FROM events").fetchone()[0]
            if total > self._max_rows:
                cur = self._conn.execute(
                    "DELETE FROM events WHERE seq <= ? AND event_id IN"
                    " (SELECT event_id FROM events ORDER BY seq, rowid"
                    "  LIMIT ?)",
                    (keep_from, total - self._max_rows),
                )
                deleted += cur.rowcount
            self._conn.commit()
            self._compactions += 1
            remaining = self._conn.execute(
                "SELECT COUNT(*) FROM events").fetchone()[0]
        return {"snapshot_seq": max_seq, "deleted_rows": deleted,
                "remaining_rows": remaining}

    def status(self) -> dict[str, Any]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT COUNT(*) FROM events").fetchone()[0]
            snap = self._conn.execute(
                "SELECT max_seq, created_at FROM snapshot WHERE id=1"
            ).fetchone()
        return {
            "enabled": True,
            "db_path": self._path,
            "journal_rows": rows,
            "snapshot_seq": seq_or_none(snap[0]) if snap else None,
            "snapshot_at": past_epoch_or_none(snap[1], self._now())
            if snap else None,
            "recorded": self._recorded,
            "record_errors": self._record_errors,
            "compactions": self._compactions,
            "retention_seconds": self._retention,
            "restore": dict(self._restore_info),
        }


def attach_persistence(
    engine: AvatarStateEngine, db_path: str, **kwargs: Any
) -> AvatarStateStore:
    """建 store、恢复、挂 sink，一步完成。"""
    store = AvatarStateStore(db_path, **kwargs)
    try:
        store.attach(engine)
    except Exception:
        # 恢复失败不留悬空 SQLite 连接/WAL 锁（资源释放）。
        store.close()
        raise
    return store
