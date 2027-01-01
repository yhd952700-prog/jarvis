"""Execution Journal — 让 ExecutionEngine 在进程崩溃后能从断点继续。

## 为什么需要它

在加这一层之前，贾维斯的执行状态**100% 只存在于内存**：

- `Task.status` 是 dataclass 字段，进程没了就没了
- `ExecutionEngine.create_checkpoint()` 构造的是**纯内存 dict**，且
  `execute_goal` / `_execute_plan` / `_execute_task` **从未调用它**
  （docstring 声称 "for rollback"，但全文件没有任何 rollback 实现）
- 没有 `execution_id`：`Task.id` 是 `uuid4()[:8]`，每次gui他都变

后果：**长任务跑到一半进程崩溃 = 全部从头再来**，已完成的副作用（比如已经
发出去的消息、已经写过的文件）会在重跑时被执行第二次。

## 设计取舍（刻意的最小化）

1. **默认关闭**。 `ExecutionEngine(journal=None)` 与历史行为逐字节一致，
   与 `capability_executor` 那条依赖注入接缝同一哲学：不注入就不生效。
2. **恢复按 task 名字匹配，不按 id**。 id 是随机的，跨进程必然对不上；
   `GoalDecomposer` 对同一目标描述是确定性的，因此名字可以跨进程稳定。
3. **每条事件立即 commit**。 崩溃是硬kill（`kill -9` / TerminateProcess），
   没有机会跑 `finally` 或 `atexit`，所以 journal 不能攒批落在死后 flush。
4. **append-only**。 不更新、不删除 —— 事件序列本身就是唯一真源，
   当前状态由 replay 推导出来。

## 幂等键（本模块新增，2026-11-05）

`task_started` 之后、`task_completed` 之前崩溃，会留下一个**语义上无法判定**
的状态：副作用可能已经发生，也可能没有。重跑可能重复副作用，跳过可能丢工作。
仅靠 append-only 事件无法消解这个二义性 —— 必须由**副作用执行方**持有一个
跨进程稳定的幂等键，并在真正的外部系统上去重。

本模块提供那张**持久化的幂等账本**（`journal_idempotency` 表）：

- `claim_idempotency(key, ...)`：`INSERT OR IGNORE` 原子占坑。返回 `True` 表示
  这是**第一次**占坑，调用方可以执行副作用；返回 `False` 表示该键已被占，
  调用方**不得**再次执行副作用（可按需读取 `idempotent_result(key)`）。
- `remember_idempotent_result(key, **payload)`：副作用成功后把结果落盘，
  后续重复投递可直接复用。
- `release_idempotency(key)`：**仅**在确认副作用尚未发生（例如参数校验失败、
  执行前异常）时释放占坑，让重试可以真正执行。副作用已经发生就绝不该释放。

`make_idempotency_key(execution_id, task_name)` 给出跨进程稳定的键（task 名字
由 `GoalDecomposer` 确定性生成，id 则每次 uuid4 都会变，不能用作键）。

## 恢复扫描（本模块新增，2026-11-05）

`incomplete_executions()` 扫描出「有 `execution_started`、但没有
`execution_completed` / `execution_cancelled`」的 execution，并标出每个
execution 里**已开始、却无终态**的任务名。worker/scheduler 启动时据此回答：
上次进程留下了哪些半截执行、哪些任务当时正在跑（这些正是需要幂等键兜底的地方）。

## 检查点（本模块新增，2026-12-08，Phase 2 checkpoint 线）

每 N 个 `task_completed` 落一个**检查点**水位（默认 N=100，可配）：水位 seq +
已完成任务数 + 已完成任务名排序后的 sha256。检查点不是另一份真源 —— 真源
永远是 append-only 事件本身；检查点只是让续跑入口**不用全量 replay 就能
断言「水位之前的状态没被篡改」**，并让损坏/缺失变得可发现：

* `verify_checkpoint` 按水位 seq 重放比对，数/哈希任一不符即报
  `CheckpointCorruptError`（不静默续跑、不静默从头重做）；
* 无检查点行时 `resume_completed` 报 `CheckpointMissingError` —— 调用方
  必须显式调 `rebuild_checkpoint` 从事件全量重建（重建本身也是一次落盘，
  之后才能续跑）。旧 journal（检查点表出现之前已跑完的执行）走同一条重建路。

## 没做的事（诚实标注）

- 不做 plan 结构的版本化重建（恢复时重新跑一遍分解/计划，只跳过已完成的任务）
- 没有压缩/归档策略，长期运行会线性增长 —— 这是已知局限
"""

