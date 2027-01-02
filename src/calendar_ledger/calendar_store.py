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
import unicodedata
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Collection, List, Optional

from src.common.calendar_value import (
    COMPONENT_MAX, DESCRIPTION_MAX, EVENT_SCAN_MAX, ICS_MAX_BYTES,
    LOCATION_MAX, SOURCE_MAX,
    TITLE_MAX, account_ids_or_none, account_or_none,
    cancelled_status, duration_or_none,
    caldav_url_or_none, datetime_or_none, due_minutes,
    event_id_or_none, judged_calendar_verdict, path_or_none,
    text_or_none, uid_or_none,
)
from src.common.data_paths import resolve_store_path
from src.common.policy_value import CONTROL_SURROGATE_CATEGORIES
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
    # calendar-check-c: verdict 回填与 staged facts 精确
    # 对账，bogus/fake verdict 中性拒绝零写入零回吐。
    judged = judged_calendar_verdict(verdict, facts)
    if judged is None:
        raise TypeError("calendar store probe verdict malformed")
    if judged["action"] == "raise":
        source = judged["source"]
        if source in errors:
            raise errors[source]
        raise TypeError("calendar store probe failed")
    return judged


def _gate(method, envelope, phase, facts, errors):
    from src.common.policy_value import probe_gate

    return probe_gate(_judge, method, envelope, phase, facts, errors)


def _envelope(account_id=""):
    from src.dual_engine.calendar_store_judgement import GLOBAL_SPACE

    account = account_or_none(account_id)
    return account or GLOBAL_SPACE


def _account_set_gate(method, account_ids):
    """空账号集判定归 TS；返回 (ids_or_None, verdict_action)。"""
    ids = account_ids_or_none(account_ids)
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


def _new_event_id() -> str:
    """生成能通过读回判定的日程 id。

    CI 53225934012 shard31: a random ``uuid4().hex[:16]`` can
    spell a mod-97-valid IBAN shape (two hex letters + two
    digits + 12 hex chars, ~0.06% of draws); the PII judgement
    inside ``event_id_or_none`` then refuses it, so the row
    inserted fine (import counted 1 twice, upsert found it by
    UID) yet ``_from_row`` read it absent and ``list`` came
    back empty. Not shard pollution -- the draw is the flake.
    Regenerate until the id judges clean; the PII validator
    itself is not weakened. Bounded so a broken uuid source
    fails loud instead of looping or storing an invisible row.
    """
    for _ in range(100):
        candidate = uuid.uuid4().hex[:16]
        if event_id_or_none(candidate) is not None:
            return candidate
    raise RuntimeError("日程 id 生成失败。")


