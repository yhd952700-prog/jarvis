"""小队任务的 SQLite 存储（数据目录 ``team_tasks.db``，不落仓库）。"""

from __future__ import annotations

import threading
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.common.member_value import (
    MEMBER_AGENT_ID_MAX,
    MEMBER_KIND_MAX,
    MEMBER_NAME_MAX,
    member_flag_or_none,
    member_id_or_none,
    member_model_id_or_none,
    member_optional_text,
    member_owner_or_none,
    member_text_or_none,
    squad_member_row_out,
)
from src.common.squad_value import (
    SQUAD_DETAIL_MAX,
    SQUAD_MESSAGE_MAX,
    SQUAD_SUBTASK_STATUSES,
    SQUAD_TASK_STATUSES,
    squad_event_row_out,
    squad_id_or_none,
    squad_kind_or_none,
    squad_limit,
    squad_optional_id,
    squad_owner_or_none,
    squad_progress_or_none,
    squad_status_or_none,
    squad_subtask_row_out,
    squad_task_row_out,
    squad_text_or_none,
    squad_title_or_none,
)
from src.common.sqlite_store import SqlitePathConnectMixin
from src.common.sqlite_connection import connect_sqlite_backup_target

_SCHEMA = """
CREATE TABLE IF NOT EXISTS team_tasks (
    task_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    status TEXT NOT NULL,
    created_by TEXT NOT NULL,
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS team_subtasks (
    subtask_id TEXT PRIMARY KEY,
    task_id TEXT NOT NULL,
    kind TEXT NOT NULL,
    title TEXT NOT NULL,
    status TEXT NOT NULL,
    progress INTEGER NOT NULL DEFAULT 0,
    detail TEXT NOT NULL DEFAULT '',
    approval_id TEXT,
    run_id TEXT,
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS team_events (
    event_id TEXT PRIMARY KEY,
    task_id TEXT NOT NULL,
    kind TEXT NOT NULL,
    message TEXT NOT NULL,
    created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS team_members (
    member_id TEXT PRIMARY KEY,
    owner TEXT NOT NULL,
    kind TEXT NOT NULL,
    name TEXT NOT NULL,
    agent_id TEXT NOT NULL DEFAULT '',
    model_id TEXT,
    active INTEGER NOT NULL DEFAULT 1,
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_team_subtasks_task ON team_subtasks(task_id);
CREATE INDEX IF NOT EXISTS idx_team_events_task ON team_events(task_id);
CREATE INDEX IF NOT EXISTS idx_team_members_owner ON team_members(owner);
CREATE INDEX IF NOT EXISTS idx_team_members_kind ON team_members(owner, kind);
"""

#: 子任务状态唯一权威在 src/common/squad_value.py，此处再导出兼容。
SUBTASK_STATUSES = SQUAD_SUBTASK_STATUSES


def _default_db_path() -> str:
    from src.common.data_paths import resolve_store_path

    repo_root = Path(__file__).resolve().parents[2]
    return resolve_store_path(
        "team_tasks.db",
        repo_root / "data" / "team_tasks.db",
    )


