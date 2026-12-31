"""产物索引（Artifact Index）—— 让「某次执行产出了哪些文件」可反查、可校验。

## 现状（基于真实代码，2026-11-06）

执行链里**已经**有三份与产物相关的记录，但没有一份能双向查询：

* **执行 journal**：``src/kernels/execution/_journal.py`` 的 ``journal_events``。
  ``task_completed`` 的 payload 只带一个 ``artifact_path``，由
  ``src/kernels/execution/__init__.py:936`` 的 ``artifact_path_from_output``
  从输出字典的 ``written`` / ``path`` / ``file`` 三个键里取**第一个**命中的值。
  一条任务写多个文件时，其余路径不入库。
* **目标历史**：``src/gateway/ai_management.py:1004`` 的 ``_collect_artifacts``
  把 ``capability_id == "file_write"`` 的已完成任务汇总成
  ``goal_entry["artifacts"]``（去重后的工作区相对路径字符串），随目标一起
  落 ``.jarvis_goals.json``。它丢掉了任务级归属，也没有哈希/版本。
* **文件面**：``src/gateway/files.py`` 只读浏览目录与文件内容，没有索引。

因此当前能回答「这次执行产出了什么吗？」只能靠反序列化目标 JSON 的一段
字符串列表；**不能**回答「这个文件是哪次执行写的」。同名覆盖之后更是无法
区分先后。审计链（``audit_store.db``）记录的是 principal/action/outcome，
不记录产物路径，也不能拿来当产物索引。

## 本模块定义了什么

一个 append-only 的**写入观测表**（不是文件系统镜像）：

* 主键 ``artifact_id`` = ``sha1(workspace + path_key + version)[:20]``，由
  ``(工作区, 工作区内相对路径, 第几次写入观测)`` 确定性生成。确定性是为了
  幂等：同一事件的重复投递会落到同一个主键上。
* ``version`` 是**按路径的写入序号**（第 1、2、3 次...），不是「第几种内容」。
  内容是否变过看 ``content_sha256``。这样做的理由：审计要的是「谁在第几次
  执行里写了这个路径」，内容相同也仍然是两次真实的写入。
* 每次写入都带执行归属：``execution_id`` / ``goal_id`` / ``task_id`` /
  ``task_name`` / ``correlation_id`` / ``journal_seq``。缺哪项就留 ``NULL``，
  绝不编造。

## 刻意做的取舍

1. **接线是显式可选的**。执行内核的 ``ExecutionEngine`` 增加了
   ``artifact_index=None`` 接缝：不传时行为与历史一致，传了才在任务完成后
   记一次写入观测。另有两条只读的「对账」入口
   (:meth:`ArtifactIndex.index_journal` / :meth:`ArtifactIndex.index_goal_file`)，用于补历史账。
2. **路径 fail-closed**。所有路径都过 ``src/ai/workspace.resolve_in_workspace``
   （realpath 消解 ``..`` 与符号链接）后必须落在工作区根之内；越界抛
   ``WorkspaceViolation``，绝不「看起来像相对路径就放行」。
3. **文件不在盘上也要记账**。历史产物可能已被删除；此时 ``content_sha256``
   为 ``NULL``，``verify()`` 会如实报告 ``missing``，而不是假装记录成功。
4. **不做文件系统镜像**。索引只回答「谁写的、写过几次、现在还在不在」；
   目录树仍由 ``src/gateway/files.py`` 负责。
"""

from __future__ import annotations

