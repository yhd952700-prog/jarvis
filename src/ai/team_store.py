"""团队持久化（任务 6 / 7-3 Step 2）。

贾维斯底下一队的队员与队内消息事实来源：队员（5 个角色：队长
+ 查资料/整理/提醒/写代码，按需出现，没派过活时列表为空）、
队内消息记录落 jarvis_team.db。派给队员的任务实体与执行记录
自任务合一⑤前置起只写统一台账（source=team，steps/runs），
A team_tasks 存量只读；Hughes 2026-12-23 批准删旧表后，
新装不再建该表，存量库在观察窗零写入+对账零差+备份校验后
自动 DROP（见 drop_legacy_team_tasks_if_safe，失败不删）。

空白开局（Hughes 2026-11-14 ~14:33 定，前台不预摆）：全新库不
再播种 5 名固定队员；队员记录只在派活（create_task /
create_held_task）或雇佣（ensure_member）时按需建一条。已种下的
旧库不悄悄清——删数据是大事，要先问他。

队员是贾维斯的“手下”，不是 Hughes 雇佣的 AI Employee（那是
``EmployeeStore`` 里按名雇佣的另一套），也不人类组织的
``organization.py``——三套不要混用。

状态机（任务）：
    pending → running → done / failed / cancelled
    awaiting_approval → running（批了）/ rejected（拒了）/ cancelled（叫停）
失败计数按队员累计：连续失败 2 次标“已升级问 Hughes”（escalated=1），
成功一次清零。进度数字（第几步 / 共几步）只在这里算，前端只展示。
"""

from __future__ import annotations

import hashlib
import json
import logging
import math
import os
import secrets
import sqlite3
import stat
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from src.common.sqlite_connection import (
    connect_sqlite, connect_sqlite_readonly)
from src.common.ids import prefixed_id as _new_id
from src.common.data_paths import resolve_store_path
from src.common.sqlite_no_mmap import apply_no_mmap
from src.common.sqlite_store import SqliteCloseMixin
from src.common.singleton import LazySingleton
from src.common.catalog_value import base_url_or_none as _base_url_or_none
from src.common.interrupt_value import interrupt_reason as _interrupt_reason
from src.common.member_value import (
    MEMBER_AGENT_ID_MAX,
    MEMBER_KIND_MAX,
    MEMBER_MODEL_ID_MAX,
    MEMBER_NAME_MAX,
    TEAM_MEMBER_STATUSES,
    member_epoch,
    member_optional_text,
    team_member_row_out,
)

# 固定队形（7-3 §3）：队长 + 4 个固定角色，每角色默认 1 名队员。
TEAM_ROLES = ("manager", "researcher", "analyst", "reminder", "coder")

ROLE_DISPLAY_NAMES = {
    "manager": "队长·贾维斯",
    "researcher": "查资料员",
    "analyst": "整理员",
    "reminder": "提醒员",
    "coder": "写代码员",
}

TASK_PENDING = "pending"
TASK_RUNNING = "running"
TASK_DONE = "done"
TASK_FAILED = "failed"
TASK_CANCELLED = "cancelled"
# 7-3 Step 4：含危险动作的派活先挂起，等 Hughes 批了才跑。
TASK_AWAITING_APPROVAL = "awaiting_approval"
TASK_REJECTED = "rejected"
#: 队员执行回来的是“没配模型”的老实话：活根本没干，不能记 done。
#: 卡住的原因写进 error，队员回空闲，等 Hughes 配好模型再派。
TASK_NEEDS_MODEL = "needs_model"

TERMINAL_TASK_STATUSES = (
    TASK_DONE,
    TASK_FAILED,
    TASK_CANCELLED,
    TASK_REJECTED,
    TASK_NEEDS_MODEL,
)

# 连续失败几次升级问 Hughes（7-3 §6）。
ESCALATE_AFTER_FAILURES = 2

#: 本进程最早可能建任务的时间点（重启恢复的判定线，team_service 用它
#: 当 ``_PROCESS_STARTED_AT``）。
#:
#: 取**本模块**的导入时间，而不是 team_service 的导入时间：建任务必经
#: 本模块，所以本进程内新建的任务创建时间一定晚于它；team_service 是
#: 懒导入的，用它的导入时间当判定线会把“导入前刚建的本进程任务”误判
#: 成上个进程留下的中断任务——取消时先跑恢复扫荡把它标 failed，取消
#: 再去写时已是终态，只能原样返回 failed（test_list_tasks_filters_and_cancel
#: 的回归）。上个进程留下的任务创建时间一定早于本进程启动，也就早于
#: 本模块在该进程里的导入，所以这条线仍能区分新旧。
STORE_MODULE_IMPORTED_AT = time.time()

logger = logging.getLogger(__name__)

_LEDGER_CACHE: Dict[str, Any] = {}
_LEDGER_CACHE_LOCK = threading.Lock()

_SCHEMA = """
CREATE TABLE IF NOT EXISTS team_members (
    role TEXT PRIMARY KEY,
    agent_id TEXT NOT NULL,
    display_name TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'idle',
    consecutive_failures INTEGER NOT NULL DEFAULT 0,
    escalated INTEGER NOT NULL DEFAULT 0,
    updated_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS team_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    message_id TEXT NOT NULL,
    sender TEXT NOT NULL,
    receiver TEXT NOT NULL,
    kind TEXT NOT NULL,
    summary TEXT NOT NULL DEFAULT '',
    correlation_id TEXT NOT NULL DEFAULT '',
    created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_team_messages_corr
    ON team_messages(correlation_id);
"""

