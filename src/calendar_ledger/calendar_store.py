"""本机日历：SQLite 存日程 + icalendar 读写 .ics + caldav 接外部日历。

提醒：日程开始前 N 分钟算\"到点\"，由调用方（定时 tick）查
:func:`CalendarStore.due_events` 后通知；本模块不自己起调度器，
不另起调度器——定时唤醒归 LocalScheduler 内的 APScheduler 单出口，提醒走它。

判定唯一权威 TS 核心 sidecar/src/calendar-store-judgement.ts
（双引擎 313A，IPC calendar.store）：validate 标题/倒置门、
导入 upsert 同账号同 UID 收敛、空账号集 list/delete、.ics
导入行跳过规则。Python 旧判定已删，本模块只探针适配：
typed facts 进 IPC，标题/UID/账号/日期原文不进 IPC，
sqlite/icalendar 留 Python。核心不可用 fail-closed。
生产调用方 gateway/calendar_ledger。
"""

from __future__ import annotations

import sqlite3
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Collection, List, Optional

from src.common.data_paths import resolve_store_path
from src.common.engines import EngineUnavailableError, data_dir
from src.common.sqlite_store import SqlitePathConnectMixin, ensure_column

#: caldav 双许可（GPL-3.0-or-later / Apache-2.0）——本项目**按 Apache-2.0 使用**。
CALDAV_LICENSE_ELECTION = "Apache-2.0"

_ICALENDAR_HINT = (
    "日历导入导出还没装好：先装 icalendar（pip install icalendar）。"
)
_CALDAV_HINT = (
    "接外部日历还没装好：先装 caldav（pip install caldav）。"
    "本项目按 caldav 双许可中的 Apache-2.0 使用（见 THIRD-PARTY-NOTICES）。"
)


def _judge(method, envelope, facts, errors):
    from src.dual_engine.calendar_store_judgement import judge

    verdict = judge(method, envelope, facts)
    if verdict.get("action") == "raise":
        source = str(verdict.get("source"))
        if source in errors:
            raise errors[source]
        raise TypeError(f"calendar store probe {source} failed")
    return verdict


def _gate(method, envelope, phase, facts, errors):
    if errors:
        facts = {**facts, "outcome": "error",
                 "error_stage": next(iter(errors))}
    return _judge(method, envelope, {"phase": phase, **facts}, errors)


def _envelope(account_id=""):
    from src.dual_engine.calendar_store_judgement import GLOBAL_SPACE

    account = str(account_id or "").strip()
    return account or GLOBAL_SPACE


def _account_set_gate(method, account_ids):
    """空账号集判定归 TS；返回 (ids_or_None, verdict_action)。"""
    ids = None if account_ids is None else list(account_ids)
    envelope = _envelope(ids[0]) if ids and len(ids) == 1 else _envelope()
    verdict = _gate(method, envelope, "account_set",
                    {"filtered": ids is not None,
                     "account_count": len(ids) if ids is not None else 0},
                    {})
    return ids, verdict.get("action")


@dataclass
class CalendarEvent:
    id: str
    title: str
    start: datetime
    end: Optional[datetime] = None
    location: str = ""
    description: str = ""
    source: str = "local"  # local | ics-import | caldav
    uid: str = ""
    # 归属账号（2026-11-12 权限统一补）：空串 = 分账前的旧数据，默认归根账号
    # （只根可见）；新数据一律写创建者的 principal。
    account_id: str = ""


def _utc(value: datetime) -> datetime:
    """Normalise to aware UTC (naive is read as UTC, gateway/import口径).

    Stored ISO text must compare chronologically: mixed offsets
    (17:00+08:00 vs 10:00Z) sort/filter wrong as strings."""
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _store_path() -> Path:
    return Path(
        resolve_store_path(
            "calendar.db",
            data_dir() / "calendar.db",
            env_var="JARVIS_CALENDAR_DB",
        )
    )