from __future__ import annotations

import hashlib
import json
import threading
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

from src.common.sqlite_connection import connect_sqlite
from src._time import utc_now
from src.common.ids import new_uuid as new_execution_id
from ...common.close_context import CloseContextMixin
from ...common.sqlite_no_mmap import apply_no_mmap
from ...common.sqlite_store import SqliteCloseMixin
from ...common.journal_value import (
    artifact_path_or_none, checkpoint_interval_or_none,
    checkpoint_row_valid, completed_names_or_none, db_path_or_none,
    event_type_or_none, execution_id_or_none, idempotency_key_or_none,
    older_than_or_none, payload_or_none, stored_json_or_none,
    stored_payload, task_name_or_none, total_expected_or_none,
    total_expected_valid)
__all__ = ["new_execution_id"]


_SCHEMA = """
CREATE TABLE IF NOT EXISTS journal_events (
    seq           INTEGER PRIMARY KEY AUTOINCREMENT,
    execution_id  TEXT NOT NULL,
    event_type    TEXT NOT NULL,
    task_name     TEXT,
    ts            TEXT NOT NULL,
    payload       TEXT
);
CREATE INDEX IF NOT EXISTS idx_journal_exec
    ON journal_events(execution_id, seq);
CREATE TABLE IF NOT EXISTS journal_idempotency (
    idempotency_key TEXT PRIMARY KEY,
    execution_id    TEXT NOT NULL,
    task_name       TEXT,
    claimed_at      TEXT NOT NULL,
    result          TEXT
);
CREATE INDEX IF NOT EXISTS idx_journal_idem_exec
    ON journal_idempotency(execution_id, task_name);
CREATE TABLE IF NOT EXISTS journal_checkpoints (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    execution_id     TEXT NOT NULL,
    watermark_seq    INTEGER NOT NULL,
    completed_count  INTEGER NOT NULL,
    completed_sha256 TEXT NOT NULL,
    total_expected   INTEGER,
    created_at       TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_journal_ckpt_exec
    ON journal_checkpoints(execution_id, id);
"""


@dataclass(frozen=True)
class JournalEvent:
    """一条已落盘的执行事件。"""

    seq: int
    execution_id: str
    event_type: str
    task_name: Optional[str]
    ts: str
    payload: Dict[str, Any]


def make_idempotency_key(execution_id: str, task_name: str) -> str:
    """Build the cross-process-stable key for one task's side effect.

    Task *names* survive restarts (the decomposer is deterministic); task
    *ids* do not (``uuid4()`` per run). So the durable key must be built from
    the execution id + task name, never from a task id.
    """
    eid = execution_id_or_none(execution_id)
    name = task_name_or_none(task_name)
    if eid is None or name is None:
        raise ValueError("invalid execution_id or task_name for idempotency key")
    return f"{eid}::{name}"


@dataclass(frozen=True)
class IncompleteExecution:
    """A journaled execution that has no terminal event (crash candidate)."""

    execution_id: str
    started_at: Optional[str]
    last_event_at: str
    last_event_type: str
    last_seq: int
    age_seconds: Optional[float]
    #: Tasks that emitted ``task_started`` but never a terminal event. These are
    #: exactly the side effects a crash left ambiguous.
    in_flight_tasks: Tuple[str, ...]
    completed_tasks: Tuple[str, ...]
    failed_tasks: Tuple[str, ...]


class CheckpointCorruptError(ValueError):
    """A stored checkpoint disagrees with the journal replay up to its watermark.

    Fail-closed: never resume past a checkpoint that does not verify, and
    never silently restart from scratch (that would swallow progress).
    Call ``rebuild_checkpoint`` to recompute from the append-only events.
    """


