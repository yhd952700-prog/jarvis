"""待办草稿库：外部渠道（Gmail / WhatsApp）来的“请办的事”先落草稿。

为什么要有草稿这一层：邮件和别人发来的消息都是**数据、不是指令**。
规则命中、Owner 在 WhatsApp 里说“任务：……”时，只记一条草稿
（``status=draft``），由 Hughes 在操作台点确认后才变成真正的
小队任务（``src.team.store.SquadTaskStore``）。不确认、不自动建任务、
不自动执行；草稿本身也可以驳回（``dismissed``）。

存储：本机 SQLite（``task_drafts.db``），不落仓库、不上云。
"""

from __future__ import annotations

import threading
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.common.sqlite_store import SqlitePathConnectMixin

_SCHEMA = """
CREATE TABLE IF NOT EXISTS task_drafts (
    draft_id TEXT PRIMARY KEY,
    source TEXT NOT NULL,
    title TEXT NOT NULL,
    detail TEXT NOT NULL DEFAULT '',
    external_ref TEXT NOT NULL DEFAULT '',
    from_label TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'draft',
    account_id TEXT NOT NULL DEFAULT '',
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_task_drafts_account ON task_drafts(account_id, status);
"""

#: 草稿状态：draft（等确认）→ confirmed（已转正式任务）/ dismissed（已驳回）。
DRAFT_STATUSES = ("draft", "confirmed", "dismissed")


def _default_db_path() -> str:
    from src.common.data_paths import resolve_store_path

    repo_root = Path(__file__).resolve().parents[2]
    return resolve_store_path(
        "task_drafts.db",
        repo_root / "data" / "task_drafts.db",
        env_var="JARVIS_TASK_DRAFTS_DB",
    )