class CalendarStore(SqlitePathConnectMixin):
    """日程的本机存储：一个 SQLite 文件，无云端。"""

    def __init__(self, path: Optional[Path] = None) -> None:
        self.path = Path(path) if path else _store_path()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._init()

    def _init(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """CREATE TABLE IF NOT EXISTS calendar_events (
                    id TEXT PRIMARY KEY, title TEXT NOT NULL,
                    start TEXT NOT NULL, end TEXT, location TEXT NOT NULL DEFAULT '',
                    description TEXT NOT NULL DEFAULT '',
                    source TEXT NOT NULL DEFAULT 'local', uid TEXT NOT NULL DEFAULT '',
                    account_id TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL)"""
            )
            # 旧库迁移：补列（旧行 account_id 留空串 = 分账前数据，默认归根）。
            ensure_column(conn, "calendar_events", "account_id",
                          "TEXT NOT NULL DEFAULT ''")

    @staticmethod
    def _to_row(event: CalendarEvent) -> tuple:
        return (
            event.id, event.title, _utc(event.start).isoformat(),
            _utc(event.end).isoformat() if event.end else None,
            event.location, event.description, event.source, event.uid,
            event.account_id,
            datetime.now(timezone.utc).isoformat(),
        )

    @staticmethod
    def _from_row(row: sqlite3.Row) -> CalendarEvent:
        return CalendarEvent(
            id=row["id"], title=row["title"],
            start=_utc(datetime.fromisoformat(row["start"])),
            end=_utc(datetime.fromisoformat(row["end"])) if row["end"] else None,
            location=row["location"] or "", description=row["description"] or "",
            source=row["source"] or "local", uid=row["uid"] or "",
            account_id=row["account_id"] if "account_id" in row.keys() else "",
        )

    @staticmethod
    def _validate(event: CalendarEvent, method: str = "add") -> None:
        errors, title_empty, inverted = {}, True, False
        try:
            title_empty = not (event.title or "").strip()
            inverted = event.end is not None and _utc(event.end) < _utc(event.start)
        except BaseException as exc:
            errors["validate_probe"] = exc
        verdict = _gate(method, _envelope(event.account_id), "validate",
                        {"title_empty": title_empty,
                         "end_before_start": bool(inverted)}, errors)
        if verdict.get("action") == "refuse_title":
            raise ValueError("日程标题不能为空。")
        if verdict.get("action") == "refuse_range":
            raise ValueError("日程结束时间不能早于开始时间。")

    def add(self, event: CalendarEvent) -> CalendarEvent:
        self._validate(event)
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO calendar_events VALUES (?,?,?,?,?,?,?,?,?,?)",
                self._to_row(event),
            )
        return event

    def upsert_imported(self, event: CalendarEvent) -> CalendarEvent:
        """导入幂等落库：同账号同 UID 只保留一行，重复导入/重同步
        更新既有行（保留 id），旧版重复同步复制出的多行一并收敛。
        无 UID 无从判同，按新日程插入并生成 UID。"""
        self._validate(event, "upsert")
        uid = (event.uid or "").strip()
        rows = []
        if uid:
            with self._connect() as conn:
                rows = conn.execute(
                    "SELECT id FROM calendar_events"
                    " WHERE account_id = ? AND uid = ?"
                    " ORDER BY created_at, id",
                    (event.account_id, uid),
                ).fetchall()
        verdict = _gate("upsert", _envelope(event.account_id), "upsert",
                        {"uid_empty": not uid,
                         "match_count": len(rows)}, {})
        if verdict.get("action") == "insert_new":
            event.uid = uuid.uuid4().hex
            if not event.id or event.id == "ignored-on-upsert":
                event.id = uuid.uuid4().hex[:16]
            return self.add(event)
        event.uid = uid
        with self._connect() as conn:
            if verdict.get("action") == "insert":
                event.id = uuid.uuid4().hex[:16]
                conn.execute(
                    "INSERT INTO calendar_events VALUES (?,?,?,?,?,?,?,?,?,?)",
                    self._to_row(event),
                )
                return event
            keep = rows[0]["id"]
            conn.execute(
                "UPDATE calendar_events SET title = ?, start = ?, end = ?,"
                " location = ?, description = ?, source = ? WHERE id = ?",
                (event.title.strip(), _utc(event.start).isoformat(),
                 _utc(event.end).isoformat() if event.end else None,
                 event.location, event.description, event.source, keep),
            )
            for extra in rows[1:1 + int(verdict.get("extra_count") or 0)]:
                conn.execute(
                    "DELETE FROM calendar_events WHERE id = ?", (extra["id"],))
            event.id = keep
            event.title = event.title.strip()
            return event

    def create(self, title: str, start: datetime, end: Optional[datetime] = None,
               location: str = "", description: str = "",
               source: str = "local", uid: str = "",
               account_id: str = "") -> CalendarEvent:
        return self.add(CalendarEvent(
            id=uuid.uuid4().hex[:16], title=title.strip(), start=start, end=end,
            location=location, description=description, source=source,
            uid=uid or uuid.uuid4().hex, account_id=account_id,
        ))

    def list(self, start: Optional[datetime] = None,
             end: Optional[datetime] = None,
             account_ids: Optional[Collection[str]] = None) -> List[CalendarEvent]:
        """列日程。``account_ids`` 给了就只返回这些账号的行（SQL 层过滤）；
        不给则不过滤（仅内部调用/旧测试用；网关一律传显式集合）。"""
        # Window/order in Python on aware datetimes: legacy rows may
        # carry non-UTC offsets, whose ISO text does not compare
        # chronologically in SQL. Account filter stays in SQL.
        ids, action = _account_set_gate("list", account_ids)
        if action == "empty":
            return []
        sql = "SELECT * FROM calendar_events"
        args: List[object] = []
        if ids is not None:
            sql += " WHERE account_id IN (%s)" % ",".join("?" * len(ids))
            args.extend(ids)
        with self._connect() as conn:
            events = [self._from_row(r) for r in conn.execute(sql, args)]
        if start is not None:
            events = [e for e in events if e.start >= _utc(start)]
        if end is not None:
            events = [e for e in events if e.start < _utc(end)]
        events.sort(key=lambda e: e.start)
        return events

    def get(self, event_id: str) -> Optional[CalendarEvent]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM calendar_events WHERE id = ?", (event_id,)
            ).fetchone()
        return self._from_row(row) if row else None

    def delete(self, event_id: str,
               account_ids: Optional[Collection[str]] = None) -> bool:
        ids, action = _account_set_gate("delete", account_ids)
        if action == "empty":
            return False
        with self._connect() as conn:
            if ids is None:
                cur = conn.execute(
                    "DELETE FROM calendar_events WHERE id = ?", (event_id,)
                )
            else:
                cur = conn.execute(
                    "DELETE FROM calendar_events WHERE id = ? AND account_id IN (%s)"
                    % ",".join("?" * len(ids)),
                    (event_id, *ids),
                )
        return cur.rowcount > 0

    def due_events(self, now: Optional[datetime] = None,
                   within_minutes: int = 60,
                   account_ids: Optional[Collection[str]] = None) -> List[CalendarEvent]:
        """``now`` 起 ``within_minutes`` 分钟内开始的日程（提醒用）。"""
        now = now or datetime.now(timezone.utc)
        return self.list(start=now, end=now + timedelta(minutes=within_minutes),
                         account_ids=account_ids)

    # -- .ics 导入导出（icalendar，BSD-2） ---------------------------------

    def export_ics(self, account_ids: Optional[Collection[str]] = None) -> bytes:
        try:
            from icalendar import Calendar, Event as IcsEvent
        except Exception as exc:
            raise EngineUnavailableError("导出 .ics 需要 icalendar。", _ICALENDAR_HINT) from exc
        cal = Calendar()
        cal.add("prodid", "-//Jarvis//Jarvis Calendar//CN")
        cal.add("version", "2.0")
        for event in self.list(account_ids=account_ids):
            item = IcsEvent()
            item.add("uid", event.uid or event.id)
            item.add("summary", event.title)
            item.add("dtstart", event.start)
            if event.end:
                item.add("dtend", event.end)
            if event.location:
                item.add("location", event.location)
            if event.description:
                item.add("description", event.description)
            cal.add_component(item)
        return cal.to_ical()

    def import_ics(self, data: bytes, source: str = "ics-import",
                   account_id: str = "") -> int:
        """解析 .ics 字节并幂等入库（同账号同 UID 更新不复制），返回处理条数。格式坏了抛 ValueError。"""
        try:
            from icalendar import Calendar
        except Exception as exc:
            raise EngineUnavailableError("导入 .ics 需要 icalendar。", _ICALENDAR_HINT) from exc
        try:
            cal = Calendar.from_ical(data)
        except Exception as exc:
            raise ValueError(f".ics 文件解析失败：{exc}") from exc
        count = 0
        for component in cal.walk("VEVENT"):
            summary = str(component.get("summary") or "").strip()
            dtstart = component.get("dtstart")
            if _gate("import", _envelope(account_id), "import_row",
                     {"summary_empty": not summary,
                      "has_dtstart": dtstart is not None,
                      "inverted": False},
                     {}).get("action") == "skip":
                continue
            start = dtstart.dt
            if isinstance(start, datetime):
                pass
            else:  # 全天日程只有日期：按当天 00:00（UTC）记
                start = datetime(start.year, start.month, start.day,
                                 tzinfo=timezone.utc)
            if start.tzinfo is None:
                start = start.replace(tzinfo=timezone.utc)
            dtend = component.get("dtend")
            end = None
            if dtend is not None:
                raw_end = dtend.dt
                if isinstance(raw_end, datetime):
                    end = raw_end if raw_end.tzinfo else raw_end.replace(tzinfo=timezone.utc)
                else:  # 全天日程结束日期同样保留（不丢 DTEND）
                    end = datetime(raw_end.year, raw_end.month, raw_end.day,
                                   tzinfo=timezone.utc)
            if _gate("import", _envelope(account_id), "import_row",
                     {"summary_empty": False, "has_dtstart": True,
                      "inverted": end is not None and end < start},
                     {}).get("action") == "skip":
                continue  # 倒置时间不入库，不编造修正
            self.upsert_imported(CalendarEvent(
                id="", title=summary, start=start, end=end,
                location=str(component.get("location") or ""),
                description=str(component.get("description") or ""),
                source=source, uid=str(component.get("uid") or ""),
                account_id=account_id,
            ))
            count += 1
        return count


def sync_caldav(url: str, username: str, password: str,
                store: Optional[CalendarStore] = None,
                account_id: str = "") -> int:
    """从 CalDAV 服务拉日程进本机库，返回导入条数。

    ``password`` 只用于本次连接，**不存储**。这是用户自己选开的可选项：
    默认不连任何外部日历；连自建/Nextcloud 这类 CalDAV 服务时数据只在
    用户自己的服务器与本机之间走，不经过 Jarvis 的云（Jarvis 没有云）。
    Google / Apple 日历不在此列：它们要走各自的云 API，本轮不接。
    """
    try:
        import caldav
    except Exception as exc:
        raise EngineUnavailableError(
            "接外部日历需要 caldav。", _CALDAV_HINT,
        ) from exc
    store = store or CalendarStore()
    client = caldav.DAVClient(url=url, username=username, password=password)
    principal = client.principal()
    calendars = principal.calendars()
    imported = 0
    for calendar in calendars:
        try:
            events = calendar.events()
        except Exception:
            continue
        for event in events:
            try:
                data = event.data
            except Exception:
                continue
            if not data:
                continue
            imported += store.import_ics(
                data.encode("utf-8") if isinstance(data, str) else data,
                source="caldav", account_id=account_id,
            )
    return imported