import hashlib
import os
import sqlite3
import threading
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from src.common.sqlite_connection import connect_sqlite
from src._time import utc_now
from src.ai.workspace import WorkspaceViolation, resolve_in_workspace, workspace_root
from src.common.close_context import CloseContextMixin
from src.common.data_paths import workspace_store_path
from src.common.index_value import (
    MAX_VERSION,
    bounded_text_or_empty,
    identity_or_none,
    optional_identity_or_none,
    path_key_or_none,
    path_text_or_none,
    recorded_at_or_empty,
    require_optional_identity,
    require_optional_seq,
    require_optional_task_name,
    require_source,
    sha256_or_none,
    size_or_none,
    source_or_none,
    task_name_or_none,
    seq_or_none,
    version_or_none,
)
from src.common.sqlite_no_mmap import apply_no_mmap
from src.common.sqlite_store import SqliteCloseMixin
from src.common.policy_value import EMPTY_DOT_SEGMENTS

__all__ = [
    "ArtifactIndex",
    "ArtifactRecord",
    "ArtifactVerification",
    "WorkspaceViolation",
    "default_index_path",
    "rewrite_workspace_paths",
]

_SCHEMA = """
CREATE TABLE IF NOT EXISTS artifact_writes (
    artifact_id      TEXT PRIMARY KEY,
    workspace        TEXT NOT NULL,
    path_key         TEXT NOT NULL,
    abs_path         TEXT NOT NULL,
    version          INTEGER NOT NULL,
    content_sha256   TEXT,
    size             INTEGER,
    execution_id     TEXT,
    goal_id          TEXT,
    correlation_id   TEXT,
    task_id          TEXT,
    task_name        TEXT,
    capability_id    TEXT,
    agent_id         TEXT,
    journal_seq      INTEGER,
    source           TEXT NOT NULL,
    recorded_at      TEXT NOT NULL,
    UNIQUE(workspace, path_key, version)
);
CREATE INDEX IF NOT EXISTS idx_artifact_exec
    ON artifact_writes(execution_id);
CREATE INDEX IF NOT EXISTS idx_artifact_goal
    ON artifact_writes(goal_id);
CREATE INDEX IF NOT EXISTS idx_artifact_task
    ON artifact_writes(task_id);
CREATE INDEX IF NOT EXISTS idx_artifact_path
    ON artifact_writes(workspace, path_key, version);
"""


def default_index_path() -> str:
    """未显式指定时的索引库位置。

    ``JARVIS_WORKSPACE_ROOT`` > ``JARVIS_DATA_DIR`` > ``<repo_root>``
    （与执行 journal / 目标历史同一套解析，见 ``src.common.data_paths``）。
    """
    return workspace_store_path("jarvis_artifacts.db")


def rewrite_workspace_paths(
    root: Optional[str] = None, db_path: Optional[str] = None
) -> int:
    """把索引里的源机绝对路径改到当前工作区根，返回改写行数。

    换机/换盘恢复后，索引库里的 ``workspace`` 与 ``abs_path`` 仍是源机的
    绝对路径，``verify()`` 会把明明随包带过来的文件报成 ``missing``。
    ``path_key`` 是工作区相对路径，用它重算新绝对路径即可，``artifact_id``
    作为历史事件标识保持不变。
    """
    root_text = path_text_or_none(root) if root is not None else None
    if root is not None and root_text is None:
        raise ValueError("root shape invalid")
    db_text = path_text_or_none(db_path) if db_path is not None else None
    if db_path is not None and db_text is None:
        raise ValueError("db_path shape invalid")
    base = os.path.abspath(root_text if root_text else workspace_root())
    db = os.path.abspath(db_text if db_text else default_index_path())
    if not os.path.isfile(db):
        return 0
    rewritten = 0
    connection = connect_sqlite(str(db), timeout=10)
    try:
        rows = connection.execute(
            "SELECT artifact_id, path_key FROM artifact_writes"
        ).fetchall()
        for artifact_id, path_key in rows:
            # Legacy traversal keys are never rewritten outside base.
            judged_key = path_key_or_none(path_key)
            if judged_key is None or identity_or_none(artifact_id) is None:
                continue
            absolute = os.path.normpath(os.path.join(base, judged_key))
            if os.path.commonpath([base, absolute]) != base:
                continue
            connection.execute(
                "UPDATE artifact_writes SET workspace = ?, abs_path = ? "
                "WHERE artifact_id = ?",
                (base, absolute, artifact_id),
            )
            rewritten += 1
        connection.commit()
        # DELETE journal（charter decision 2）：提交直接落进主库文件，没有
        # -wal 帧；CLI 恢复只拷主库文件即看到最新路径，无需 checkpoint。
    finally:
        connection.close()
    return rewritten