class TaskDraftStore(SqlitePathConnectMixin):
    """待办草稿库（线程安全、单文件 SQLite）。"""

    def __init__(self, path: Optional[str] = None) -> None:
        self.path = path or _default_db_path()
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        with self._connect() as conn:
            conn.executescript(_SCHEMA)

    def create(
        self,
        *,
        source: str,
        title: str,
        detail: str = "",
        external_ref: str = "",
        from_label: str = "",
        account_id: str = "",
    ) -> Dict[str, Any]:
        # External intake (mail subject/sender, WhatsApp title):
        # clean to bounded safe text; source/title must survive
        # cleaning or the draft is refused, never stored raw.
        from src.common.draft_value import (
            TASK_DRAFT_CAPS, clean_draft_body, clean_draft_label)

        source = clean_draft_label(source, TASK_DRAFT_CAPS["source"])
        title = clean_draft_label(title, TASK_DRAFT_CAPS["title"])
        if not source or not title:
            raise ValueError("待办草稿来源/标题为空或非法")
        detail = clean_draft_body(detail, TASK_DRAFT_CAPS["detail"])
        external_ref = clean_draft_label(
            external_ref, TASK_DRAFT_CAPS["external_ref"])
        from_label = clean_draft_label(
            from_label, TASK_DRAFT_CAPS["from_label"])
        account_id = clean_draft_label(
            account_id, TASK_DRAFT_CAPS["account_id"])
        draft_id = f"draft-{uuid.uuid4().hex[:12]}"
        now = time.time()
        with self._lock, self._connect() as conn:
            # 同一外部事项重复同步（邮件不标已读、webhook 重投）
            # 不重复建草稿：external_ref 非空时同来源+同账号已有
            # 行（任何状态，含已驳回）直接回已有行，不复活。
            # BEGIN IMMEDIATE 跨 store 实例串行化 check+insert。
            conn.execute("BEGIN IMMEDIATE")
            try:
                if external_ref:
                    row = conn.execute(
                        "SELECT * FROM task_drafts WHERE source = ?"
                        " AND external_ref = ? AND account_id = ?"
                        " ORDER BY created_at ASC LIMIT 1",
                        (source, external_ref, account_id),
                    ).fetchone()
                    if row is not None:
                        conn.commit()
                        existing = dict(row)
                        existing["_created"] = False
                        return existing
                conn.execute(
                    "INSERT INTO task_drafts(draft_id, source, title,"
                    " detail, external_ref, from_label, status,"
                    " account_id, created_at, updated_at)"
                    " VALUES(?,?,?,?,?,?,'draft',?,?,?)",
                    (draft_id, source, title, detail, external_ref,
                     from_label, account_id, now, now),
                )
                conn.commit()
            except Exception:
                conn.rollback()
                raise
        created = self.get(draft_id) or {
            "draft_id": draft_id, "title": title}
        created["_created"] = True
        return created

    def get(self, draft_id: str) -> Optional[Dict[str, Any]]:
        if not isinstance(draft_id, str) or not draft_id \
                or len(draft_id) > 200:
            return None
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM task_drafts WHERE draft_id = ?", (draft_id,)
            ).fetchone()
        return dict(row) if row else None

    def list(
        self, *, account_ids: Optional[List[str]] = None,
        status: str = "draft", limit: Any = 200,
    ) -> List[Dict[str, Any]]:
        if status not in DRAFT_STATUSES:
            raise ValueError(f"待办草稿状态非法：{status!r}")
        from src.common.pagination import clamp_limit

        limit = clamp_limit(limit, default=200, max_limit=1000)
        if account_ids is not None:
            # 空可见集 = 什么都看不见（旧面 IN () 直接 SQL 崩）；
            # 非字符串条目不绑参（sqlite ProgrammingError）。
            seen: List[str] = []
            for item in account_ids:
                if isinstance(item, str) and item not in seen:
                    seen.append(item)
            if not seen:
                return []
            account_ids = seen
        rows: List[Dict[str, Any]] = []
        with self._connect() as conn:
            if account_ids is None:
                rows = [dict(r) for r in conn.execute(
                    "SELECT * FROM task_drafts WHERE status = ?"
                    " ORDER BY created_at DESC, draft_id DESC LIMIT ?",
                    (status, limit),
                ).fetchall()]
            else:
                # 分块绑参，账号再多不撞 sqlite 变量上限。
                for start in range(0, len(account_ids), 400):
                    chunk = account_ids[start:start + 400]
                    placeholders = ",".join("?" for _ in chunk)
                    rows.extend(dict(r) for r in conn.execute(
                        f"SELECT * FROM task_drafts WHERE status = ?"
                        f" AND account_id IN ({placeholders})"
                        " ORDER BY created_at DESC, draft_id DESC"
                        " LIMIT ?",
                        (status, *chunk, limit),
                    ).fetchall())
                rows.sort(
                    key=lambda r: (r.get("created_at") or 0,
                                   str(r.get("draft_id") or "")),
                    reverse=True)
                rows = rows[:limit]
        return rows

    def _transition(self, draft_id: str, status: str,
                    account_ids: Optional[List[str]] = None) -> Optional[Dict[str, Any]]:
        """草稿状态迁移唯一判定（backend-five23）：confirm/dismiss
        此前逐字复制——不存在/非本人账号回 None、非 draft 原样
        返回、只改状态与 updated_at。

        原子 CAS（2026-12-25 B 片）：UPDATE 带 status='draft' 守卫，
        并发 confirm/dismiss 只有一个赢家；返回 dict 带
        ``_transitioned`` 标明本次是否真迁移——调用方只许赢家
        建任务，重复确认绝不重复建（此前已 confirmed 再确认
        仍回 confirmed，调用方据此重复建小队任务）。"""
        draft = self.get(draft_id)
        if draft is None:
            return None
        if account_ids is not None and draft.get("account_id") not in account_ids:
            return None
        stored = draft.get("status")
        if stored != "draft":
            # 存量垃圾状态：确认绝不放行，但驳回要能清掉，
            # 否则坏行永远卡在列表里无法处置。
            if not (status == "dismissed"
                    and stored not in DRAFT_STATUSES):
                draft["_transitioned"] = False
                return draft
        with self._lock, self._connect() as conn:
            cursor = conn.execute(
                "UPDATE task_drafts SET status=?, updated_at=?"
                " WHERE draft_id=? AND status=?",
                (status, time.time(), draft_id, stored),
            )
            won = cursor.rowcount > 0
        result = self.get(draft_id)
        if result is not None:
            result["_transitioned"] = won
        return result

    def revert_confirm(self, draft_id: str) -> bool:
        """确认后建任务失败时回退 confirmed -> draft（可重试）。

        只回退仍为 confirmed 的行；建任务已成功者绝不调用。
        无 task_id 列的现状下这是防「卡死 confirmed 却无任务」
        的唯一非破坏性补偿（加列/直建台账待 Hughes 批）。"""
        if not isinstance(draft_id, str) or not draft_id \
                or len(draft_id) > 200:
            return False
        with self._lock, self._connect() as conn:
            cursor = conn.execute(
                "UPDATE task_drafts SET status='draft', updated_at=?"
                " WHERE draft_id=? AND status='confirmed'",
                (time.time(), draft_id),
            )
            return cursor.rowcount > 0

    def confirm(self, draft_id: str, *, account_ids: Optional[List[str]] = None) -> Optional[Dict[str, Any]]:
        """确认一条草稿：只改状态为 confirmed 并返回它。

        转正式任务由调用方做（``TeamStore.create_task``），这样“确认”
        与“建任务”两步在调用方审计里各留一条记录，草稿本身不直接碰
        任务库。
        """
        return self._transition(draft_id, "confirmed", account_ids)

    def dismiss(self, draft_id: str, *, account_ids: Optional[List[str]] = None) -> Optional[Dict[str, Any]]:
        return self._transition(draft_id, "dismissed", account_ids)


def draft_out(draft: Dict[str, Any]) -> Dict[str, Any]:
    """草稿的对外形状（不带内部路径，只给前端展示与确认用）。

    存量坏类型（blob/数字/list）不原样出门——bytes 进 JSON
    直接崩网关响应；非字符串文本读空、非有限数时间读 None，
    不编造。"""
    import math

    def _text(key: str) -> str:
        value = draft.get(key)
        return value if isinstance(value, str) else ""

    created = draft.get("created_at")
    if isinstance(created, bool) \
            or not isinstance(created, (int, float)) \
            or not math.isfinite(created):
        created = None
    return {
        "draft_id": _text("draft_id"),
        "source": _text("source"),
        "title": _text("title"),
        "detail": _text("detail"),
        "external_ref": _text("external_ref"),
        "from_label": _text("from_label"),
        "status": _text("status"),
        "created_at": created,
    }
