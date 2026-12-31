"""general-reminder-tasks entrypoint: remind.

Chain: one Chinese reminder sentence -> a task with a due
date/datetime and a recurrence rule (fixture-driven, deterministic).

Contract (same as the Windows skill runner): params arrive in the
``JARVIS_SKILL_PARAMS`` env var (JSON, written by the runner from
input.json); the result is a single JSON object on stdout.

What this skill does: it ONLY parses the time expression in the
sentence. It never schedules or fires a reminder by itself; actually
triggering the reminder at the due time is the host scheduler's job
(see SKILL.md "真机所需").

Parsing rules (deterministic, never guess):
- Relative days: 今天 / 明天 / 后天 / 大后天 / N 天后.
- Next week: 下周一 .. 下周日 (Monday of next week onward).
- Recurrence: 每天 / 每周X / 每月X日 (号 also accepted for the day).
- Time of day: 上午/早上/凌晨/中午/下午/晚上/夜里 + H 点 / H 点半 /
  H 点 M 分 / HH:MM.
- Relative offsets: N 小时后 / N 分钟后.
- A bare hour 1-11 with no 上午/下午/晚上 marker is ambiguous
  (3 点 could be 03:00 or 15:00): it is NOT guessed, the task is
  returned with due null and needs_clarification.
- A sentence with no date at all gets due null and
  needs_clarification; a date with no time at all gets a date-only
  due (no time component is a complete answer, not a gap).
- An explicit date with a past time of day (今天上午 8 点 said at
  15:00) is returned literally; the scheduler treats it as overdue.

Pure stdlib. No network, no file reads, no file writes.
"""

from __future__ import annotations

import json
import os
import re
import sys
from datetime import date, datetime, time, timedelta

SKILL = "general-reminder-tasks"
VERSION = "1.0.0"

_FULLWIDTH = str.maketrans("０１２３４５６７８９：", "0123456789:")
_CN_NUM = {
    "一": 1, "二": 2, "三": 3, "四": 4, "五": 5,
    "六": 6, "七": 7, "八": 8, "九": 9, "十": 10,
    "十一": 11, "十二": 12,
}
_WEEKDAY_CN = {
    "一": 0, "二": 1, "三": 2, "四": 3, "五": 4, "六": 5, "日": 6, "天": 6,
}
_WEEKDAY_NAME = ["一", "二", "三", "四", "五", "六", "日"]
_PM_PERIODS = ("中午", "下午", "晚上", "夜里", "夜间")

_NUM = r"(\d+|[一二三四五六七八九十]+)"
_WD = r"([一二三四五六日天])"
_PERIOD = r"(凌晨|早上|上午|中午|下午|晚上|夜里|夜间)"

_PATTERNS = [
    # Recurrence (claimed before the bare flags below).
    ("recur_daily", re.compile(r"每天")),
    ("recur_weekly", re.compile(r"每周\s*" + _WD)),
    ("recur_monthly", re.compile(r"每月\s*" + _NUM + r"\s*[日号]")),
    ("flag_weekday", re.compile(r"每周(?!\s*[一二三四五六日天])")),
    ("flag_monthday", re.compile(r"每月(?!\s*(?:\d|[一二三四五六七八九十]))")),
    # Relative dates.
    ("rel_day", re.compile(r"大后天")),
    ("rel_day", re.compile(r"后天")),
    ("rel_day", re.compile(r"明天")),
    ("rel_day", re.compile(r"今天")),
    ("rel_nextweek", re.compile(r"下周\s*" + _WD)),
    ("flag_weekday", re.compile(r"下周(?!\s*[一二三四五六日天])")),
    ("rel_days_later", re.compile(_NUM + r"\s*天后")),
    ("offset_hours", re.compile(_NUM + r"\s*小时后")),
    ("offset_minutes", re.compile(_NUM + r"\s*分钟后")),
    # Time of day.
    ("clock", re.compile(
        r"(?:(?P<period>凌晨|早上|上午|中午|下午|晚上|夜里|夜间)\s*)?"
        r"(?P<hour>\d+|[一二三四五六七八九十]+)\s*点"
        r"(?:\s*(?P<minute>\d+|[一二三四五六七八九十]+)\s*分|半)?")),
    ("clock", re.compile(
        r"(?:(?P<period>凌晨|早上|上午|中午|下午|晚上|夜里|夜间)\s*)?"
        r"(?P<hour>\d+|[一二三四五六七八九十]+)\s*[:：]\s*"
        r"(?P<minute>\d+|[一二三四五六七八九十]+)")),
    # Incomplete time expressions (flags, never guessed).
    ("flag_time", re.compile(r"几\s*点|几\s*时")),
    ("flag_time", re.compile(_PERIOD + r"(?!\s*(?:\d|[一二三四五六七八九十]))")),
]