# 旧表观察账本：仅存量库（已有 team_tasks）才建；新装不建旧表，
# 也不建观察账本。team_tasks 本身的 DDL 已删除，永不新建。
_OBS_SCHEMA = """
CREATE TABLE IF NOT EXISTS team_task_write_obs (
    op TEXT PRIMARY KEY,
    write_count INTEGER NOT NULL DEFAULT 0,
    last_at REAL
);
CREATE TABLE IF NOT EXISTS team_task_write_obs_meta (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    epoch REAL,
    baseline_json TEXT NOT NULL DEFAULT '{}'
);
CREATE TRIGGER IF NOT EXISTS trg_team_tasks_obs_insert
AFTER INSERT ON team_tasks BEGIN
    INSERT INTO team_task_write_obs(op, write_count, last_at)
    VALUES ('insert', 1, CAST(strftime('%s','now') AS REAL))
    ON CONFLICT(op) DO UPDATE SET write_count = write_count + 1,
        last_at = excluded.last_at;
END;
CREATE TRIGGER IF NOT EXISTS trg_team_tasks_obs_update
AFTER UPDATE ON team_tasks BEGIN
    INSERT INTO team_task_write_obs(op, write_count, last_at)
    VALUES ('update', 1, CAST(strftime('%s','now') AS REAL))
    ON CONFLICT(op) DO UPDATE SET write_count = write_count + 1,
        last_at = excluded.last_at;
END;
CREATE TRIGGER IF NOT EXISTS trg_team_tasks_obs_delete
AFTER DELETE ON team_tasks BEGIN
    INSERT INTO team_task_write_obs(op, write_count, last_at)
    VALUES ('delete', 1, CAST(strftime('%s','now') AS REAL))
    ON CONFLICT(op) DO UPDATE SET write_count = write_count + 1,
        last_at = excluded.last_at;
END;
"""


def default_team_db() -> str:
    return resolve_store_path(
        "jarvis_team.db",
        Path(__file__).resolve().parents[2] / "jarvis_team.db",
        env_var="JARVIS_TEAM_DB",
    )


def _row_to_member(row: sqlite3.Row) -> Optional[Dict[str, Any]]:
    # P6 model fields judged in member_value; Key never stored here.
    return team_member_row_out(dict(row), TEAM_ROLES)


def _row_to_task(row: sqlite3.Row) -> Dict[str, Any]:
    keys = set(row.keys())
    return {
        "task_id": row["task_id"],
        "role": row["role"],
        "agent_id": row["agent_id"],
        "title": row["title"],
        "plan_id": row["plan_id"],
        "status": row["status"],
        "step_index": row["step_index"],
        "step_total": row["step_total"],
        "result_text": row["result_text"],
        "artifacts": json.loads(row["artifacts_json"] or "[]"),
        "sources": json.loads(row["sources_json"] or "[]"),
        "error": row["error"],
        "tokens_used": row["tokens_used"],
        "tokens_estimated": bool(row["tokens_estimated"]),
        "created_at": row["created_at"],
        "started_at": row["started_at"],
        "ended_at": row["ended_at"],
        "correlation_id": row["correlation_id"],
        # 待批任务的恢复信息（队长 id / 队员 id / 超时 / 危险种类），批了才跑。
        "meta": json.loads(row["meta_json"] or "{}") if "meta_json" in keys else {},
    }


#: I/J v63: awaiting_approval held tasks are persistent records
#: (ledger entity + steps + runs, plus a team message per dispatch).
#: Creation had no admission limit at all -- probe created 60/60 held
#: tasks with zero rejection, so a looping dispatcher could flood the
#: approval queue and ledger without bound, and stop_all/recover only
#: ever scan the first 200. Cap enforced atomically in
#: create_held_task (count + create under the store lock, counting
#: persisted awaiting rows so a restart cannot reset the budget);
#: approving/rejecting/cancelling frees a slot by leaving the status.
DEFAULT_TEAM_MAX_HELD_TASKS = 32
_HELD_MAX_ENV = "JARVIS_TEAM_MAX_HELD_TASKS"


def _team_max_held_tasks() -> int:
    try:
        value = int((os.environ.get(_HELD_MAX_ENV) or "").strip())
    except (TypeError, ValueError):
        return DEFAULT_TEAM_MAX_HELD_TASKS
    return max(1, min(256, value))


class HeldTaskLimitError(RuntimeError):
    """待批挂起任务已达上限：快速失败、可重试，不建单不落账。"""