@dataclass(frozen=True)
class ArtifactRecord:
    """一次「写入观测」。同一条路径写 N 次就有 N 行，``version`` 递增。"""

    artifact_id: str
    workspace: str
    path: str          # 工作区内相对路径，统一为正斜杠
    abs_path: str
    version: int
    content_sha256: Optional[str]
    size: Optional[int]
    execution_id: Optional[str]
    goal_id: Optional[str]
    correlation_id: Optional[str]
    task_id: Optional[str]
    task_name: Optional[str]
    capability_id: Optional[str]
    agent_id: Optional[str]
    journal_seq: Optional[int]
    source: str
    recorded_at: str


@dataclass(frozen=True)
class ArtifactVerification:
    """对一条历史记录的**当下**校验结果。

    ``status`` 取值：
      * ``present_unchanged`` —— 文件在，哈希与记录一致；
      * ``present_changed``   —— 文件在，但内容已被改过（不是这次执行写的了）；
      * ``missing``           —— 文件已不在盘上；
      * ``unverifiable``      —— 记录时文件就不在盘上（无哈希可比）。
    """

    artifact_id: str
    status: str
    expected_sha256: Optional[str]
    actual_sha256: Optional[str]
    exists: bool


def _normalize_workspace(workspace: str) -> str:
    """把工作区根解析为真实绝对路径；不存在则拒绝（不猜一个目录）。"""
    if type(workspace) is not str or not str.strip(workspace):
        raise ValueError("workspace shape invalid")
    real = os.path.realpath(os.path.abspath(workspace))
    if not os.path.isdir(real):
        raise ValueError("workspace is not an existing directory")
    return real


def _path_key(workspace: str, path: str) -> Tuple[str, str]:
    """返回 ``(相对路径, 真实绝对路径)``；越界或指向目录即抛错。"""
    if type(path) is not str or not path:
        raise ValueError("path shape invalid")
    real = resolve_in_workspace(path, workspace)
    rel = os.path.relpath(real, workspace).replace(os.sep, "/")
    if rel in EMPTY_DOT_SEGMENTS or rel.startswith("../"):
        # 根目录本身不是产物；跨根相对路径理论上已被 resolve 拦掉，这里兜底。
        raise ValueError("path is not a workspace file")
    if os.path.isdir(real):
        raise ValueError("directory cannot be an artifact")
    return rel, real