class SquadTaskStore(SqlitePathConnectMixin):
    """小队任务库（线程安全、单文件 SQLite）。"""

    def __init__(self, path: Optional[str] = None) -> None:
        self.path = path or _default_db_path()
        directory = str(Path(self.path).parent)
        Path(directory).mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        with self._connect() as conn:
            conn.executescript(_SCHEMA)
            # 身份再收敛迁移：存量库补 agent_id 列（不可变 Agent ID
            # 关联键；member_id/name 保留兼容，不删数据）。幂等。
            columns = {
                row[1] for row in conn.execute("PRAGMA table_info(team_members)")
            }
            if "agent_id" not in columns:
                conn.execute(
                    "ALTER TABLE team_members ADD COLUMN agent_id "
                    "TEXT NOT NULL DEFAULT ''"
                )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_team_members_agent "
                "ON team_members(owner, agent_id)"
            )

    # ------------------------------------------------------------------ 任务
    def create_task(self, title: str, created_by: str) -> Dict[str, Any]:
        title = squad_title_or_none(title)
        created_by = squad_owner_or_none(created_by)
        if title is None or created_by is None:
            raise ValueError("任务标题和创建者都不能为空")
        task_id = f"team-{uuid.uuid4().hex[:12]}"
        now = time.time()
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT INTO team_tasks(task_id, title, status, created_by,"
                " created_at, updated_at) VALUES(?,?,?,?,?,?)",
                (task_id, title, "running", created_by, now, now),
            )
        return self.get_task(task_id) or {"task_id": task_id, "title": title}

    def add_subtask(
        self, task_id: str, kind: str, title: str, status: str = "queued"
    ) -> Dict[str, Any]:
        task_id = squad_id_or_none(task_id)
        kind = squad_kind_or_none(kind)
        title = squad_title_or_none(title)
        status = squad_status_or_none(status, SQUAD_SUBTASK_STATUSES)
        if task_id is None or kind is None or title is None \
                or status is None:
            raise ValueError("子任务类型、标题和状态都不能为空")
        subtask_id = f"sub-{uuid.uuid4().hex[:12]}"
        now = time.time()
        with self._lock, self._connect() as conn:
            parent = conn.execute(
                "SELECT task_id FROM team_tasks WHERE task_id=?",
                (task_id,),
            ).fetchone()
            if parent is None:
                raise ValueError("子任务所属任务不存在")
            conn.execute(
                "INSERT INTO team_subtasks(subtask_id, task_id, kind, title,"
                " status, progress, detail, created_at, updated_at)"
                " VALUES(?,?,?,?,?,0,'',?,?)",
                (subtask_id, task_id, kind, title, status, now, now),
            )
        return self.get_subtask(subtask_id) or {"subtask_id": subtask_id}

    def get_task(self, task_id: str) -> Optional[Dict[str, Any]]:
        task_id = squad_id_or_none(task_id)
        if task_id is None:
            return None
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM team_tasks WHERE task_id=?", (task_id,)
            ).fetchone()
            if row is None:
                return None
            task = squad_task_row_out(dict(row))
            if task is None:
                return None
            subs = conn.execute(
                "SELECT * FROM team_subtasks WHERE task_id=? ORDER BY created_at",
                (task_id,),
            ).fetchall()
            cleaned = [squad_subtask_row_out(dict(item)) for item in subs]
            task["subtasks"] = [item for item in cleaned if item is not None]
            return task

    def list_tasks(self, *, created_by: Optional[str] = None, limit: int = 20) -> List[Dict[str, Any]]:
        limit = squad_limit(limit)
        if created_by is not None:
            created_by = squad_owner_or_none(created_by)
            if created_by is None:
                return []
        with self._lock, self._connect() as conn:
            if created_by:
                rows = conn.execute(
                    "SELECT * FROM team_tasks WHERE created_by=? ORDER BY created_at DESC LIMIT ?",
                    (created_by, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM team_tasks ORDER BY created_at DESC LIMIT ?",
                    (limit,),
                ).fetchall()
            tasks = []
            for row in rows:
                task = squad_task_row_out(dict(row))
                if task is None:
                    continue
                subs = conn.execute(
                    "SELECT * FROM team_subtasks WHERE task_id=? ORDER BY created_at",
                    (task["task_id"],),
                ).fetchall()
                cleaned = [
                    squad_subtask_row_out(dict(item)) for item in subs]
                task["subtasks"] = [
                    item for item in cleaned if item is not None]
                tasks.append(task)
            return tasks

    def update_subtask(self, subtask_id: str, **fields: Any) -> None:
        subtask_id = squad_id_or_none(subtask_id)
        if subtask_id is None:
            return
        updates: Dict[str, Any] = {}
        if "status" in fields:
            status = squad_status_or_none(
                fields["status"], SQUAD_SUBTASK_STATUSES)
            if status is None:
                raise ValueError("子任务状态不合法")
            updates["status"] = status
        if "progress" in fields:
            progress = squad_progress_or_none(fields["progress"])
            if progress is None:
                raise ValueError("子任务进度不合法")
            updates["progress"] = progress
        if "detail" in fields:
            detail = squad_text_or_none(
                fields["detail"], SQUAD_DETAIL_MAX)
            if detail is None:
                raise ValueError("子任务详情不合法")
            updates["detail"] = detail
        for key in ("approval_id", "run_id"):
            if key in fields:
                judged = squad_optional_id(fields[key])
                if judged == "":
                    raise ValueError("子任务标识不合法")
                updates[key] = judged
        if not updates:
            return
        updates["updated_at"] = time.time()
        assignments = ", ".join(f"{key}=?" for key in updates)
        with self._lock, self._connect() as conn:
            conn.execute(
                f"UPDATE team_subtasks SET {assignments} WHERE subtask_id=?",
                (*updates.values(), subtask_id),
            )

    def update_task_status(self, task_id: str, status: str) -> None:
        task_id = squad_id_or_none(task_id)
        if task_id is None:
            return
        status = squad_status_or_none(status, SQUAD_TASK_STATUSES)
        if status is None:
            raise ValueError("任务状态不合法")
        with self._lock, self._connect() as conn:
            conn.execute(
                "UPDATE team_tasks SET status=?, updated_at=? WHERE task_id=?",
                (status, time.time(), task_id),
            )

    def get_subtask(self, subtask_id: str) -> Optional[Dict[str, Any]]:
        subtask_id = squad_id_or_none(subtask_id)
        if subtask_id is None:
            return None
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM team_subtasks WHERE subtask_id=?", (subtask_id,)
            ).fetchone()
            return squad_subtask_row_out(dict(row)) if row else None

    # ------------------------------------------------------------------ 成员
    #: 4 种小队角色（查资料/整理文件/管提醒/写代码）：只是“派活时按需建记录”
    #: 用的名字表，不是预置成员。空白开局（2026-11-14 Hughes 定）：首次打开
    #: ``GET /v1/team/members`` 不再播种这 4 人，返回空列表；派活时分发器
    #: 按 kind 需要哪种才建哪一种成员记录（``ensure_member_for_kind``），
    #: 没派过活的 kind 不在前台出现。成员表每人（owner）一份，之后可新增、
    #: 停用/启用、换模型。``model_id`` 为空 = 未指定模型，用默认模型
    #: （老实空状态，不编一个"默认是 DeepSeek"）。
    DEFAULT_MEMBERS: tuple[tuple[str, str], ...] = (
        ("research", "查资料"),
        ("files", "整理文件"),
        ("reminder", "管提醒"),
        ("code", "写代码"),
    )

    def ensure_member_for_kind(self, owner: str, kind: str) -> Optional[Dict[str, Any]]:
        """派活时按需为该 kind 建一条成员记录（只建这一种）；已有就直接返回。

        不知道的 kind 返回 None（不建记录），调用方按原有分支处理。
        """
        owner = member_owner_or_none(owner)
        kind = member_text_or_none(kind, MEMBER_KIND_MAX)
        if owner is None or kind is None:
            return None
        existing = self.get_member_by_kind(owner, kind)
        if existing is not None:
            return existing
        labels = dict(self.DEFAULT_MEMBERS)
        name = labels.get(kind)
        if name is None:
            return None
        return self.create_member(owner, kind, name)

    def list_members(self, owner: str) -> List[Dict[str, Any]]:
        """只读：返回该 owner 已有的成员；全新状态下是空列表，不再播种。"""
        owner = member_owner_or_none(owner)
        if owner is None:
            return []
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM team_members WHERE owner=? ORDER BY created_at",
                (owner,),
            ).fetchall()
            cleaned = [squad_member_row_out(dict(row)) for row in rows]
            return [row for row in cleaned if row is not None]

    def get_member(self, member_id: str, owner: Optional[str] = None) -> Optional[Dict[str, Any]]:
        member_id = member_id_or_none(member_id)
        if member_id is None:
            return None
        if owner is not None:
            owner = member_owner_or_none(owner)
            if owner is None:
                return None
        with self._lock, self._connect() as conn:
            if owner is not None:
                row = conn.execute(
                    "SELECT * FROM team_members WHERE member_id=? AND owner=?",
                    (member_id, owner),
                ).fetchone()
            else:
                row = conn.execute(
                    "SELECT * FROM team_members WHERE member_id=?", (member_id,)
                ).fetchone()
            return squad_member_row_out(dict(row)) if row else None

    def get_member_by_kind(self, owner: str, kind: str) -> Optional[Dict[str, Any]]:
        owner = member_owner_or_none(owner)
        kind = member_text_or_none(kind, MEMBER_KIND_MAX)
        if owner is None or kind is None:
            return None
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM team_members WHERE owner=? AND kind=?",
                (owner, kind),
            ).fetchone()
            return squad_member_row_out(dict(row)) if row else None

    def create_member(
        self,
        owner: str,
        kind: str,
        name: str,
        model_id: Optional[str] = None,
        agent_id: str = "",
    ) -> Dict[str, Any]:
        owner = member_owner_or_none(owner)
        kind = member_text_or_none(kind, MEMBER_KIND_MAX)
        name = member_text_or_none(name, MEMBER_NAME_MAX)
        if owner is None or kind is None or name is None:
            raise ValueError("成员类型和名字都不能为空")
        judged_model = member_model_id_or_none(model_id)
        if model_id is not None and not (
                isinstance(model_id, str) and not model_id.strip()) \
                and judged_model is None:
            raise ValueError("成员模型不合法")
        judged_agent = member_optional_text(agent_id, MEMBER_AGENT_ID_MAX)
        if judged_agent is None:
            raise ValueError("成员标识不合法")
        now = time.time()
        member_id = f"member-{uuid.uuid4().hex[:12]}"
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT INTO team_members(member_id, owner, kind, name,"
                " agent_id, model_id, active, created_at, updated_at)"
                " VALUES(?,?,?,?,?,?,1,?,?)",
                (
                    member_id, owner, kind, name,
                    judged_agent, judged_model,
                    now, now,
                ),
            )
        return self.get_member(member_id) or {"member_id": member_id}

    def update_member(self, member_id: str, owner: str, **fields: Any) -> Optional[Dict[str, Any]]:
        """改成员：名字 / 模型 / 停用启用（active 0/1）。不在自己名下返回 None。"""
        member_id = member_id_or_none(member_id)
        owner = member_owner_or_none(owner)
        if member_id is None or owner is None:
            return None
        allowed: Dict[str, Any] = {}
        if "name" in fields:
            name = member_text_or_none(fields["name"], MEMBER_NAME_MAX)
            if name is None:
                raise ValueError("成员名字不能为空")
            allowed["name"] = name
        if "model_id" in fields:
            raw = fields["model_id"]
            judged = member_model_id_or_none(raw)
            if raw is not None and not (
                    isinstance(raw, str) and not raw.strip()) \
                    and judged is None:
                raise ValueError("成员模型不合法")
            allowed["model_id"] = judged
        if "active" in fields:
            flag = member_flag_or_none(fields["active"])
            if flag is None:
                raise ValueError("成员启用状态不合法")
            allowed["active"] = 1 if flag else 0
        if "agent_id" in fields:
            agent = member_optional_text(
                fields["agent_id"], MEMBER_AGENT_ID_MAX)
            if agent is None:
                raise ValueError("成员标识不合法")
            allowed["agent_id"] = agent
        if "kind" in fields:
            kind = member_text_or_none(fields["kind"], MEMBER_KIND_MAX)
            if kind is None:
                raise ValueError("成员类型不能为空")
            allowed["kind"] = kind
        if not allowed:
            return self.get_member(member_id, owner)
        allowed["updated_at"] = time.time()
        assignments = ", ".join(f"{key}=?" for key in allowed)
        with self._lock, self._connect() as conn:
            cursor = conn.execute(
                f"UPDATE team_members SET {assignments} WHERE member_id=? AND owner=?",
                (*allowed.values(), member_id, owner),
            )
            if cursor.rowcount == 0:
                return None
        return self.get_member(member_id, owner)

    def get_member_by_agent_id(
        self, owner: str, agent_id: str
    ) -> Optional[Dict[str, Any]]:
        """按不可变 Agent ID 取成员（同 owner 内；空 id 不冒认）。"""
        agent_id = member_optional_text(agent_id, MEMBER_AGENT_ID_MAX)
        owner = member_owner_or_none(owner)
        if not agent_id or owner is None:
            return None
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM team_members WHERE owner=? AND agent_id=?",
                (owner, agent_id),
            ).fetchone()
            return squad_member_row_out(dict(row)) if row else None

    def backfill_agent_ids(self, *, bots=(), employees=()) -> Dict[str, Any]:
        """存量成员补 agent_id：同 owner 内唯一名解析才补。

        Bot id 优先、其次 employee 稳定 id；重名/无此人跳过计数，
        绝不猜、绝不跨 owner 认人。有变更才整库备份（SQLite
        backup API），回滚用 :meth:`rollback_agent_id_backfill`。
        幂等：第二次零更新零备份。
        """
        import os
        import time

        from src.workbench.agent_identity import canonical_agent_id

        bots = list(bots or ())
        employees = list(employees or ())

        def _scoped(rows, owner, owner_keys):
            scoped = []
            for row in rows:
                row_owner = ""
                for key in owner_keys:
                    row_owner = str(
                        row.get(key) if isinstance(row, dict)
                        else getattr(row, key, "") or ""
                    ).strip()
                    if row_owner:
                        break
                if not row_owner or row_owner == owner:
                    scoped.append(row)
            return scoped

        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT member_id, owner, name FROM team_members "
                "WHERE agent_id IS NULL OR agent_id = ''"
            ).fetchall()
            result: Dict[str, Any] = {
                "backup_path": None,
                "updated": 0,
                "skipped_ambiguous": 0,
                "skipped_unknown": 0,
            }
            plan = []
            for row in rows:
                owner = str(row["owner"] or "")
                resolution = canonical_agent_id(
                    row["name"],
                    bots=_scoped(bots, owner, ("owner", "owner_principal")),
                    employees=_scoped(
                        employees,
                        owner,
                        ("owner_account_id", "owner", "owner_principal"),
                    ),
                )
                if resolution.ambiguous:
                    result["skipped_ambiguous"] += 1
                elif not resolution.agent_id:
                    result["skipped_unknown"] += 1
                else:
                    plan.append((row["member_id"], resolution.agent_id))
            if not plan:
                return result
            stamp = int(time.time())
            backup_path = f"{self.path}.bak-identity-backfill-{stamp}"
            seq = 1
            while os.path.exists(backup_path):
                seq += 1
                backup_path = f"{self.path}.bak-identity-backfill-{stamp}-{seq}"
            dest = connect_sqlite_backup_target(backup_path)
            try:
                conn.backup(dest)
            finally:
                dest.close()
            result["backup_path"] = backup_path
            for member_id, agent_id in plan:
                cursor = conn.execute(
                    "UPDATE team_members SET agent_id=? WHERE member_id=? "
                    "AND (agent_id IS NULL OR agent_id = '')",
                    (agent_id, member_id),
                )
                result["updated"] += cursor.rowcount
            conn.commit()
            return result

    def rollback_agent_id_backfill(self, backup_path: str) -> None:
        """回滚成员 agent_id 回填：整库恢复备份（备份保留不删）。"""
        from src.workbench.agent_identity import rollback_file

        with self._lock:
            rollback_file(self.path, backup_path)

    # ------------------------------------------------------------------ 事件
    def add_event(self, task_id: str, kind: str, message: str) -> None:
        task_id = squad_id_or_none(task_id)
        kind = squad_kind_or_none(kind)
        message = squad_text_or_none(message, SQUAD_MESSAGE_MAX)
        if task_id is None or kind is None or message is None:
            raise ValueError("事件类型和内容都不能为空")
        with self._lock, self._connect() as conn:
            parent = conn.execute(
                "SELECT task_id FROM team_tasks WHERE task_id=?",
                (task_id,),
            ).fetchone()
            if parent is None:
                raise ValueError("事件所属任务不存在")
            conn.execute(
                "INSERT INTO team_events(event_id, task_id, kind, message, created_at)"
                " VALUES(?,?,?,?,?)",
                (f"ev-{uuid.uuid4().hex[:12]}", task_id, kind, message, time.time()),
            )

    def list_events(self, task_id: str, *, limit: int = 50) -> List[Dict[str, Any]]:
        task_id = squad_id_or_none(task_id)
        if task_id is None:
            return []
        limit = squad_limit(limit, fallback=50)
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM team_events WHERE task_id=? ORDER BY created_at DESC LIMIT ?",
                (task_id, limit),
            ).fetchall()
            cleaned = [squad_event_row_out(dict(row)) for row in rows]
            return [row for row in cleaned if row is not None]


_team_store: Optional[SquadTaskStore] = None
_team_lock = threading.Lock()


def get_squad_task_store() -> SquadTaskStore:
    """进程级单例（测试可直接构造 ``SquadTaskStore(path)`` 绕开它）。"""
    global _team_store
    if _team_store is None:
        with _team_lock:
            if _team_store is None:
                _team_store = SquadTaskStore()
    return _team_store


__all__ = ["SUBTASK_STATUSES", "SquadTaskStore", "get_squad_task_store"]