class CheckpointMissingError(LookupError):
    """No checkpoint row exists for this execution, but resume was requested.

    A missing checkpoint is not proof of "nothing done" — the journal may
    hold completed tasks from before checkpoints existed. Call
    ``rebuild_checkpoint`` to recompute from the events, then resume.
    """


def completed_sha256(names: Iterable[str]) -> str:
    """Stable hash of a completed-task set: sha256 of the sorted names, one per line.

    Names are judged first (journal-check-b): a bare string must
    not split per-char and a newline name must not collide with
    two names under the join. Garbage raises ValueError.
    """
    clean = completed_names_or_none(names)
    if clean is None:
        raise ValueError("invalid completed-name set for checkpoint hash")
    return hashlib.sha256("\n".join(clean).encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class JournalCheckpoint:
    """One durable checkpoint watermark for an execution."""

    id: int
    execution_id: str
    watermark_seq: int
    completed_count: int
    completed_sha256: str
    total_expected: Optional[int]
    created_at: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "execution_id": self.execution_id,
            "watermark_seq": self.watermark_seq,
            "completed_count": self.completed_count,
            "completed_sha256": self.completed_sha256,
            "total_expected": self.total_expected,
            "created_at": self.created_at,
        }


def _parse_iso(value: Optional[str]) -> Optional[datetime]:
    """Parse a journal timestamp; unparsable rows degrade to ``None`` age."""
    if not isinstance(value, str) or not value or len(value) > 128:
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    return parsed.replace(tzinfo=None) if parsed.tzinfo else parsed