class CalendarStore(SqlitePathConnectMixin):
    """日程的本机存储：一个 SQLite 文件，无云端。"""

    def __init__(self, path: Optional[Path] = None) -> None:
        judged = path_or_none(path) if path is not None else None
        if path is not None and judged is None:
            raise ValueError("日历存储路径无效。")
        self.path = judged if judged is not None else _store_path()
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
    def _from_row(row: sqlite3.Row) -> Optional[CalendarEvent]:
        # 一坏存量行跳过不毒化整表；坏 end 读 None，文本垃圾读空。
        try:
            start = _utc(datetime.fromisoformat(row["start"]))
        except (TypeError, ValueError, OverflowError):
            # calendar-check-g: a stock start at the calendar
            # edge with an offset overflowed UTC conversion and
            # crashed the whole list; one bad row skips.
            return None
        title = text_or_none(row["title"], TITLE_MAX)
        event_id = event_id_or_none(row["id"])
        if title is None or event_id is None:
            return None
        end = None
        if row["end"]:
            try:
                end = _utc(datetime.fromisoformat(row["end"]))
            except (TypeError, ValueError, OverflowError):
                end = None
            if end is not None and end < start:
                end = None  # inverted stock end reads None
        account = account_or_none(
            row["account_id"] if "account_id" in row.keys() else "")
        if account is None:
            return None  # bad account row is not root legacy
        return CalendarEvent(
            id=event_id, title=title, start=start, end=end,
            location=text_or_none(row["location"], LOCATION_MAX,
                                  allow_empty=True) or "",
            description=text_or_none(row["description"], DESCRIPTION_MAX,
                                     allow_empty=True) or "",
            source=text_or_none(row["source"], SOURCE_MAX) or "local",
            uid=uid_or_none(row["uid"]) or "",
            account_id=account,
        )

    @staticmethod
    def _validate(event: CalendarEvent, method: str = "add") -> None:
        # calendar-check-d: exact type + instance dict only,
        # subclass property hooks never run or echo.
        if type(event) is not CalendarEvent:
            raise ValueError("日程字段无效。")
        fields = event.__dict__
        title = text_or_none(fields.get("title"), TITLE_MAX,
                             allow_empty=True)
        location = text_or_none(fields.get("location"), LOCATION_MAX,
                                allow_empty=True)
        description = text_or_none(fields.get("description"),
                                   DESCRIPTION_MAX, allow_empty=True)
        source = text_or_none(fields.get("source"), SOURCE_MAX,
                              allow_empty=True)
        uid = uid_or_none(fields.get("uid"))
        account = account_or_none(fields.get("account_id"))
        raw_id = fields.get("id")
        event_id = "" if raw_id == "" and type(raw_id) is str \
            else event_id_or_none(raw_id)
        start = datetime_or_none(fields.get("start"))
        raw_end = fields.get("end")
        end = datetime_or_none(raw_end) if raw_end is not None else None
        if (title is None or location is None or description is None
                or source is None or uid is None or account is None
                or event_id is None or start is None
                or (raw_end is not None and end is None)):
            raise ValueError("日程字段无效。")
        event.title, event.location = title, location
        event.description, event.source = description, source or "local"
        event.uid, event.account_id = uid, account
        event.id, event.start, event.end = event_id, start, end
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

    def _insert(self, conn, event: CalendarEvent) -> None:
        try:
            conn.execute(
                "INSERT INTO calendar_events VALUES (?,?,?,?,?,?,?,?,?,?)",
                self._to_row(event),
            )
        except sqlite3.IntegrityError:
            raise ValueError("日程已存在。") from None

    def add(self, event: CalendarEvent) -> CalendarEvent:
        self._validate(event)
        # calendar-check-h: an empty id stored an invisible
        # row (list/get/delete all read it absent); add
        # generates the id like upsert/import already did.
        if not event.id:
            event.id = _new_event_id()
        with self._connect() as conn:
            self._insert(conn, event)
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
                event.id = _new_event_id()
            return self.add(event)
        event.uid = uid
        with self._connect() as conn:
            if verdict.get("action") == "insert":
                event.id = _new_event_id()
                self._insert(conn, event)
                return event
            keep = rows[0]["id"]
            conn.execute(
                "UPDATE calendar_events SET title = ?, start = ?, end = ?,"
                " location = ?, description = ?, source = ? WHERE id = ?",
                (event.title.strip(), _utc(event.start).isoformat(),
                 _utc(event.end).isoformat() if event.end else None,
                 event.location, event.description, event.source, keep),
            )
            extra_count = verdict.get("extra_count")
            if isinstance(extra_count, bool) or not isinstance(extra_count, int):
                extra_count = 0
            for extra in rows[1:1 + max(0, extra_count)]:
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
            id=_new_event_id(), title=title, start=start, end=end,
            location=location, description=description, source=source,
            uid=uuid.uuid4().hex if type(uid) is str and not uid else uid,
            account_id=account_id,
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
        from itertools import islice

        with self._connect() as conn:
            events = [e for e in (self._from_row(r) for r in islice(
                conn.execute(sql, args), EVENT_SCAN_MAX))
                if e is not None]
        if start is not None:
            judged_start = datetime_or_none(start)
            if judged_start is None:
                raise ValueError("日程查询开始时间无效。")
            events = [e for e in events if e.start >= _utc(judged_start)]
        if end is not None:
            judged_end = datetime_or_none(end)
            if judged_end is None:
                raise ValueError("日程查询结束时间无效。")
            events = [e for e in events if e.start < _utc(judged_end)]
        events.sort(key=lambda e: e.start)
        return events

    def get(self, event_id: str) -> Optional[CalendarEvent]:
        event_id = event_id_or_none(event_id)
        if event_id is None:
            return None
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM calendar_events WHERE id = ?", (event_id,)
            ).fetchone()
        return self._from_row(row) if row else None

    def delete(self, event_id: str,
               account_ids: Optional[Collection[str]] = None) -> bool:
        event_id = event_id_or_none(event_id)
        if event_id is None:
            return False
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
        now = datetime_or_none(now) if now is not None \
            else datetime.now(timezone.utc)
        if now is None:
            raise ValueError("提醒查询时间无效。")
        try:
            window_end = now + timedelta(
                minutes=due_minutes(within_minutes))
        except OverflowError:
            window_end = datetime.max.replace(tzinfo=timezone.utc)
        return self.list(start=now, end=window_end,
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
        if type(data) is str:
            try:
                data = data.encode("utf-8")
            except UnicodeEncodeError:
                raise ValueError(".ics 文件无效。") from None
        if type(data) not in (bytes, bytearray) \
                or len(data) > ICS_MAX_BYTES:
            raise ValueError(".ics 文件无效。")
        source = text_or_none(source, SOURCE_MAX)
        account_id = account_or_none(account_id)
        if source is None or account_id is None:
            raise ValueError("日历导入参数无效。")
        try:
            from icalendar import Calendar
        except Exception as exc:
            raise EngineUnavailableError("导入 .ics 需要 icalendar。", _ICALENDAR_HINT) from exc
        try:
            cal = Calendar.from_ical(bytes(data))
        except Exception as exc:
            raise ValueError(".ics 文件解析失败。") from exc
        count = 0
        seen = 0
        for component in cal.walk("VEVENT"):
            seen += 1
            if seen > COMPONENT_MAX:
                break
            # calendar-check-g: STATUS:CANCELLED never imports
            # as a live event; a cancellation for a known UID
            # removes the existing row (same account only).
            raw_status = component.get("status")
            if cancelled_status(
                    str(raw_status) if isinstance(raw_status, str)
                    and len(raw_status) <= 64 else None):
                raw_uid = component.get("uid")
                uid = uid_or_none(
                    str(raw_uid) if isinstance(raw_uid, str) else "")
                if uid:
                    with self._connect() as conn:
                        conn.execute(
                            "DELETE FROM calendar_events"
                            " WHERE account_id = ? AND uid = ?",
                            (account_id, uid))
                continue
            raw_summary = component.get("summary")
            summary = raw_summary.strip() \
                if isinstance(raw_summary, str) else ""
            dtstart = component.get("dtstart")
            if _gate("import", _envelope(account_id), "import_row",
                     {"summary_empty": not summary,
                      "has_dtstart": dtstart is not None,
                      "inverted": False},
                     {}).get("action") == "skip":
                continue
            # calendar-check-d: judged dt shapes only, a
            # garbage dtstart/dtend skips the row, never crashes.
            start = datetime_or_none(getattr(dtstart, "dt", None))
            if start is None:
                continue
            dtend = component.get("dtend")
            end = datetime_or_none(getattr(dtend, "dt", None)) \
                if dtend is not None else None
            if dtend is None:
                # calendar-check-g: DURATION was dropped, the
                # event rode with end=None; judged duration
                # sets the end, garbage duration skips the row.
                raw_duration = component.get("duration")
                if raw_duration is not None:
                    duration = duration_or_none(
                        getattr(raw_duration, "dt", None))
                    if duration is None:
                        continue
                    try:
                        end = start + duration
                    except OverflowError:
                        continue
            if _gate("import", _envelope(account_id), "import_row",
                     {"summary_empty": False, "has_dtstart": True,
                      "inverted": end is not None and end < start},
                     {}).get("action") == "skip":
                continue  # 倒置时间不入库，不编造修正
            try:
                def _text(key):
                    value = component.get(key)
                    return str(value) if isinstance(value, str) else ""

                self.upsert_imported(CalendarEvent(
                    id="", title=summary, start=start, end=end,
                    location=_text("location"),
                    description=_text("description"),
                    source=source, uid=_text("uid"),
                    account_id=account_id,
                ))
            except ValueError:
                continue  # 一坏行跳过，不毒化整批导入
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
    url = caldav_url_or_none(url)
    # caldav-check-b: username is an identity surface (variation
    # selector shadow spellings refused); a control/surrogate
    # password never rides into an auth header.
    username = text_or_none(username, 256, identity=True)
    account_id = account_or_none(account_id)
    if url is None or username is None or account_id is None \
            or type(password) is not str or not password \
            or len(password) > 500 \
            or any(unicodedata.category(ch) in CONTROL_SURROGATE_CATEGORIES
                   for ch in password) \
            or (store is not None
                and type(store) is not CalendarStore):
        raise ValueError("外部日历连接参数无效。")
    try:
        import caldav
    except Exception as exc:
        raise EngineUnavailableError(
            "接外部日历需要 caldav。", _CALDAV_HINT,
        ) from exc
    store = store or CalendarStore()
    # caldav-check-b: upstream client/principal/iteration errors
    # are neutral (no upstream text echo), the whole sync is
    # bounded (100 calendars x 10000 events was unbounded), giant
    # event text is refused before encoding, and a fake import
    # count never rides into the result.
    try:
        client = caldav.DAVClient(url=url, username=username,
                                  password=password)
        calendars = client.principal().calendars()
        calendar_iter = iter(calendars)
    except Exception:
        raise ValueError("CalDAV 同步失败。") from None
    imported = 0
    processed = 0

    for _ in range(100):
        try:
            calendar = next(calendar_iter)
        except StopIteration:
            break
        except Exception:
            raise ValueError("CalDAV 同步失败。") from None
        try:
            events = calendar.events()
            event_iter = iter(events)
        except Exception:
            continue
        for _ in range(COMPONENT_MAX):
            if processed >= COMPONENT_MAX:
                return imported
            try:
                event = next(event_iter)
            except StopIteration:
                break
            except Exception:
                raise ValueError("CalDAV 同步失败。") from None
            processed += 1
            try:
                data = event.data
            except Exception:
                continue
            if type(data) is str:
                if len(data) > ICS_MAX_BYTES:
                    continue
                try:
                    data = data.encode("utf-8")
                except UnicodeEncodeError:
                    continue
            if type(data) not in (bytes, bytearray) or not data \
                    or len(data) > ICS_MAX_BYTES:
                continue
            try:
                count = store.import_ics(
                    data, source="caldav", account_id=account_id)
            except ValueError:
                continue  # one bad event never aborts the sync
            if type(count) is int \
                    and 0 <= count <= COMPONENT_MAX:
                imported += count
    return imported