_REL_DAY_OFFSET = {"今天": 0, "明天": 1, "后天": 2, "大后天": 3}


def _number(token):
    """Arabic or Chinese numeral token -> int, or None."""
    if not token:
        return None
    if token.isdigit():
        return int(token)
    if token in _CN_NUM:
        return _CN_NUM[token]
    match = re.fullmatch(r"([二三]?十)([一二三四五六七八九])?", token)
    if match:
        tens = {"十": 10, "二十": 20, "三十": 30}[match.group(1)]
        ones = _CN_NUM[match.group(2)] if match.group(2) else 0
        return tens + ones
    return None


def _scan(text):
    """Find all time-expression matches, claiming spans in priority order.

    Returns matches sorted by position; each is a dict with kind,
    start, end, text, groups and groupdict. Overlapping later matches
    are skipped so each span belongs to exactly one expression.
    """
    claimed = []
    taken = []
    for kind, pattern in _PATTERNS:
        for match in pattern.finditer(text):
            start, end = match.span()
            if any(start < taken_end and end > taken_start
                   for taken_start, taken_end in taken):
                continue
            taken.append((start, end))
            claimed.append({
                "kind": kind,
                "start": start,
                "end": end,
                "text": match.group(0),
                "groups": match.groups(),
                "groupdict": match.groupdict(),
            })
    claimed.sort(key=lambda m: m["start"])
    return claimed


def _parse_clock(match):
    """Clock match -> ("ok", time) | ("ambiguous", None) | ("invalid", None)."""
    groups = match["groupdict"]
    period = groups.get("period")
    hour = _number(groups.get("hour") or "")
    minute = _number(groups.get("minute") or "") if groups.get("minute") else None
    if minute is None and match["text"].rstrip().endswith("半"):
        minute = 30
    if minute is None:
        minute = 0
    if hour is None or hour > 24 or minute > 59:
        return ("invalid", None)
    if hour == 24:
        hour = 0
    if period in _PM_PERIODS and hour < 12:
        hour += 12
    if period is None and 1 <= hour <= 11:
        return ("ambiguous", None)
    return ("ok", time(hour, minute))


def _next_month_day(now, day, tod):
    """Next date (from ``now``) whose day-of-month is ``day``.

    Skips months that lack the day (e.g. 31 日 skips February).
    Returns a date, or a datetime when ``tod`` is given.
    """
    year, month = now.year, now.month
    for _ in range(14):
        try:
            cand_date = date(year, month, day)
        except ValueError:
            cand_date = None
        if cand_date is not None:
            if tod is None:
                if cand_date >= now.date():
                    return cand_date
            else:
                cand = datetime.combine(cand_date, tod)
                if cand >= now:
                    return cand
        month += 1
        if month > 12:
            month = 1
            year += 1
    return None