class TeamStore(SqliteCloseMixin):
    """队伍、队员任务与队内消息的 SQLite 存取。"""

    def __init__(self, db_path: Optional[str] = None,
                 ledger_path: Optional[str] = None) -> None:
        self._explicit_db_path = db_path is not None
        self._ledger_path = ledger_path
        self._ledger_obj: Any = None
        self._db_path = str(db_path or default_team_db())
        directory = os.path.dirname(os.path.abspath(self._db_path))
        if directory:
            os.makedirs(directory, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = connect_sqlite(str(self._db_path), timeout=10.0, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        apply_no_mmap(self._conn)  # charter decision 2: never WAL (-shm mmap + quota = SIGBUS)
        self._conn.execute("PRAGMA synchronous=NORMAL")
        self._conn.execute("PRAGMA busy_timeout=10000")
        self._legacy_present = False
        self._obs_epoch_at_open: Optional[float] = None
        self._legacy_drop_report: Optional[Dict[str, Any]] = None
        with self._lock:
            existing = {
                row[0] for row in self._conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'")
            }
            self._conn.executescript(_SCHEMA)
            self._conn.commit()
            # 新装/已删表：不建 team_tasks 也不建观察账本。
            self._legacy_present = "team_tasks" in existing
            if self._legacy_present:
                try:
                    if "team_task_write_obs_meta" not in existing:
                        # 跳版升级（观察账本尚不存在）：补建触发器账本，
                        # 本次只开窗不删表，下次打开才凭窗内零写入删。
                        self._conn.executescript(_OBS_SCHEMA)
                        self._conn.commit()
                    self._migrate()
                    row = self._conn.execute(
                        "SELECT epoch FROM team_task_write_obs_meta"
                        " WHERE id=1"
                    ).fetchone()
                    epoch = row[0] if row is not None else None
                    # epoch 非数/非正/非有限即账本损坏：不作删表依据，
                    # 也不在构造期抛错拖垮启动（fail-closed 留表）。
                    self._obs_epoch_at_open = (
                        float(epoch)
                        if isinstance(epoch, (int, float))
                        and not isinstance(epoch, bool)
                        and math.isfinite(epoch) and epoch > 0
                        else None)
                    # 停写已落地：观察窗无 epoch 时自动开窗，已有不重置。
                    # 本次新开的 epoch 不作删表依据（_obs_epoch_at_open
                    # 保持 None），防零观察假零。
                    self._begin_observation_if_absent_locked()
                except Exception:  # noqa: BLE001 - 账本损坏留表不崩启动
                    logger.exception(
                        "legacy observation ledger unreadable;"
                        " keeping team_tasks")
                    self._obs_epoch_at_open = None
            else:
                self._migrate()
        if self._legacy_present and self._obs_epoch_at_open is not None:
            # 删旧表迁移：任一门失败只记日志不拖垮建队，表保留
            # 待下次打开/显式重试（fail-closed）。
            try:
                self._legacy_drop_report = \
                    self.drop_legacy_team_tasks_if_safe()
            except Exception:  # noqa: BLE001 - 迁移失败不拖垮启动
                logger.exception("legacy team_tasks drop failed")

    def _migrate(self) -> None:
        """已建库的增量列（老库没有就补，不丢数据）。"""
        task_cols = {
            row[1]
            for row in self._conn.execute("PRAGMA table_info(team_tasks)")
        }
        if task_cols and "meta_json" not in task_cols:
            self._conn.execute(
                "ALTER TABLE team_tasks ADD COLUMN meta_json TEXT NOT NULL DEFAULT '{}'"
            )
        member_cols = {
            row[1]
            for row in self._conn.execute("PRAGMA table_info(team_members)")
        }
        for column in (
            "model_config_id",
            "model_provider",
            "model_name",
            "model_base_url",
        ):
            if column not in member_cols:
                self._conn.execute(
                    f"ALTER TABLE team_members ADD COLUMN {column} TEXT NOT NULL DEFAULT ''"
                )
        self._conn.commit()

    # ── 执行记录台账面（任务合一⑤前置：停 A team_tasks 写）──
    def _ledger(self) -> Any:
        """统一台账实例（懒建）。显式 team db 路径（测试隔离）时
        台账落同目录 jarvis_tasks.db；生产默认走台账默认路径，
        与网关 get_task_ledger 同一文件。"""
        if self._ledger_obj is None:
            from src.gateway.task_ledger import TaskLedger, default_ledger_path

            if self._ledger_path:
                path = self._ledger_path
            elif self._explicit_db_path:
                path = str(Path(self._db_path).resolve().parent
                           / "jarvis_tasks.db")
            else:
                path = default_ledger_path()
            # 同路径台账进程内复用（与网关单例同理）：避免重复
            # 建实例重复跑 schema/归一，也保证读写同一连接。
            with _LEDGER_CACHE_LOCK:
                cached = _LEDGER_CACHE.get(path)
                if cached is None:
                    cached = TaskLedger(path)
                    _LEDGER_CACHE[path] = cached
            self._ledger_obj = cached
        return self._ledger_obj

    def _save_execution(self, record: Dict[str, Any]) -> Dict[str, Any]:
        meta = record.get("meta") or {}
        return self._ledger().sync_team_execution(
            record, space_id=str(meta.get("space_id") or "") or None)

    def _legacy_task(self, task_id: str) -> Optional[Dict[str, Any]]:
        if not self._legacy_present:
            return None
        try:
            with self._lock:
                row = self._conn.execute(
                    "SELECT * FROM team_tasks WHERE task_id = ?", (task_id,)
                ).fetchone()
        except sqlite3.OperationalError:
            self._legacy_present = False  # 他进程已删表
            return None
        return _row_to_task(row) if row is not None else None

    def _legacy_all_tasks(self) -> List[Dict[str, Any]]:
        if not self._legacy_present:
            return []
        try:
            with self._lock:
                rows = self._conn.execute(
                    "SELECT * FROM team_tasks"
                    " ORDER BY created_at ASC, task_id ASC"
                ).fetchall()
        except sqlite3.OperationalError:
            self._legacy_present = False  # 他进程已删表
            return []
        return [_row_to_task(row) for row in rows]

    def _all_executions(self) -> List[Dict[str, Any]]:
        """台账执行记录 ∪ A 存量（同号台账胜），创建时间升序。"""
        by_id: Dict[str, Dict[str, Any]] = {}
        for record in self._legacy_all_tasks():
            by_id[str(record["task_id"])] = record
        for record in self._ledger().list_team_executions():
            by_id[str(record["task_id"])] = record
        return sorted(
            by_id.values(),
            key=lambda r: (float(r.get("created_at") or 0),
                           str(r.get("task_id") or "")))

    _OBS_OPS = ("insert", "update", "delete")

    def _obs_triggers_valid_locked(self) -> bool:
        """触发器须同名、挂 team_tasks、且定义真往观察账本计数。

        只查名字会被同名空转触发器（BEGIN SELECT 1; END）绕过：
        窗内写入无人计数，读数假零。定义校验只认本模块历来唯一
        一代 _OBS_SCHEMA 的形状（账本表名 + 对应 op 字面量）。"""
        rows = {
            row[0]: (row[1], row[2] or "")
            for row in self._conn.execute(
                "SELECT name, tbl_name, sql FROM sqlite_master"
                " WHERE type='trigger'")
        }
        for op in self._OBS_OPS:
            entry = rows.get(f"trg_team_tasks_obs_{op}")
            if entry is None or entry[0] != "team_tasks":
                return False
            sql = entry[1].lower()
            if ("team_task_write_obs" not in sql
                    or f"'{op}'" not in sql
                    or "write_count" not in sql):
                return False
        return True

    def _begin_observation_if_absent_locked(self) -> None:
        row = self._conn.execute(
            "SELECT epoch FROM team_task_write_obs_meta WHERE id=1"
        ).fetchone()
        if row is not None and row[0] is not None:
            return
        if not self._obs_triggers_valid_locked():
            # 触发器缺失/空转时开窗是假观察：不开，gate 保持失效。
            return
        counts = {
            r[0]: int(r[1]) for r in self._conn.execute(
                "SELECT op, write_count FROM team_task_write_obs")
        }
        self._conn.execute(
            "INSERT INTO team_task_write_obs_meta(id, epoch, baseline_json)"
            " VALUES (1, ?, ?)"
            " ON CONFLICT(id) DO UPDATE SET epoch=excluded.epoch,"
            " baseline_json=excluded.baseline_json",
            (time.time(), json.dumps(counts)),
        )
        self._conn.commit()

    # ── 任务合一④观察窗（删 A team_tasks 表前置门）──
    # 触发器计全部写者（含未来/外部连接）的 INSERT/UPDATE/DELETE；
    # epoch 须在停写落地后由 begin 显式开启，epoch 前写入只作基线
    # 不污染窗内读数。无 epoch/触发器缺失/账本损坏一律 fail-closed：
    # gate_valid=False、zero_writes=False，绝不读成零写入。
    _OBS_TRIGGERS = (
        "trg_team_tasks_obs_insert",
        "trg_team_tasks_obs_update",
        "trg_team_tasks_obs_delete",
    )

    def begin_task_write_observation(self) -> Dict[str, Any]:
        """开启观察窗：记 epoch 与当前计数基线。停写后才可调用。

        旧表已删/新装时无窗可开，返回已删状态，绝不复活旧表。
        重置 epoch 后本进程内不再删表（删表只认打开时已存在的
        epoch），须重新打开凭新窗零写入执行。"""
        if not self._legacy_present:
            return self.task_write_observation()
        with self._lock:
            try:
                if not self._obs_triggers_valid_locked():
                    # 触发器缺失/空转：重置 epoch 也只是假观察，
                    # 不重置、不掩盖，gate 保持失效。
                    return self.task_write_observation()
                counts = {
                    row[0]: int(row[1])
                    for row in self._conn.execute(
                        "SELECT op, write_count FROM team_task_write_obs"
                    )
                }
                self._conn.execute(
                    "INSERT INTO team_task_write_obs_meta"
                    "(id, epoch, baseline_json)"
                    " VALUES (1, ?, ?)"
                    " ON CONFLICT(id) DO UPDATE SET epoch=excluded.epoch,"
                    " baseline_json=excluded.baseline_json",
                    (time.time(), json.dumps(counts)),
                )
                self._conn.commit()
            except Exception:  # noqa: BLE001 - 账本损坏 fail-closed
                logger.exception("begin observation failed")
        return self.task_write_observation()

    def task_write_observation(self) -> Dict[str, Any]:
        """观察读数。zero_writes 仅 gate 有效且窗内差分全零时为真；
        零写入只表示窗内未见写入，不构成删表授权（Hughes 批准另行）。"""
        if not self._legacy_present:
            return {
                "gate_valid": True, "zero_writes": True, "dropped": True,
                "epoch": None, "writes_since_epoch": 0,
                "by_op": {"insert": 0, "update": 0, "delete": 0},
                "reason": "legacy team_tasks dropped",
            }
        out: Dict[str, Any] = {
            "gate_valid": False, "zero_writes": False, "dropped": False,
            "epoch": None, "writes_since_epoch": None,
            "by_op": {}, "reason": "",
        }
        try:
            with self._lock:
                # 他进程已删旧表：同步在位状态，报已删不报 gate 失效。
                present = self._conn.execute(
                    "SELECT 1 FROM sqlite_master"
                    " WHERE type='table' AND name='team_tasks'"
                ).fetchone()
                if present is None:
                    self._legacy_present = False
                    return {
                        "gate_valid": True, "zero_writes": True,
                        "dropped": True, "epoch": None,
                        "writes_since_epoch": 0,
                        "by_op": {"insert": 0, "update": 0, "delete": 0},
                        "reason": "legacy team_tasks dropped",
                    }
                if not self._obs_triggers_valid_locked():
                    out["reason"] = "observation triggers missing or inert"
                    return out
                meta = self._conn.execute(
                    "SELECT epoch, baseline_json"
                    " FROM team_task_write_obs_meta WHERE id=1"
                ).fetchone()
                if meta is None or meta[0] is None:
                    out["reason"] = "observation epoch not started"
                    return out
                epoch = meta[0]
                if (not isinstance(epoch, (int, float))
                        or isinstance(epoch, bool)
                        or not math.isfinite(epoch) or epoch <= 0
                        or epoch > time.time() + 300):
                    # 非数/非正/远未来 epoch 不是真观察窗起点。
                    out["reason"] = "observation epoch corrupt"
                    return out
                baseline = json.loads(meta[1] or "{}")
                if not isinstance(baseline, dict):
                    out["reason"] = "observation baseline corrupt"
                    return out
                counts = {
                    row[0]: row[1]
                    for row in self._conn.execute(
                        "SELECT op, write_count FROM team_task_write_obs"
                    )
                }
            # 账本一致性：计数只增不减。counts<baseline（账本行被清/
            # 基线被抬高）、负数、非整数、未知 op 一律账本损坏
            # fail-closed，绝不用 max(0, 差分) 把窗内写入掩盖成零。

            def _valid_counts(values: Dict[Any, Any]) -> bool:
                return all(
                    op in self._OBS_OPS
                    and isinstance(value, int)
                    and not isinstance(value, bool) and value >= 0
                    for op, value in values.items())

            if not _valid_counts(baseline) or not _valid_counts(counts):
                out["reason"] = "observation ledger corrupt"
                return out
            if any(counts.get(op, 0) < baseline.get(op, 0)
                   for op in self._OBS_OPS):
                out["reason"] = "observation ledger inconsistent"
                return out
            by_op = {
                op: counts.get(op, 0) - baseline.get(op, 0)
                for op in self._OBS_OPS
            }
            total = sum(by_op.values())
            out.update(
                gate_valid=True, epoch=float(meta[0]),
                writes_since_epoch=total, by_op=by_op,
                zero_writes=(total == 0),
                reason="" if total == 0 else "writes observed in window",
            )
            return out
        except Exception as exc:  # 账本损坏 fail-closed，不读成零
            out["reason"] = f"observation unreadable: {type(exc).__name__}"
            return out

    # ── 任务合一⑤删 A 旧表（Hughes 2026-12-23 批准）──

    @staticmethod
    def _legacy_rows_hash(records: List[Dict[str, Any]]) -> str:
        payload = json.dumps(
            records, sort_keys=True, ensure_ascii=False, default=str)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def _backup_legacy_db(self, rows_hash: str, row_count: int) -> str:
        """删表前整库备份到同目录并校验。

        文件名按存量哈希定名：同存量重试复用已校验备份，不堆
        副本。校验是整库的：普通文件（非符号链接）、
        integrity_check 通过、members/messages/team_tasks 三表
        齐全、存量行数+哈希一致；复用时强制 0600。既有备份
        校验不过不永久阻断重试：隔离改名留底后重建新备份，
        重建再失败才抛错（调用方 fail-closed 不删表）。"""
        backup = f"{self._db_path}.team-tasks-backup-{rows_hash[:16]}.db"

        def verify(path: str) -> bool:
            try:
                info = os.lstat(path)
            except OSError:
                return False
            if not stat.S_ISREG(info.st_mode):
                return False
            conn = connect_sqlite_readonly(path, row_factory=True)
            try:
                integrity = [row[0] for row in conn.execute(
                    "PRAGMA integrity_check")]
                if integrity != ["ok"]:
                    return False
                tables = {
                    row[0] for row in conn.execute(
                        "SELECT name FROM sqlite_master"
                        " WHERE type='table'")
                }
                if not {"team_tasks", "team_members",
                        "team_messages"} <= tables:
                    return False
                rows = conn.execute(
                    "SELECT * FROM team_tasks"
                    " ORDER BY created_at ASC, task_id ASC").fetchall()
            finally:
                conn.close()
            records = [_row_to_task(row) for row in rows]
            return (len(records) == row_count
                    and self._legacy_rows_hash(records) == rows_hash)

        def fsync_dir(path: str) -> None:
            try:
                fd = os.open(os.path.dirname(os.path.abspath(path)),
                             os.O_RDONLY)
            except OSError:
                return  # Windows 等平台无目录 fd，文件 fsync 已做
            try:
                os.fsync(fd)
            except OSError:
                pass
            finally:
                os.close(fd)

        if os.path.lexists(backup):
            try:
                reusable = verify(backup)
            except Exception:  # noqa: BLE001 - 坏备份隔离重建
                reusable = False
            if reusable:
                if stat.S_IMODE(os.lstat(backup).st_mode) != 0o600:
                    os.chmod(backup, 0o600)
                with open(backup, "rb") as fh:
                    os.fsync(fh.fileno())
                fsync_dir(backup)
                return backup
            quarantine = (
                f"{backup}.corrupt-{int(time.time())}"
                f"-{secrets.token_hex(3)}")
            os.replace(backup, quarantine)
            logger.warning(
                "legacy backup failed verification; quarantined to %s",
                quarantine)
        tmp = f"{backup}.tmp-{os.getpid()}-{secrets.token_hex(4)}"
        try:
            fd = os.open(tmp, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            os.close(fd)
            dest = connect_sqlite(str(tmp), timeout=5.0)
            try:
                self._conn.backup(dest)
            finally:
                dest.close()
            if not verify(tmp):
                raise OSError("legacy backup verification failed")
            os.chmod(tmp, 0o600)
            with open(tmp, "rb") as fh:
                os.fsync(fh.fileno())
            os.replace(tmp, backup)
            fsync_dir(backup)
        except BaseException:
            if os.path.lexists(tmp):
                os.remove(tmp)
            raise
        return backup

    def drop_legacy_team_tasks_if_safe(self) -> Dict[str, Any]:
        """安全删 A 旧表 team_tasks + 观察触发器/账本。

        全部门同时成立才删，任一失败不删（fail-closed，可重试）：
        ①观察 epoch 在本进程打开前已存在且未被重置（本次新开窗
        不算观察）；②gate_valid 且窗内 zero_writes；③对账零差
        ——存量实体全迁台账（missing/mismatched/conflicts/
        manual_override/failures 全零）且每条存量在台账有执行
        记录（实体齐但 step 缺失先回填再复核）；④整库备份校验
        通过；⑤DROP 事务内复核观察零与存量哈希未变。
        已删/新装幂等返回 already_dropped。"""
        report: Dict[str, Any] = {
            "dropped": False, "already_dropped": False, "reason": "",
            "backup_path": None, "legacy_rows": None,
            "observation": None, "reconcile": None,
        }
        with self._lock:
            if self._legacy_present:
                # 他进程可能已删表：起手复核在位，不把已删报成
                # gate 失效（重试也永远报不出 already_dropped）。
                present = self._conn.execute(
                    "SELECT 1 FROM sqlite_master"
                    " WHERE type='table' AND name='team_tasks'"
                ).fetchone()
                if present is None:
                    self._legacy_present = False
            if not self._legacy_present:
                report.update(dropped=True, already_dropped=True,
                              reason="legacy team_tasks already absent")
                return report
            obs = self.task_write_observation()
            report["observation"] = obs
            if (self._obs_epoch_at_open is None
                    or obs.get("epoch") != self._obs_epoch_at_open):
                report["reason"] = (
                    "observation epoch not pre-existing at open;"
                    " reopen after the window")
                return report
            if not obs["gate_valid"] or not obs["zero_writes"]:
                report["reason"] = obs["reason"] or "observation gate closed"
                return report
            try:
                legacy = self._legacy_all_tasks()
            except Exception as exc:  # noqa: BLE001 - 存量坏行不删不抛
                logger.exception("legacy rows unreadable")
                report["reason"] = (
                    f"legacy rows unreadable: {type(exc).__name__}")
                return report
            report["legacy_rows"] = len(legacy)
            try:
                from src.ai.team_reconcile import reconcile_team_tasks

                ledger = self._ledger()
                reconcile_team_tasks(self, ledger, apply=True)
                missing_exec = [
                    record for record in legacy
                    if ledger.get_team_execution(
                        str(record["task_id"])) is None
                ]
                if missing_exec:
                    # 实体已对齐但执行记录 step 缺失：回填后复核；
                    # 冲突/人工接管时 sync 会抛错或覆盖，先查报告。
                    pre = reconcile_team_tasks(self, ledger, apply=False)
                    if pre["conflicts"] or pre["manual_override"]:
                        report["reconcile"] = pre
                        report["reason"] = "reconcile not zero-diff"
                        return report
                    for record in missing_exec:
                        meta = record.get("meta") or {}
                        ledger.sync_team_execution(
                            record,
                            space_id=str(meta.get("space_id") or "") or None)
                final = reconcile_team_tasks(self, ledger, apply=False)
            except Exception as exc:  # noqa: BLE001 - 失败不删
                logger.exception("legacy drop reconcile failed")
                report["reason"] = f"reconcile failed: {type(exc).__name__}"
                return report
            report["reconcile"] = {
                key: final[key] for key in (
                    "store_total", "ledger_team_total", "matched",
                    "missing_in_ledger", "mismatched", "conflicts",
                    "orphans_in_ledger", "manual_override",
                    "failure_total", "zero_diff")
            }
            if (final["missing_in_ledger"] or final["mismatched"]
                    or final["conflicts"] or final["manual_override"]
                    or final["failure_total"]):
                report["reason"] = "reconcile not zero-diff"
                return report
            still_missing = [
                str(record["task_id"]) for record in legacy
                if ledger.get_team_execution(str(record["task_id"])) is None
            ]
            if still_missing:
                report["reason"] = (
                    f"execution records missing in ledger:"
                    f" {len(still_missing)}")
                return report
            rows_hash = self._legacy_rows_hash(legacy)
            try:
                report["backup_path"] = self._backup_legacy_db(
                    rows_hash, len(legacy))
            except Exception as exc:  # noqa: BLE001 - 备份失败不删
                logger.exception("legacy drop backup failed")
                report["reason"] = f"backup failed: {type(exc).__name__}"
                return report
            try:
                self._conn.commit()
                self._conn.execute("BEGIN IMMEDIATE")
                try:
                    obs_now = self.task_write_observation()
                    rows_now = self._legacy_all_tasks()
                    if (not obs_now["gate_valid"]
                            or not obs_now["zero_writes"]
                            or obs_now.get("epoch")
                            != self._obs_epoch_at_open
                            or self._legacy_rows_hash(rows_now) != rows_hash):
                        self._conn.rollback()
                        report["reason"] = "legacy table changed during drop"
                        return report
                    for trigger in self._OBS_TRIGGERS:
                        self._conn.execute(
                            f"DROP TRIGGER IF EXISTS {trigger}")
                    self._conn.execute("DROP TABLE team_tasks")
                    self._conn.execute(
                        "DROP TABLE IF EXISTS team_task_write_obs")
                    self._conn.execute(
                        "DROP TABLE IF EXISTS team_task_write_obs_meta")
                    self._conn.commit()
                except BaseException:
                    self._conn.rollback()
                    raise
            except Exception as exc:  # noqa: BLE001 - 失败不删
                logger.exception("legacy drop transaction failed")
                report["reason"] = f"drop failed: {type(exc).__name__}"
                return report
            self._legacy_present = False
            report.update(dropped=True, reason="")
            logger.info(
                "legacy team_tasks dropped: rows=%s backup=%s",
                len(legacy), report["backup_path"])
            return report

    # ── 队员 ──

    def ensure_member(self, role: str, agent_id: Optional[str] = None) -> Dict[str, Any]:
        """按需建一条队员记录（已有就直接返回，不覆盖）。

        队员只在这里出现：派活（create_task / create_held_task）时按需建
        （执行者绑到角色上）。全新库里没有
        队员是正常的——空白开局，不预摆。
        """
        if role not in TEAM_ROLES:
            raise ValueError("unknown team role")
        judged_agent = member_optional_text(agent_id, MEMBER_AGENT_ID_MAX)
        if judged_agent is None:
            raise ValueError("member agent id is invalid")
        now = time.time()
        with self._lock:
            self._conn.execute(
                "INSERT OR IGNORE INTO team_members"
                " (role, agent_id, display_name, status, updated_at)"
                " VALUES (?, ?, ?, 'idle', ?)",
                (role, judged_agent or f"team-{role}",
                 ROLE_DISPLAY_NAMES[role], now),
            )
            if judged_agent:
                self._conn.execute(
                    "UPDATE team_members SET agent_id = ?, updated_at = ? WHERE role = ?",
                    (judged_agent, now, role),
                )
            self._conn.commit()
            return self.get_member(role)

    def get_member(self, role: str) -> Dict[str, Any]:
        if role not in TEAM_ROLES:
            raise KeyError("unknown team member role")
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM team_members WHERE role = ?", (role,)
            ).fetchone()
            member = _row_to_member(row) if row is not None else None
            if member is None:
                raise KeyError("unknown team member role")
            self._attach_task_info(member)
        return member

    def _attach_task_info(self, member: Dict[str, Any]) -> None:
        """当前任务 + 最近结果（list_members 与 get_member 共用）。

        执行记录以台账为准、A 存量只读并入（_all_executions）。"""
        mine = [t for t in self._all_executions()
                if t.get("role") == member["role"]]
        current = [t for t in mine
                   if t.get("status") in ("pending", "running")]
        member["current_task"] = current[-1] if current else None
        done = [t for t in mine if t.get("status") == "done"]
        done.sort(key=lambda t: member_epoch(t.get("ended_at")))
        member["latest_result"] = done[-1] if done else None

    def list_members(self) -> List[Dict[str, Any]]:
        """队员 + 每人当前任务（一句话 + 进度）+ 最近结果。

        当前任务 = 该角色最新一条未终态任务；没有则为 None，写“空闲”，
        不编一个假任务。最近结果 = 该角色最新一条已完成任务。
        """
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM team_members ORDER BY"
                " CASE role WHEN 'manager' THEN 0 WHEN 'researcher' THEN 1"
                " WHEN 'analyst' THEN 2 WHEN 'reminder' THEN 3 ELSE 4 END"
            ).fetchall()
            cleaned = [_row_to_member(row) for row in rows]
            members = [m for m in cleaned if m is not None]
            for member in members:
                self._attach_task_info(member)
        return members

    # ── 任务 ──

    def _new_record(self, *, role: str, title: str, plan_id: str,
                    step_total: int, correlation_id: str, status: str,
                    meta: Optional[Dict[str, Any]] = None,
                    started: bool = False) -> Dict[str, Any]:
        if role not in TEAM_ROLES:
            raise ValueError("unknown team role")
        if not title.strip():
            raise ValueError("task title must not be empty")
        task_id = _new_id("team_task")
        now = time.time()
        member = self.ensure_member(role)
        return {
            "task_id": task_id, "role": role,
            "agent_id": member["agent_id"], "title": title.strip(),
            "plan_id": plan_id, "status": status, "step_index": 0,
            "step_total": max(1, step_total), "result_text": "",
            "artifacts": [], "sources": [], "error": "",
            "tokens_used": None, "tokens_estimated": False,
            "created_at": now, "started_at": now if started else None,
            "ended_at": None, "correlation_id": correlation_id or task_id,
            "meta": dict(meta or {}),
        }

    def _set_member_status(self, role: str, status: str) -> None:
        if role not in TEAM_ROLES or status not in TEAM_MEMBER_STATUSES:
            return
        with self._lock:
            self._conn.execute(
                "UPDATE team_members SET status = ?, updated_at = ?"
                " WHERE role = ?", (status, time.time(), role))
            self._conn.commit()

    def create_task(
        self,
        *,
        role: str,
        title: str,
        plan_id: str = "",
        step_total: int = 1,
        correlation_id: str = "",
    ) -> Dict[str, Any]:
        record = self._new_record(
            role=role, title=title, plan_id=plan_id,
            step_total=step_total, correlation_id=correlation_id,
            status="running", started=True)
        self._save_execution(record)
        self._set_member_status(role, "running")
        return record

    def create_held_task(
        self,
        *,
        role: str,
        title: str,
        plan_id: str = "",
        step_total: int = 1,
        correlation_id: str = "",
        meta: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """含危险动作的派活：只登记、不执行，等批了才跑（7-3 Step 4）。

        队员不标忙（还没开始干活），任务状态为 awaiting_approval。
        执行记录（含审批 meta）只落台账 steps。

        待批总数封顶（I/J v63）：计数与建单同锁原子，满员抛
        HeldTaskLimitError 且不落任何记录；批/拒/取消离开待批状态
        即释放名额。"""
        with self._lock:
            awaiting = sum(
                1 for t in self._all_executions()
                if t.get("status") == TASK_AWAITING_APPROVAL)
            if awaiting >= _team_max_held_tasks():
                raise HeldTaskLimitError(
                    "team_held_busy: 待批任务已达上限，"
                    "请先处理已有待批再派")
            record = self._new_record(
                role=role, title=title, plan_id=plan_id,
                step_total=step_total, correlation_id=correlation_id,
                status=TASK_AWAITING_APPROVAL, meta=meta)
            self._save_execution(record)
            return record

    def mark_running(self, task_id: str) -> Dict[str, Any]:
        """待批任务被批了：awaiting_approval → running，队员标忙。"""
        task = self.get_task(task_id)
        if task["status"] != TASK_AWAITING_APPROVAL:
            raise ValueError(
                f"任务不在待批状态（现在是 {task['status']}），不能开始执行"
            )
        task = dict(task, status="running", started_at=time.time())
        self._save_execution(task)
        self._set_member_status(task["role"], "running")
        return task

    def _terminate_task(self, task_id: str, status: str,
                        default_reason: str, reason: str) -> Dict[str, Any]:
        """reject/cancel 唯一判定：终态守卫、标状态、队员回空闲。
        状态只写台账执行记录，A 存量行不改。"""
        task = self.get_task(task_id)
        if task["status"] in TERMINAL_TASK_STATUSES:
            return task
        task = dict(task, status=status,
                    error=_interrupt_reason(reason, default_reason),
                    ended_at=time.time())
        self._save_execution(task)
        self._set_member_status(task["role"], "idle")
        return task

    def reject_task(self, task_id: str, reason: str = "") -> Dict[str, Any]:
        """Hughes 拒绝：任务标 rejected，什么都没执行；队员回空闲。"""
        return self._terminate_task(task_id, "rejected", "Hughes 拒绝了", reason)

    def mark_interrupted(self, task_id: str, reason: str) -> Dict[str, Any]:
        """重启恢复：上次网关退出前还在跑的任务标失败、写清中断原因。

        与 fail_task 的区别：不计入队员连续失败（中断不是队员的错），
        队员回空闲、不标 failed / 不升级。"""
        task = self.get_task(task_id)
        if task["status"] in TERMINAL_TASK_STATUSES:
            return task
        task = dict(task, status="failed",
                    error=_interrupt_reason(reason, "任务被中断"),
                    ended_at=time.time())
        self._save_execution(task)
        self._set_member_status(task["role"], "idle")
        return task

    def set_member_model(
        self,
        role: str,
        *,
        model_config_id: str = "",
        model_provider: str = "",
        model_name: str = "",
        model_base_url: str = "",
    ) -> Dict[str, Any]:
        """P6：给一名队员配模型（只存模型配置 id 与展示信息，不存 Key）。

        严格要求队员已存在（派过活/雇过）：配模型不能成为偷偷种队员
        的口子；不存在时 get_member 抛 KeyError，网关层转 404。
        """
        if role not in TEAM_ROLES:
            raise ValueError("unknown team role")
        if role == "manager":
            raise ValueError("队长（贾维斯本体）用默认模型，不单独配")
        judged_config = member_optional_text(
            model_config_id, MEMBER_MODEL_ID_MAX)
        judged_provider = member_optional_text(
            model_provider, MEMBER_KIND_MAX)
        judged_name = member_optional_text(model_name, MEMBER_NAME_MAX)
        judged_url = _base_url_or_none(model_base_url)
        if judged_config is None or judged_provider is None \
                or judged_name is None or judged_url is None:
            raise ValueError("队员模型配置不合法")
        now = time.time()
        with self._lock:
            self.get_member(role)
            self._conn.execute(
                "UPDATE team_members SET model_config_id = ?, model_provider = ?,"
                " model_name = ?, model_base_url = ?, updated_at = ? WHERE role = ?",
                (
                    judged_config,
                    judged_provider,
                    judged_name,
                    judged_url,
                    now,
                    role,
                ),
            )
            self._conn.commit()
            return self.get_member(role)

    def get_task(self, task_id: str) -> Dict[str, Any]:
        record = self._ledger().get_team_execution(task_id)
        if record is None:
            record = self._legacy_task(task_id)
        if record is None:
            raise KeyError(f"unknown team task: {task_id}")
        return record

    def list_tasks(
        self,
        *,
        role: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        tasks = self._all_executions()
        if role:
            tasks = [t for t in tasks if t.get("role") == role]
        if status:
            tasks = [t for t in tasks if t.get("status") == status]
        tasks.sort(key=lambda t: float(t.get("created_at") or 0),
                   reverse=True)
        return tasks[:max(1, min(200, limit))]

    def list_all_tasks(self) -> List[Dict[str, Any]]:
        """全量执行记录（台账 ∪ A 存量只读，不受 list_tasks
        200 封顶；顺序按创建时间）。"""
        return self._all_executions()

    def update_progress(self, task_id: str, step_index: int) -> Dict[str, Any]:
        """推进度：第几步 / 共几步（只写台账执行记录，不改状态）。"""
        task = self.get_task(task_id)
        if task["status"] in TERMINAL_TASK_STATUSES:
            return task
        clamped = max(0, min(step_index, task["step_total"]))
        task = dict(task, step_index=clamped)
        self._save_execution(task)
        return task

    def complete_task(
        self,
        task_id: str,
        result_text: str = "",
        artifacts: Optional[Sequence[Dict[str, Any]]] = None,
        sources: Optional[Sequence[str]] = None,
        tokens_used: Optional[int] = None,
        tokens_estimated: bool = False,
    ) -> Dict[str, Any]:
        """完成：写结果 + 产物 + 来源 + 用量；队员失败计数清零。"""
        task = self.get_task(task_id)
        if task["status"] in TERMINAL_TASK_STATUSES:
            return task
        task = dict(
            task, status="done", result_text=result_text,
            artifacts=list(artifacts or []), sources=list(sources or []),
            tokens_used=tokens_used,
            tokens_estimated=bool(tokens_estimated),
            ended_at=time.time(), step_index=task["step_total"])
        self._save_execution(task)
        with self._lock:
            self._conn.execute(
                "UPDATE team_members SET status = 'idle',"
                " consecutive_failures = 0, escalated = 0, updated_at = ?"
                " WHERE role = ?", (time.time(), task["role"]))
            self._conn.commit()
        return task

    def block_task(
        self,
        task_id: str,
        error: str,
        result_text: str = "",
        artifacts: Optional[Sequence[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """卡住了（不是失败、不是完成）：队员没法干活，等外部条件。

        用于“没配模型”：状态记 ``needs_model`` 而不是 ``done``，
        结果原文照样留着。队员回空闲；不计连续失败、不升级。"""
        task = self.get_task(task_id)
        if task["status"] in TERMINAL_TASK_STATUSES:
            return task
        task = dict(
            task, status="needs_model",
            error=error or "卡住了，原因未说明",
            result_text=result_text, artifacts=list(artifacts or []),
            ended_at=time.time())
        self._save_execution(task)
        self._set_member_status(task["role"], "idle")
        return task

    def fail_task(self, task_id: str, error: str) -> Dict[str, Any]:
        """失败：写清真实原因；连续失败 2 次标“已升级问 Hughes”。"""
        task = self.get_task(task_id)
        if task["status"] in TERMINAL_TASK_STATUSES:
            return task
        task = dict(task, status="failed", error=error or "未说明原因",
                    ended_at=time.time())
        self._save_execution(task)
        member = self.ensure_member(task["role"])
        failures = member["consecutive_failures"] + 1
        with self._lock:
            self._conn.execute(
                "UPDATE team_members SET status = 'failed',"
                " consecutive_failures = ?, escalated = ?, updated_at = ?"
                " WHERE role = ?",
                (failures,
                 1 if failures >= ESCALATE_AFTER_FAILURES else 0,
                 time.time(), task["role"]))
            self._conn.commit()
        return task

    def cancel_task(self, task_id: str, reason: str = "") -> Dict[str, Any]:
        """叫停：记录标已取消；队员回空闲。正在跑的那一次调用结束后
        结果不再采用（见 team_service 派活的终态守卫）。"""
        return self._terminate_task(task_id, "cancelled", "已叫停", reason)

    # ── 队内消息 ──

    def record_message(
        self,
        *,
        message_id: str,
        sender: str,
        receiver: str,
        kind: str,
        summary: str = "",
        correlation_id: str = "",
    ) -> None:
        with self._lock:
            self._conn.execute(
                "INSERT INTO team_messages"
                " (message_id, sender, receiver, kind, summary, correlation_id, created_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?)",
                (message_id, sender, receiver, kind, summary, correlation_id, time.time()),
            )
            self._conn.commit()

    def list_messages(self, correlation_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM team_messages WHERE correlation_id = ?"
                " ORDER BY created_at ASC LIMIT ?",
                (correlation_id, max(1, min(200, limit))),
            ).fetchall()
        return [
            {
                "message_id": row["message_id"],
                "sender": row["sender"],
                "receiver": row["receiver"],
                "kind": row["kind"],
                "summary": row["summary"],
                "correlation_id": row["correlation_id"],
                "created_at": row["created_at"],
            }
            for row in rows
        ]

    # ── 汇总 ──

    def team_summary(self) -> Dict[str, Any]:
        """团队汇总：谁没完成、卡在哪一步，前端只展示不自己算。

        汇总判定唯一权威 TS 核心（team-summary.ts，IPC
        team.summary）；typed facts（状态比较 outcome/
        访问错误 outcome/在位布尔）进 IPC，role/标题/
        名称本地按索引回填；核心不可用 fail-closed
        上抛，绝不本地猜汇总结论。
        """
        from src.dual_engine.team_summary import judge_team_summary

        return judge_team_summary(self.list_members())


_store_singleton: LazySingleton[TeamStore] = LazySingleton(
    lambda: TeamStore(), close_on_reset=True)


def get_team_store() -> TeamStore:
    return _store_singleton.get()


def reset_team_store() -> None:
    """测试用：丢掉单例（调用方负责删库文件或换 JARVIS_TEAM_DB）。"""
    _store_singleton.reset()