class ExecutionJournal(SqliteCloseMixin, CloseContextMixin):
    """Append-only 的执行事件日志， backed by SQLite。

    用法::

        journal = ExecutionJournal("./execution-journal.db")
        engine = ExecutionEngine(journal=journal)
        engine.execute_goal(goal)          # 第一次：正常跑
        # ... 进程崩了 ...
        engine = ExecutionJournal(...)     # 重建
        engine.execute_goal(goal)          # 第二次：从断点继续
    """

    def __init__(self, db_path: str) -> None:
        clean_path = db_path_or_none(db_path)
        if clean_path is None:
            raise ValueError("invalid journal db_path shape")
        if clean_path != ":memory:":
            from pathlib import Path

            if Path(clean_path).is_dir():
                raise ValueError("journal db_path is a directory")
        self.db_path = clean_path
        db_path = clean_path
        # check_same_thread=False: the journal owns a single connection but may
        # be written from a worker thread (background goal execution) while it
        # was opened on the request thread. Writes are serialized by the caller
        # / journal lock, so disabling the same-thread guard is safe and avoids
        # "SQLite objects created in a thread can only be used in that same
        # thread" when a goal runs in the background.
        self._conn = connect_sqlite(str(db_path), timeout=10.0, check_same_thread=False)
        # 注意：必须先 connect 再设 journal mode（Windows 上顺序反了会报错，
        # 见 identity 内核持久化里的同一条坑）。
        apply_no_mmap(self._conn)  # charter decision 2: never WAL (-shm mmap + quota = SIGBUS)
        self._conn.executescript(_SCHEMA)
        self._conn.commit()
        # Serialize all connection access: the journal may be written from a
        # background goal thread while read from the request thread, and
        # multiple concurrent background goals would otherwise race on the
        # single shared connection. Reentrant: ``failed_task_names`` composes
        # ``completed_task_names`` and MUST hold the same lock across both
        # SELECTs so the two sets are read from one consistent point.
        self._lock = threading.RLock()

    # -- write -----------------------------------------------------------

    def record(
        self,
        execution_id: str,
        event_type: str,
        task_name: Optional[str] = None,
        **payload: Any,
    ) -> int:
        """追加一条事件并**立即提交**。

        立即提交是为了对抗硬 kill：进程被 `kill -9` 时没有 flush 机会，
        尚未 commit 的事件会随进程一起消失，那样 journal 就形同虚设。
        """
        eid = execution_id_or_none(execution_id)
        etype = event_type_or_none(event_type)
        tname = task_name_or_none(task_name) if task_name is not None else None
        clean = payload_or_none(payload)
        if eid is None or etype is None or clean is None or (
                task_name is not None and tname is None):
            raise ValueError("invalid journal event shape")
        with self._lock:
            cur = self._conn.execute(
                "INSERT INTO journal_events (execution_id, event_type, task_name, ts, payload)"
                " VALUES (?, ?, ?, ?, ?)",
                (
                    eid,
                    etype,
                    tname,
                    utc_now().isoformat(),
                    json.dumps(clean, ensure_ascii=False),
                ),
            )
            self._conn.commit()
        return int(cur.lastrowid or 0)

    # -- read ------------------------------------------------------------

    def events(self, execution_id: str) -> List[JournalEvent]:
        if execution_id_or_none(execution_id) is None:
            return []
        with self._lock:
            rows = self._conn.execute(
                "SELECT seq, execution_id, event_type, task_name, ts, payload"
                " FROM journal_events WHERE execution_id = ? ORDER BY seq",
                (execution_id,),
            ).fetchall()
        out: List[JournalEvent] = []
        for seq, eid, etype, tname, ts, payload in rows:
            if not isinstance(seq, int) or isinstance(seq, bool) \
                    or execution_id_or_none(eid) is None \
                    or event_type_or_none(etype) is None:
                continue
            data = stored_json_or_none(payload) or {}
            out.append(JournalEvent(
                seq, eid, etype, task_name_or_none(tname),
                ts if isinstance(ts, str) and len(ts) <= 128 else "",
                stored_payload(data)))
        return out

    def executions(self) -> List[str]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT DISTINCT execution_id FROM journal_events ORDER BY execution_id"
            ).fetchall()
        return [r[0] for r in rows if execution_id_or_none(r[0]) is not None]

    def completed_task_names(self, execution_id: str) -> Set[str]:
        """该 execution 中**已经跑完**的任务名字集合。

        这是断点续跑的唯一依据：后续 `execute_goal` 会把计划里同名任务直接
        标成 COMPLETED 而不重新执行，从而跳过已完成的副作用。
        """
        if execution_id_or_none(execution_id) is None:
            return set()
        with self._lock:
            rows = self._conn.execute(
                "SELECT DISTINCT task_name FROM journal_events"
                " WHERE execution_id = ? AND event_type = 'task_completed'"
                "   AND task_name IS NOT NULL",
                (execution_id,),
            ).fetchall()
        return {n for r in rows if (n := task_name_or_none(r[0]))}

    def completed_task_artifacts(self, execution_id: str) -> Dict[str, str]:
        """Map each completed task name to the artifact path it recorded.

        Defect E: a ``task_completed`` row proves the task ran *at some point*,
        not that its side effect is still on disk. The artifact path recorded at
        completion is what lets recovery ask the harder question -- does it still
        exist? Tasks that declared no artifact are simply absent from the map.
        """
        if execution_id_or_none(execution_id) is None:
            return {}
        with self._lock:
            rows = self._conn.execute(
                "SELECT task_name, payload FROM journal_events"
                " WHERE execution_id = ? AND event_type = 'task_completed'"
                "   AND task_name IS NOT NULL",
                (execution_id,),
            ).fetchall()
        out: Dict[str, str] = {}
        for raw_name, payload in rows:
            tname = task_name_or_none(raw_name)
            if not tname:
                continue
            data = stored_json_or_none(payload)
            path = artifact_path_or_none(
                data.get("artifact_path")) if type(data) is dict else None
            if path is not None:
                out[tname] = path
        return out

    def failed_task_names(self, execution_id: str) -> Set[str]:
        # Both SELECTs (this one and the composed ``completed_task_names``) run
        # under ONE held lock so the "failed minus completed" subtraction is
        # taken from a single consistent point -- otherwise a concurrent
        # ``task_completed`` commit landing between them makes a task look both
        # failed-and-superseded while a recovery decision reads it. RLock makes
        # the composition reentrant without re-acquiring.
        if execution_id_or_none(execution_id) is None:
            return set()
        with self._lock:
            rows = self._conn.execute(
                "SELECT DISTINCT task_name FROM journal_events"
                " WHERE execution_id = ? AND event_type = 'task_failed'"
                "   AND task_name IS NOT NULL",
                (execution_id,),
            ).fetchall()
            failed = {n for r in rows if (n := task_name_or_none(r[0]))}
            # 一条任务失败后又被重试成功时，以最后一次成功为准 —— 即不再算作失败。
            return failed - self.completed_task_names(execution_id)

    # -- checkpoints -----------------------------------------------------

    def _completed_task_names_at(self, execution_id: str, max_seq: int) -> Set[str]:
        """Completed task names replayed only up to ``max_seq`` (a watermark).

        A checkpoint verifies against the state *as of its watermark*, not the
        live state: completions landing after the checkpoint are legitimate
        and must not read as corruption.
        """
        with self._lock:
            rows = self._conn.execute(
                "SELECT DISTINCT task_name FROM journal_events"
                " WHERE execution_id = ? AND event_type = 'task_completed'"
                "   AND task_name IS NOT NULL AND seq <= ?",
                (execution_id, max_seq),
            ).fetchall()
        return {n for r in rows if (n := task_name_or_none(r[0]))}

    def _insert_checkpoint(
        self, execution_id: str, total_expected: Optional[int] = None
    ) -> JournalCheckpoint:
        """Insert a checkpoint row for the *current* replayed state. Caller holds the lock."""
        if execution_id_or_none(execution_id) is None \
                or not total_expected_valid(total_expected):
            raise ValueError("invalid checkpoint shape")
        total_expected = total_expected_or_none(total_expected)
        completed = self.completed_task_names(execution_id)
        row = self._conn.execute(
            "SELECT MAX(seq) FROM journal_events WHERE execution_id = ?",
            (execution_id,),
        ).fetchone()
        watermark = int(row[0]) if row and row[0] is not None else 0
        now = utc_now().isoformat()
        cur = self._conn.execute(
            "INSERT INTO journal_checkpoints"
            " (execution_id, watermark_seq, completed_count, completed_sha256,"
            "  total_expected, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (
                execution_id,
                watermark,
                len(completed),
                completed_sha256(completed),
                total_expected,
                now,
            ),
        )
        self._conn.commit()
        return JournalCheckpoint(
            id=int(cur.lastrowid or 0),
            execution_id=execution_id,
            watermark_seq=watermark,
            completed_count=len(completed),
            completed_sha256=completed_sha256(completed),
            total_expected=total_expected,
            created_at=now,
        )

    def record_completion_checkpoint(
        self,
        execution_id: str,
        *,
        interval: int = 100,
        total_expected: Optional[int] = None,
        force: bool = False,
    ) -> Optional[JournalCheckpoint]:
        """Persist a checkpoint every ``interval`` completions (default 100).

        Returns the new checkpoint, or ``None`` when no checkpoint is due
        (count not yet a multiple of ``interval``, zero completions, or the
        latest checkpoint already covers this exact state). The write is an
        immediate commit on the same no-mmap connection as the events, so a
        `kill -9` right after a completion can lose at most ``interval - 1``
        checkpoint watermarks — never the completed events themselves.
        """
        clean_interval = checkpoint_interval_or_none(interval)
        if execution_id_or_none(execution_id) is None \
                or clean_interval is None or type(force) is not bool \
                or not total_expected_valid(total_expected):
            raise ValueError("invalid checkpoint shape")
        interval = clean_interval
        with self._lock:
            completed = self.completed_task_names(execution_id)
            count = len(completed)
            if count == 0 and not force:
                return None
            if not force and count % interval != 0:
                return None
            latest = self.latest_checkpoint(execution_id)
            if (
                latest is not None
                and latest.completed_count == count
                and latest.completed_sha256 == completed_sha256(completed)
            ):
                return None
            return self._insert_checkpoint(execution_id, total_expected)

    def latest_checkpoint(self, execution_id: str) -> Optional[JournalCheckpoint]:
        if execution_id_or_none(execution_id) is None:
            return None
        with self._lock:
            row = self._conn.execute(
                "SELECT id, execution_id, watermark_seq, completed_count,"
                " completed_sha256, total_expected, created_at"
                " FROM journal_checkpoints WHERE execution_id = ?"
                " ORDER BY id DESC LIMIT 1",
                (execution_id,),
            ).fetchone()
        if row is None:
            return None
        if not checkpoint_row_valid(row):
            raise CheckpointCorruptError(
                "stored checkpoint row has an invalid shape; "
                "refusing to trust it")
        return JournalCheckpoint(*row)

    def verify_checkpoint(
        self,
        execution_id: str,
        checkpoint: Optional[JournalCheckpoint] = None,
    ) -> JournalCheckpoint:
        """Verify a checkpoint against the replay up to its watermark.

        Raises :class:`CheckpointMissingError` when there is no checkpoint to
        verify, :class:`CheckpointCorruptError` when the stored count/hash
        disagrees with the replay. A checkpoint that verifies only proves the
        prefix up to its watermark; completions after the watermark are
        replayed on top by the caller.
        """
        if execution_id_or_none(execution_id) is None:
            raise ValueError("invalid execution_id shape")
        cp = checkpoint if checkpoint is not None \
            else self.latest_checkpoint(execution_id)
        if cp is not None and (
                type(cp) is not JournalCheckpoint
                or cp.execution_id != execution_id
                or not checkpoint_row_valid((
                    cp.id, cp.execution_id, cp.watermark_seq,
                    cp.completed_count, cp.completed_sha256,
                    cp.total_expected, cp.created_at))):
            raise CheckpointCorruptError(
                "checkpoint has an invalid shape or belongs to "
                "another execution; refusing to trust it")
        if cp is None:
            raise CheckpointMissingError(
                "no checkpoint for this execution: refusing to "
                "assume nothing was done; rebuild from the journal events first"
            )
        with self._lock:
            row = self._conn.execute(
                "SELECT MAX(seq) FROM journal_events WHERE execution_id = ?",
                (execution_id,),
            ).fetchone()
        max_seq = int(row[0]) if row and row[0] is not None else 0
        if cp.watermark_seq > max_seq:
            raise CheckpointCorruptError(
                "checkpoint watermark is past the journal replay; "
                "refusing to resume past it")
        replayed = self._completed_task_names_at(execution_id, cp.watermark_seq)
        if (
            len(replayed) != cp.completed_count
            or completed_sha256(replayed) != cp.completed_sha256
        ):
            raise CheckpointCorruptError(
                "checkpoint disagrees with the journal replay up to "
                "its watermark; refusing to resume past it")
        return cp

    def rebuild_checkpoint(
        self,
        execution_id: str,
        *,
        total_expected: Optional[int] = None,
    ) -> JournalCheckpoint:
        """Recompute a checkpoint from the full event replay and persist it.

        The explicit safe-rebuild path after a missing/corrupt checkpoint:
        the append-only events are the truth, so rebuilding from them loses
        nothing and invents nothing. The corrupt row (if any) is left in
        place as evidence; the new row supersedes it by id order.
        """
        with self._lock:
            return self._insert_checkpoint(execution_id, total_expected)

    def resume_completed(
        self,
        execution_id: str,
        *,
        total_expected: Optional[int] = None,
    ) -> Set[str]:
        """Return the completed-task set for a resume, checkpoint-verified.

        Verifies the latest checkpoint prefix first, then returns the *full*
        current completed set (checkpoint prefix + any completions that landed
        after the watermark). Raises ``CheckpointMissingError`` /
        ``CheckpointCorruptError`` instead of silently restarting.
        """
        self.verify_checkpoint(execution_id)
        return self.completed_task_names(execution_id)

    # -- idempotency ledger ---------------------------------------------

    def claim_idempotency(
        self,
        idempotency_key: str,
        execution_id: str,
        task_name: Optional[str] = None,
    ) -> bool:
        """Atomically claim a side-effect slot. ``True`` == caller may proceed.

        The claim is durable *before* the side effect runs, so a second
        delivery (retry, reclaimed queue item, resumed execution) sees it and
        must not repeat the effect. ``INSERT OR IGNORE`` on a PRIMARY KEY is
        the atomic primitive: exactly one concurrent caller wins, including
        across processes sharing the same SQLite file.
        """
        key = idempotency_key_or_none(idempotency_key)
        eid = execution_id_or_none(execution_id)
        tname = task_name_or_none(task_name) if task_name is not None else None
        if key is None or eid is None or (task_name is not None and tname is None):
            raise ValueError("invalid idempotency claim shape")
        idempotency_key, execution_id, task_name = key, eid, tname
        with self._lock:
            cur = self._conn.execute(
                "INSERT OR IGNORE INTO journal_idempotency"
                " (idempotency_key, execution_id, task_name, claimed_at, result)"
                " VALUES (?, ?, ?, ?, NULL)",
                (idempotency_key, execution_id, task_name, utc_now().isoformat()),
            )
            self._conn.commit()
            return cur.rowcount == 1

    def idempotency_claimed(self, idempotency_key: str) -> bool:
        if idempotency_key_or_none(idempotency_key) is None:
            return False
        with self._lock:
            row = self._conn.execute(
                "SELECT 1 FROM journal_idempotency WHERE idempotency_key = ?",
                (idempotency_key,),
            ).fetchone()
        return row is not None

    def idempotency_claimed_at(
        self, idempotency_key: str
    ) -> Optional[str]:
        """When the claim was taken (ISO), or None if unclaimed.

        Lets a concurrent loser tell a fresh claim (owner likely
        still executing) from a stale one (owner crashed): the
        former is waited on, the latter is result-unknown.
        """
        if idempotency_key_or_none(idempotency_key) is None:
            return None
        with self._lock:
            row = self._conn.execute(
                "SELECT claimed_at FROM journal_idempotency"
                " WHERE idempotency_key = ?",
                (idempotency_key,),
            ).fetchone()
        return row[0] if row and type(row[0]) is str else None

    def idempotent_result(self, idempotency_key: str) -> Optional[Dict[str, Any]]:
        """The recorded outcome of a claimed side effect, if it completed."""
        if idempotency_key_or_none(idempotency_key) is None:
            return None
        with self._lock:
            row = self._conn.execute(
                "SELECT result FROM journal_idempotency WHERE idempotency_key = ?",
                (idempotency_key,),
            ).fetchone()
        if not row or row[0] is None:
            return None
        parsed = stored_json_or_none(row[0])
        return stored_payload(parsed) if parsed is not None else {}

    def remember_idempotent_result(self, idempotency_key: str, **payload: Any) -> None:
        """Persist the result of an already-claimed side effect.

        Raises ``ValueError`` when the key was never claimed: silently
        remembering a result would let a caller "prove" work it never
        registered, which is exactly the failure mode this ledger prevents.
        """
        clean = payload_or_none(payload)
        if idempotency_key_or_none(idempotency_key) is None or clean is None:
            raise ValueError("invalid idempotent result shape")
        with self._lock:
            cur = self._conn.execute(
                "UPDATE journal_idempotency SET result = ? WHERE idempotency_key = ?",
                (
                    json.dumps(clean, ensure_ascii=False),
                    idempotency_key,
                ),
            )
            self._conn.commit()
        if cur.rowcount != 1:
            raise ValueError("idempotency key was never claimed")

    def release_idempotency(self, idempotency_key: str) -> bool:
        """Release a claim whose side effect is *known not to have happened*.

        A completed (result-bearing) claim is never released: the effect is
        already out in the world, and letting a retry run it again is the
        duplicate this ledger exists to stop.
        """
        if idempotency_key_or_none(idempotency_key) is None:
            return False
        with self._lock:
            cur = self._conn.execute(
                "DELETE FROM journal_idempotency"
                " WHERE idempotency_key = ? AND result IS NULL",
                (idempotency_key,),
            )
            self._conn.commit()
            return cur.rowcount == 1

    # -- recovery scan ---------------------------------------------------

    def incomplete_executions(
        self, older_than_seconds: Optional[float] = None
    ) -> List[IncompleteExecution]:
        """Find executions with no terminal event after their latest start.

        A crash leaves ``execution_started`` behind but no
        ``execution_completed`` / ``execution_cancelled``. Re-running the
        same goal appends a *new* ``execution_started``, so the terminal
        comparison is anchored to the **latest** start — otherwise an
        execution that completed in a previous run would look terminal while
        the new run is still in flight.

        ``older_than_seconds`` filters out executions that just started (a
        scan racing a healthy in-flight run should not report it as orphaned).
        """
        if older_than_seconds is not None:
            clean_older = older_than_or_none(older_than_seconds)
            if clean_older is None:
                raise ValueError("invalid older_than_seconds")
            older_than_seconds = clean_older
        with self._lock:
            rows = self._conn.execute(
                "SELECT execution_id,"
                " MAX(CASE WHEN event_type = 'execution_started' THEN seq END),"
                " MAX(CASE WHEN event_type = 'execution_completed' THEN seq END),"
                " MAX(CASE WHEN event_type = 'execution_cancelled' THEN seq END),"
                " MAX(seq)"
                " FROM journal_events GROUP BY execution_id",
            ).fetchall()
            candidates = []
            for eid, started_seq, completed_seq, cancelled_seq, last_seq in rows:
                if execution_id_or_none(eid) is None or started_seq is None:
                    continue
                if completed_seq is not None and completed_seq > started_seq:
                    continue
                if cancelled_seq is not None and cancelled_seq > started_seq:
                    continue
                candidates.append((eid, last_seq))

            now = utc_now()
            out: List[IncompleteExecution] = []
            for eid, last_seq in candidates:
                detail = self._conn.execute(
                    "SELECT seq, task_name, event_type, ts"
                    " FROM journal_events WHERE execution_id = ? ORDER BY seq",
                    (eid,),
                ).fetchall()
                if not detail:
                    continue

                completed: Set[str] = set()
                failed: Set[str] = set()
                started_order: List[str] = []
                started_at: Optional[str] = None
                for _seq, raw_name, etype, ts in detail:
                    # Age anchors to the LATEST start (journal-check-b):
                    # a just-restarted execution must not read as
                    # orphaned from its first run's start time.
                    if etype == "execution_started" \
                            and isinstance(ts, str) and len(ts) <= 128:
                        started_at = ts
                    tname = task_name_or_none(raw_name)
                    if not tname:
                        continue
                    if etype == "task_started":
                        if tname not in started_order:
                            started_order.append(tname)
                    elif etype == "task_completed":
                        completed.add(tname)
                        failed.discard(tname)
                    elif etype == "task_failed" and tname not in completed:
                        failed.add(tname)

                in_flight = tuple(
                    name for name in started_order if name not in completed and name not in failed
                )
                dt = _parse_iso(started_at)
                age = (now - dt).total_seconds() if dt is not None else None
                if age is not None and age < 0:
                    age = None  # future/garbage ts: age unknown, not negative
                if (
                    older_than_seconds is not None
                    and age is not None
                    and age < older_than_seconds
                ):
                    continue
                last_row = detail[-1]
                out.append(
                    IncompleteExecution(
                        execution_id=eid,
                        started_at=started_at,
                        last_event_at=last_row[3] if isinstance(last_row[3], str)
                        and len(last_row[3]) <= 128 else "",
                        last_event_type=event_type_or_none(last_row[2]) or "unknown",
                        last_seq=last_seq,
                        age_seconds=age,
                        in_flight_tasks=in_flight,
                        completed_tasks=tuple(sorted(completed)),
                        failed_tasks=tuple(sorted(failed)),
                    )
                )
        return out

    # -- lifecycle -------------------------------------------------------


def derive_state(events: Iterable[JournalEvent]) -> Dict[str, Any]:
    """从事件序列推导出当前状态（纯函数，便于单测）。

    append-only 日志 + replay = 状态。此处只恢复 `ExecutionEngine` 续跑真正
    需要的那部分：哪些任务已完成、哪些失败过、这条 execution 到过哪些阶段。
    """
    completed: Set[str] = set()
    failed: Set[str] = set()
    stages: List[str] = []
    if events is None or type(events) in (str, bytes, dict):
        return {"completed": completed, "failed": failed, "stages": stages}
    try:
        iterator = iter(events)
    except TypeError:
        return {"completed": completed, "failed": failed, "stages": stages}
    for ev in iterator:
        etype = event_type_or_none(getattr(ev, "event_type", None))
        tname = task_name_or_none(getattr(ev, "task_name", None))
        if etype is None:
            continue
        if etype == "task_completed" and tname:
            completed.add(tname)
            failed.discard(tname)
        elif etype == "task_failed" and tname:
            if tname not in completed:
                failed.add(tname)
        elif etype.endswith("_started") and len(stages) < 10000:
            stages.append(etype)
    return {"completed": completed, "failed": failed, "stages": stages}