def _hash_file(abs_path: str) -> Tuple[Optional[str], Optional[int]]:
    """内容哈希与大小；读不了返回 ``(None, None)``。

    流式哈希：大产物不整文件进内存；fifo/设备不打开（防阻塞）。
    """
    try:
        if not os.path.isfile(abs_path):
            return None, None
        digest = hashlib.sha256()
        size = 0
        with open(abs_path, "rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
                size += len(chunk)
    except OSError:
        return None, None
    return digest.hexdigest(), size


def _artifact_id(workspace: str, path_key: str, version: int) -> str:
    raw = f"{workspace}\x00{path_key}\x00{version}".encode("utf-8")
    # 非安全用途：只生成稳定的短 ID，不做完整性/防篡改校验。
    return hashlib.sha1(raw, usedforsecurity=False).hexdigest()[:20]


def _row_to_record(row: sqlite3.Row) -> Optional[ArtifactRecord]:
    """Legacy bad rows read as absent, never poison the index."""
    artifact_id = identity_or_none(row["artifact_id"])
    path_key = path_key_or_none(row["path_key"])
    version = version_or_none(row["version"])
    workspace = bounded_text_or_empty(row["workspace"])
    abs_path = bounded_text_or_empty(row["abs_path"])
    if artifact_id is None or path_key is None or version is None:
        return None
    if not workspace or not abs_path:
        return None
    return ArtifactRecord(
        artifact_id=artifact_id,
        workspace=workspace,
        path=path_key,
        abs_path=abs_path,
        version=version,
        content_sha256=sha256_or_none(row["content_sha256"]),
        size=size_or_none(row["size"]),
        execution_id=optional_identity_or_none(row["execution_id"]),
        goal_id=optional_identity_or_none(row["goal_id"]),
        correlation_id=optional_identity_or_none(row["correlation_id"]),
        task_id=optional_identity_or_none(row["task_id"]),
        task_name=task_name_or_none(row["task_name"]),
        capability_id=optional_identity_or_none(row["capability_id"]),
        agent_id=optional_identity_or_none(row["agent_id"]),
        journal_seq=seq_or_none(row["journal_seq"]),
        source=source_or_none(row["source"]) or "unknown",
        recorded_at=recorded_at_or_empty(row["recorded_at"]),
    )


def _valid_records(rows: List[sqlite3.Row]) -> List[ArtifactRecord]:
    records = [_row_to_record(row) for row in rows]
    return [record for record in records if record is not None]


class ArtifactIndex(SqliteCloseMixin, CloseContextMixin):
    """SQLite 支撑的产物写入观测索引。线程安全（单连接 + RLock）。"""

    def __init__(self, db_path: str) -> None:
        judged_db = path_text_or_none(db_path)
        if judged_db is None:
            raise ValueError("db_path shape invalid")
        db_path = judged_db
        self.db_path = db_path
        directory = os.path.dirname(os.path.abspath(db_path))
        if directory:
            os.makedirs(directory, exist_ok=True)
        # 与 execution journal 同一套取舍：跨线程共享连接，所以关掉同线程校验；
        # 并且必须先 connect 再设 journal mode（Windows 上顺序反了会报错）。
        self._conn = connect_sqlite(str(db_path), timeout=10.0, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        apply_no_mmap(self._conn)  # charter decision 2: never WAL (-shm mmap + quota = SIGBUS)
        self._conn.executescript(_SCHEMA)
        self._conn.commit()
        self._lock = threading.RLock()

    # ------------------------------------------------------------------ #
    # 读取
    # ------------------------------------------------------------------ #
    def read_rows(self, workspace: Optional[str] = None) -> List[sqlite3.Row]:
        """只读导出索引行；由本类持有锁，调用方不得直接碰 ``_conn``。"""
        if workspace is not None and type(workspace) is not str:
            return []
        sql = "SELECT * FROM artifact_writes"
        params: Tuple[Any, ...] = ()
        if workspace is not None:
            sql += " WHERE workspace = ?"
            params = (workspace,)
        sql += " ORDER BY workspace, path_key, version"
        with self._lock:
            return self._conn.execute(sql, params).fetchall()

    # ------------------------------------------------------------------ #
    # 写入
    # ------------------------------------------------------------------ #
    def record(
        self,
        *,
        workspace: str,
        path: str,
        execution_id: Optional[str] = None,
        goal_id: Optional[str] = None,
        correlation_id: Optional[str] = None,
        task_id: Optional[str] = None,
        task_name: Optional[str] = None,
        capability_id: Optional[str] = None,
        agent_id: Optional[str] = None,
        journal_seq: Optional[int] = None,
        source: str = "direct",
    ) -> ArtifactRecord:
        """记录一次写入观测并返回落库后的记录。

        幂等规则：若上一条同路径记录的 ``content_sha256`` 与本次相同，且
        ``execution_id`` / ``goal_id`` / ``task_id`` 三者完全相同，则视为同一次
        写入的重复投递（重试/续跑），直接返回已有记录，不新增版本。

        Raises:
            ValueError: workspace/path 非法。
            WorkspaceViolation: 路径越界（fail-closed）。
        """
        execution_id = require_optional_identity(execution_id, "execution_id")
        goal_id = require_optional_identity(goal_id, "goal_id")
        correlation_id = require_optional_identity(
            correlation_id, "correlation_id")
        task_id = require_optional_identity(task_id, "task_id")
        task_name = require_optional_task_name(task_name)
        capability_id = require_optional_identity(
            capability_id, "capability_id")
        agent_id = require_optional_identity(agent_id, "agent_id")
        journal_seq = require_optional_seq(journal_seq, "journal_seq")
        source = require_source(source)
        ws = _normalize_workspace(workspace)
        key, abs_path = _path_key(ws, path)
        sha, size = _hash_file(abs_path)
        recorded_at = utc_now().isoformat()

        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM artifact_writes"
                " WHERE workspace = ? AND path_key = ?",
                (ws, key),
            ).fetchall()
            valid = _valid_records(rows)
            last = max(valid, key=lambda rec: rec.version) if valid else None

            if (
                last is not None
                and sha is not None
                and last.content_sha256 == sha
                and last.execution_id == execution_id
                and last.goal_id == goal_id
                and last.task_id == task_id
            ):
                return last

            version = last.version + 1 if last is not None else 1
            if version > MAX_VERSION:
                raise ValueError("artifact version exhausted")
            artifact_id = _artifact_id(ws, key, version)
            self._conn.execute(
                "INSERT OR IGNORE INTO artifact_writes ("
                " artifact_id, workspace, path_key, abs_path, version,"
                " content_sha256, size, execution_id, goal_id, correlation_id,"
                " task_id, task_name, capability_id, agent_id, journal_seq,"
                " source, recorded_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    artifact_id, ws, key, abs_path, version,
                    sha, size, execution_id, goal_id, correlation_id,
                    task_id, task_name, capability_id, agent_id, journal_seq,
                    source, recorded_at,
                ),
            )
            self._conn.commit()
            row = self._conn.execute(
                "SELECT * FROM artifact_writes WHERE artifact_id = ?",
                (artifact_id,),
            ).fetchone()
        record = _row_to_record(row) if row is not None else None
        if record is None or record.workspace != ws \
                or record.path != key or record.version != version:
            # INSERT OR IGNORE hit a squatting legacy row with
            # the same deterministic id: never return another
            # path's record as this write's fake success.
            raise ValueError("artifact record could not be read back")
        return record

    def record_from_task_output(
        self,
        *,
        workspace: Optional[str] = None,
        output: Any,
        execution_id: Optional[str] = None,
        goal_id: Optional[str] = None,
        correlation_id: Optional[str] = None,
        task_id: Optional[str] = None,
        task_name: Optional[str] = None,
        capability_id: Optional[str] = None,
        agent_id: Optional[str] = None,
        journal_seq: Optional[int] = None,
        source: str = "kernel",
    ) -> Optional[ArtifactRecord]:
        """从一次任务输出里提取产物路径并记录；没有声明产物时返回 ``None``。

        「什么算产物」沿用执行内核的 canonical 判定
        （``src.kernels.execution.artifact_path_from_output``），本模块不另立标准。
        输出里的 ``workspace_root`` 优先于传入的 ``workspace``——工具自己报告的
        根才真正约束了那次写入。
        """
        from src.kernels.execution import artifact_path_from_output

        claimed = artifact_path_from_output(output)
        if not claimed:
            return None
        root = workspace or ""
        if isinstance(output, dict):
            reported = output.get("workspace_root")
            if isinstance(reported, str) and reported.strip():
                root = reported
        if not root:
            # 调用方（内核层）不许反向 import src.ai，产物索引是本层模块，
            # 由这里解析默认工作区根即可（与 JARVIS_WORKSPACE_ROOT 同一口径）。
            from src.ai.workspace import workspace_root

            root = workspace_root()
        return self.record(
            workspace=root,
            path=claimed,
            execution_id=execution_id,
            goal_id=goal_id,
            correlation_id=correlation_id,
            task_id=task_id,
            task_name=task_name,
            capability_id=capability_id,
            agent_id=agent_id,
            journal_seq=journal_seq,
            source=source,
        )

    # ------------------------------------------------------------------ #
    # 对账（只读事件源，不修改执行内核）
    # ------------------------------------------------------------------ #
    def index_journal(
        self,
        journal: Any,
        *,
        workspace_root: Optional[str] = None,
        source: str = "journal",
    ) -> Dict[str, int]:
        """把一份 ``ExecutionJournal`` 里已声明产物的完成事件灌进索引。

        只读：调用 journal 的公开读接口 (``executions()`` / ``events()``)，
        不写回 journal。返回 ``{"indexed": n, "skipped": m}``——``skipped`` 是
        路径越界或不再属于当前工作区的事件数（不是失败，是拒绝记账）。
        """
        ws = _normalize_workspace(workspace_root or _default_workspace_root())
        indexed = 0
        skipped = 0
        try:
            executions = journal.executions()
        except Exception:
            return {"indexed": 0, "skipped": 0}
        if type(executions) not in (list, tuple):
            return {"indexed": 0, "skipped": 0}
        scanned = 0
        for execution_id in executions[:100000]:
            try:
                events = journal.events(execution_id)
            except Exception:
                continue
            if type(events) not in (list, tuple):
                continue
            for event in events:
                scanned += 1
                if scanned > 100000:
                    return {"indexed": indexed, "skipped": skipped}
                if getattr(event, "event_type", None) != "task_completed":
                    continue
                payload = event.payload if type(
                    getattr(event, "payload", None)) is dict else {}
                claimed = payload.get("artifact_path")
                if type(claimed) is not str or not claimed:
                    continue
                try:
                    self.record(
                        workspace=ws,
                        path=claimed,
                        execution_id=execution_id,
                        goal_id=payload.get("goal_id"),
                        task_id=payload.get("task_id"),
                        task_name=getattr(event, "task_name", None),
                        journal_seq=getattr(event, "seq", None),
                        source=source,
                    )
                except (WorkspaceViolation, ValueError):
                    skipped += 1
                    continue
                indexed += 1
        return {"indexed": indexed, "skipped": skipped}

    def index_goal_file(
        self,
        goal_json_path: str,
        *,
        workspace_root: Optional[str] = None,
        source: str = "goal_json",
    ) -> Dict[str, int]:
        """把 ``.jarvis_goals.json`` 里每条目标的 ``artifacts`` 灌进索引。

        这份 JSON 的顶层是 ``{goal_id: entry}``（见
        ``src/gateway/ai_management.py:325`` 的 ``_save_goals``）。goal 级产物
        只有相对路径、没有任务归属，因此这里写入的记录 ``task_id`` 为 ``NULL``；
        需要任务级归属时以 journal 对账为准。
        """
        goal_text = path_text_or_none(goal_json_path)
        if goal_text is None:
            return {"indexed": 0, "skipped": 0}
        try:
            if os.path.getsize(goal_text) > 16 * 1024 * 1024:
                return {"indexed": 0, "skipped": 0}
            with open(goal_text, "r", encoding="utf-8") as handle:
                text = handle.read(16 * 1024 * 1024 + 1)
        except OSError:
            return {"indexed": 0, "skipped": 0}
        from src.common.atomic_value import strict_json_loads

        ok, data = strict_json_loads(text)
        if not ok or type(data) is not dict:
            return {"indexed": 0, "skipped": 0}

        ws = _normalize_workspace(workspace_root or _default_workspace_root())
        indexed = 0
        skipped = 0
        scanned = 0
        for goal_id, entry in list(data.items())[:100000]:
            if type(entry) is not dict:
                continue
            artifacts = entry.get("artifacts")
            if type(artifacts) is not list:
                continue
            seen_rel = set()
            for rel in artifacts:
                scanned += 1
                if scanned > 100000:
                    return {"indexed": indexed, "skipped": skipped}
                if type(rel) is not str or not str.strip(rel):
                    continue
                if rel in seen_rel:
                    continue
                seen_rel.add(rel)
                try:
                    self.record(
                        workspace=ws,
                        path=rel,
                        goal_id=goal_id,
                        correlation_id=entry.get("correlation_id"),
                        source=source,
                    )
                except (WorkspaceViolation, ValueError):
                    skipped += 1
                    continue
                indexed += 1
        return {"indexed": indexed, "skipped": skipped}

    # ------------------------------------------------------------------ #
    # 反查
    # ------------------------------------------------------------------ #
    def _artifacts_for(
        self, column: str, value: str, *, latest_only: bool = True
    ) -> List[ArtifactRecord]:
        """artifacts_for_execution/goal 唯一判定（backend-five22）：
        列名只来自内部常量绑定；latest_only 每路径只取最新写入。"""
        judged = identity_or_none(value)
        if judged is None:
            return []
        with self._lock:
            rows = self._conn.execute(
                f"SELECT * FROM artifact_writes WHERE {column} = ?",
                (judged,),
            ).fetchall()
        records = sorted(
            _valid_records(rows), key=lambda rec: rec.version, reverse=True)
        if latest_only is False:
            return records
        seen: set[str] = set()
        out: List[ArtifactRecord] = []
        for rec in records:
            if rec.path in seen:
                continue
            seen.add(rec.path)
            out.append(rec)
        return out

    def artifacts_for_execution(
        self, execution_id: str, *, latest_only: bool = True
    ) -> List[ArtifactRecord]:
        """给定一次执行，它产出了哪些文件（默认每条路径只取最新一次写入）。"""
        return self._artifacts_for(
            "execution_id", execution_id, latest_only=latest_only)

    def paths_for_execution(self, execution_id: str) -> List[str]:
        """只要路径列表（便于和 ``goal_entry["artifacts"]`` 直接对比）。"""
        return [rec.path for rec in self.artifacts_for_execution(execution_id)]

    def artifacts_for_goal(self, goal_id: str, *, latest_only: bool = True) -> List[ArtifactRecord]:
        return self._artifacts_for("goal_id", goal_id, latest_only=latest_only)

    def artifacts_for_task(self, task_id: str) -> List[ArtifactRecord]:
        judged = identity_or_none(task_id)
        if judged is None:
            return []
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM artifact_writes WHERE task_id = ?",
                (judged,),
            ).fetchall()
        return sorted(_valid_records(rows), key=lambda rec: rec.version)

    def history_for_file(self, path: str, *, workspace: str) -> List[ArtifactRecord]:
        """给定一个文件，它的完整写入历史（新 → 旧）。"""
        ws = _normalize_workspace(workspace)
        key, _ = _path_key(ws, path)
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM artifact_writes"
                " WHERE workspace = ? AND path_key = ?",
                (ws, key),
            ).fetchall()
        return sorted(
            _valid_records(rows), key=lambda rec: rec.version, reverse=True)

    def executions_for_file(self, path: str, *, workspace: str) -> List[Dict[str, Any]]:
        """给定一个文件，哪些执行写过它（按最近一次写入倒序）。

        返回的是**执行摘要**而不是原始行：同一执行多次写同一路径只出现一次。
        ``execution_id`` 为 ``NULL`` 的记录（goal_json 对账来的）会被跳过——
        它们没有可归因的执行。
        """
        history = self.history_for_file(path, workspace=workspace)
        grouped: Dict[Tuple[Any, Any, Any], Dict[str, Any]] = {}
        for rec in history:
            if rec.execution_id is None:
                continue
            group_key = (rec.execution_id, rec.goal_id, rec.correlation_id)
            entry = grouped.get(group_key)
            if entry is None:
                entry = {
                    "execution_id": rec.execution_id,
                    "goal_id": rec.goal_id,
                    "correlation_id": rec.correlation_id,
                    "first_seen": rec.recorded_at,
                    "last_seen": rec.recorded_at,
                    "max_version": rec.version,
                    "task_names": [],
                }
                grouped[group_key] = entry
            entry["first_seen"] = min(entry["first_seen"], rec.recorded_at)
            entry["last_seen"] = max(entry["last_seen"], rec.recorded_at)
            entry["max_version"] = max(entry["max_version"], rec.version)
            if rec.task_name and rec.task_name not in entry["task_names"]:
                entry["task_names"].append(rec.task_name)
        return sorted(
            grouped.values(), key=lambda e: e["max_version"], reverse=True)

    def latest_for_file(self, path: str, *, workspace: str) -> Optional[ArtifactRecord]:
        history = self.history_for_file(path, workspace=workspace)
        return history[0] if history else None

    # ------------------------------------------------------------------ #
    # 校验
    # ------------------------------------------------------------------ #
    def verify(self, artifact_id: str) -> ArtifactVerification:
        """检查一条历史记录里的文件**现在**还在不在、内容是否仍是那一版。"""
        judged = identity_or_none(artifact_id)
        if judged is None:
            raise KeyError("unknown artifact_id")
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM artifact_writes WHERE artifact_id = ?",
                (judged,),
            ).fetchone()
        if row is None:
            raise KeyError("unknown artifact_id")
        expected = sha256_or_none(row["content_sha256"])
        workspace = bounded_text_or_empty(row["workspace"])
        abs_path = bounded_text_or_empty(row["abs_path"])
        # Legacy rows pointing outside their workspace are never
        # read: verify must not hash arbitrary files on disk.
        contained = False
        if workspace and abs_path:
            real_ws = os.path.realpath(workspace)
            real_abs = os.path.realpath(abs_path)
            try:
                contained = os.path.commonpath(
                    [real_ws, real_abs]) == real_ws and real_abs != real_ws
            except ValueError:
                contained = False
        if not contained:
            return ArtifactVerification(
                artifact_id=judged,
                status="unverifiable",
                expected_sha256=expected,
                actual_sha256=None,
                exists=False,
            )
        actual, _ = _hash_file(real_abs)
        exists = os.path.exists(real_abs)
        if not exists:
            status = "missing"
        elif expected is None:
            status = "unverifiable"
        elif actual == expected:
            status = "present_unchanged"
        else:
            status = "present_changed"
        return ArtifactVerification(
            artifact_id=judged,
            status=status,
            expected_sha256=expected,
            actual_sha256=actual,
            exists=exists,
        )

    # ------------------------------------------------------------------ #
    # 杂项
    # ------------------------------------------------------------------ #
    def stats(self) -> Dict[str, int]:
        with self._lock:
            total = self._conn.execute(
                "SELECT COUNT(*) FROM artifact_writes"
            ).fetchone()[0]
            paths = self._conn.execute(
                "SELECT COUNT(*) FROM (SELECT DISTINCT workspace, path_key"
                " FROM artifact_writes)"
            ).fetchone()[0]
            executions = self._conn.execute(
                "SELECT COUNT(DISTINCT execution_id) FROM artifact_writes"
                " WHERE execution_id IS NOT NULL"
            ).fetchone()[0]
        return {"writes": int(total), "paths": int(paths), "executions": int(executions)}


def _default_workspace_root() -> str:
    """live 工作区根；只在对账入口未显式给根时用。"""
    from src.ai.workspace import workspace_root

    return workspace_root()