def _interpret(matches, now):
    """Matches + reference time -> (due, recurrence, clarifications).

    ``due`` is a date, a datetime, or None. ``recurrence`` is
    {"type": "none"|"daily"|"weekly"|"monthly", "detail": ...}.
    """
    tod = None
    ambiguous_time = False
    missing_time = False
    invalid_time = False
    base_date = None
    offset = None
    recur = None
    flag_weekday = False
    flag_monthday = False

    for m in matches:
        kind = m["kind"]
        if kind == "recur_daily" and recur is None:
            recur = ("daily", {})
        elif kind == "recur_weekly" and recur is None:
            weekday = _WEEKDAY_CN[m["groups"][0]]
            recur = ("weekly", {"weekday": weekday,
                                "weekday_name": _WEEKDAY_NAME[weekday]})
        elif kind == "recur_monthly" and recur is None:
            day = _number(m["groups"][0])
            if day is not None and 1 <= day <= 31:
                recur = ("monthly", {"day": day})
            else:
                flag_monthday = True
        elif kind == "flag_weekday":
            flag_weekday = True
        elif kind == "flag_monthday":
            flag_monthday = True
        elif kind == "rel_day" and base_date is None and offset is None:
            delta = _REL_DAY_OFFSET[m["text"]]
            base_date = now.date() + timedelta(days=delta)
        elif kind == "rel_nextweek" and base_date is None and offset is None:
            target = _WEEKDAY_CN[m["groups"][0]]
            days = (target - now.weekday()) % 7
            if days == 0:
                days = 7
            base_date = now.date() + timedelta(days=days)
        elif kind == "rel_days_later" and base_date is None and offset is None:
            n = _number(m["groups"][0])
            if n is not None:
                base_date = now.date() + timedelta(days=n)
        elif kind == "offset_hours" and offset is None:
            n = _number(m["groups"][0])
            if n is not None:
                offset = timedelta(hours=n)
        elif kind == "offset_minutes" and offset is None:
            n = _number(m["groups"][0])
            if n is not None:
                offset = timedelta(minutes=n)
        elif kind == "clock" and tod is None:
            status, parsed = _parse_clock(m)
            if status == "ok":
                tod = parsed
            elif status == "ambiguous":
                ambiguous_time = True
            else:
                invalid_time = True
        elif kind == "flag_time":
            missing_time = True

    due = None
    recurrence = {"type": "none", "detail": None}
    if offset is not None:
        # A relative offset alone fixes the due time; any stray clock
        # expression in the same sentence does not change it.
        due = now + offset
        ambiguous_time = False
        missing_time = False
        invalid_time = False
    elif ambiguous_time or missing_time or invalid_time:
        due = None
    elif recur is not None:
        rtype, detail = recur
        detail = dict(detail)
        if tod is not None:
            detail["time"] = tod.strftime("%H:%M")
        recurrence = {"type": rtype, "detail": detail}
        if rtype == "daily":
            if tod is None:
                due = now.date()
            else:
                cand = datetime.combine(now.date(), tod)
                due = cand if cand >= now else datetime.combine(
                    now.date() + timedelta(days=1), tod)
        elif rtype == "weekly":
            days = (detail["weekday"] - now.weekday()) % 7
            cand_date = now.date() + timedelta(days=days)
            if tod is None:
                due = cand_date
            else:
                cand = datetime.combine(cand_date, tod)
                due = cand if cand >= now else datetime.combine(
                    cand_date + timedelta(days=7), tod)
        elif rtype == "monthly":
            due = _next_month_day(now, detail["day"], tod)
    elif base_date is not None:
        due = (datetime.combine(base_date, tod)
               if tod is not None else base_date)

    clarifications = []
    if (due is None and not ambiguous_time and not missing_time
            and not invalid_time and not flag_weekday and not flag_monthday):
        # Nothing usable was said at all.
        clarifications.append("没说哪天")
        if tod is None and offset is None:
            clarifications.append("没说几点")
    if missing_time:
        clarifications.append("没说几点")
    if ambiguous_time:
        clarifications.append("没说上午还是下午")
    if invalid_time:
        clarifications.append("时间表达无法解析")
    if flag_weekday:
        clarifications.append("没说星期几")
    if flag_monthday:
        clarifications.append("没说几号")
    return due, recurrence, clarifications


def _title(text, matches):
    """Remaining text after removing all time-expression spans."""
    pieces = []
    pos = 0
    for m in matches:
        pieces.append(text[pos:m["start"]])
        pos = m["end"]
    pieces.append(text[pos:])
    title = re.sub(r"\s+", " ", "".join(pieces)).strip()
    title = title.strip("，、。,.!！?？；;：:、~～")
    title = re.sub(r"^[在于]\s*", "", title)
    return title.strip("，、。,.!！?？；;：:、~～ ")


def parse(text, now):
    """Parse one reminder sentence into a task dict."""
    normalized = text.translate(_FULLWIDTH)
    matches = _scan(normalized)
    due, recurrence, clarifications = _interpret(matches, now)
    title = _title(normalized, matches)
    due_str = due.isoformat() if due is not None else None
    task = {
        "title": title,
        "due": due_str,
        "recurrence": recurrence,
        "source_text": text,
        "needs_clarification": clarifications,
    }
    if due_str:
        summary = (f"任务「{title or text}」：截止 {due_str}，"
                   f"重复 {recurrence['type']}。")
    else:
        summary = (f"任务「{title or text}」：时间未定，需澄清："
                   f"{'、'.join(clarifications)}。")
    return {"skill": SKILL, "version": VERSION, "task": task,
            "summary": summary}


def _parse_now(raw):
    """ISO date/datetime string (or None for today) -> datetime, or None."""
    if raw is None:
        return datetime.now()
    if isinstance(raw, (int, float, bool)):
        return None
    try:
        parsed = datetime.fromisoformat(str(raw).strip())
    except ValueError:
        return None
    if parsed.tzinfo is not None:
        parsed = parsed.replace(tzinfo=None)
    return parsed


def main() -> int:
    try:
        params = json.loads(os.environ.get("JARVIS_SKILL_PARAMS") or "{}")
    except json.JSONDecodeError as exc:
        print(json.dumps({"status": "failed", "error": f"参数不是合法 JSON：{exc}"},
                         ensure_ascii=False))
        return 1
    if not isinstance(params, dict):
        print(json.dumps({"status": "failed", "error": "参数须为 JSON 对象。"},
                         ensure_ascii=False))
        return 1
    text = params.get("text")
    if not isinstance(text, str) or not text.strip():
        print(json.dumps({"status": "failed", "error": "text 为空或不是字符串。"},
                         ensure_ascii=False))
        return 1
    now = _parse_now(params.get("now"))
    if now is None:
        print(json.dumps(
            {"status": "failed", "error": "now 不是合法的 ISO 日期或日期时间。"},
            ensure_ascii=False))
        return 1
    result = parse(text, now)
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
