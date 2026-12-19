"""自然语言时间 → cron 表达式（能力阶段，宪章决定 ④）。

确定性解析，不调模型：只认下面列出的常用型，认不出的老实报错，
绝不猜一个 cron 出来。输出统一是 5 段 cron（分 时 日 月 周），
由 ``src.tasks.routines.CronSchedule`` 再校验一次。

cron 构造的唯一权威是双引擎 TS 核心
``sidecar/src/routines-schedule.ts``（Rakazo schedule preset，
Apache-2.0）：本模块只做自然语言语法解析，把认出的型别交给
``cron_from_preset`` 构造 cron，不再自带 preset 构造判定；
TS 核心不可用时 fail-closed 抛 RuntimeError，绝不回落本地构造。
preset 表示不了的型别（周末、每月非 1 号、周几列表、每小时
X 分）仍按解析出的字段拼 cron——那是语言字段翻译，不是
preset/格式/相位判定。

中文：
- 每分钟 / 每 N 分钟
- 每小时 / 每小时 X 分
- 每天 HH:MM、每天早上/上午/下午/晚上/中午 H 点（半）
- 每周 X HH:MM（X 可多值，如 一三五 / 一、三、五）
- 工作日 HH:MM、周末 HH:MM
- 每月 X 号 HH:MM
英文（同义）：
- every minute / every N minutes / every hour
- every day at 9am / daily at 9:30
- every Monday at 9am / every mon,wed,fri at 9:30
- every weekday at 8:30 / every weekend at 10am
- monthly on the 1st at 9am / every month on day 15 at 9:00

一次性时间（明天/下周一/某月某日）不在此列：cron 表重复，
一次性的请用提醒，不用例程。
"""

from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple

_CN_WEEKDAYS = {
    "一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "日": 0, "天": 0,
    "1": 1, "2": 2, "3": 3, "4": 4, "5": 5, "6": 6, "7": 0, "0": 0,
}
_EN_WEEKDAYS = {
    "mon": 1, "monday": 1, "tue": 2, "tues": 2, "tuesday": 2,
    "wed": 3, "wednesday": 3, "thu": 4, "thur": 4, "thurs": 4, "thursday": 4,
    "fri": 5, "friday": 5, "sat": 6, "saturday": 6,
    "sun": 0, "sunday": 0,
}

_PERIODS = ("早上", "上午", "中午", "下午", "晚上", "傍晚", "凌晨", "半夜", "夜里", "夜间")

_HINT = (
    "时间看不懂，请这样写：每天早上 8 点 / 每周一三五 9:30 / "
    "工作日 8:30 / 每月 1 号 9 点 / 每小时 / 每 15 分钟"
)


def _parse_hhmm(text: str) -> Optional[Tuple[int, int]]:
    """解析 H:MM / H 点 / H 点半 / 9am / 9:30pm 这类时间，返回 (时, 分)。"""
    s = text.strip().lower()
    ampm = None
    if s.endswith("am"):
        ampm, s = "am", s[:-2].strip()
    elif s.endswith("pm"):
        ampm, s = "pm", s[:-2].strip()
    match = re.fullmatch(r"(\d{1,2})[:：](\d{1,2})", s)
    if match:
        hour, minute = int(match.group(1)), int(match.group(2))
    else:
        match = re.fullmatch(r"(\d{1,2})\s*点\s*半", s)
        if match:
            hour, minute = int(match.group(1)), 30
        else:
            match = re.fullmatch(r"(\d{1,2})\s*点?", s)
            if not match:
                return None
            hour, minute = int(match.group(1)), 0
    if hour > 23 or minute > 59:
        return None
    if ampm == "am" and hour == 12:
        hour = 0
    elif ampm == "pm" and hour < 12:
        hour += 12
    return hour, minute


def _split_time_tail(text: str) -> Tuple[str, Optional[Tuple[int, int]]]:
    """从句尾拆出时间：返回 (剩余文本, (时, 分) 或 None)。"""
    s = text.strip()
    match = re.search(
        r"(\d{1,2}[:：]\d{1,2}\s*(?:am|pm)?|\d{1,2}\s*点\s*半|\d{1,2}\s*点)\s*$",
        s, re.IGNORECASE,
    )
    if match:
        parsed = _parse_hhmm(match.group(1))
        if parsed is not None:
            return s[: match.start()].strip(), parsed
    match = re.search(
        r"(\d{1,2}[:：]\d{1,2}\s*(?:am|pm)?|\d{1,2}\s*(?:am|pm))\s*$",
        s, re.IGNORECASE,
    )
    if match:
        parsed = _parse_hhmm(match.group(1))
        if parsed is not None:
            return s[: match.start()].strip(), parsed
    return s, None


def _cn_period_hour(period: str, hour: int) -> int:
    """中文时段词映射：下午/晚上 1–11 点 → +12；中午 12 点不动。"""
    if period in ("下午", "晚上", "傍晚", "夜里", "夜间"):
        return hour + 12 if hour < 12 else hour
    if period in ("凌晨", "半夜"):
        return hour if hour < 12 else hour % 12
    return hour


def _strip_period(head: str) -> Tuple[str, Optional[str]]:
    """从 head 尾部剥一个中文时段词（“每天早上”→“每天”+“早上”）。"""
    s = head.strip()
    for period in _PERIODS:
        if s.endswith(period):
            return s[: -len(period)].strip(), period
    return s, None


def _cn_weekday_list(text: str) -> Optional[List[int]]:
    """“一三五 / 一、三、五 / 周一三五”→ [1, 3, 5]；认不出返回 None。"""
    s = re.sub(r"^(每)?周|^(每)?星期|^(每)?礼拜", "", text.strip())
    s = s.replace("、", ",").replace("，", ",").replace("和", ",").replace(" ", ",")
    days = []
    for part in s.split(","):
        part = part.strip()
        if not part:
            continue
        if part in _CN_WEEKDAYS:
            days.append(_CN_WEEKDAYS[part])
        elif len(part) > 1 and all(ch in _CN_WEEKDAYS for ch in part):
            # “一三五”这类连写：逐字拆。
            days.extend(_CN_WEEKDAYS[ch] for ch in part)
        else:
            return None
    return sorted(set(days)) if days else None


def _en_weekday_list(text: str) -> Optional[List[int]]:
    s = text.strip().lower().replace(",", " ").replace(" and ", " ")
    days = []
    for part in s.split():
        if part in _EN_WEEKDAYS:
            days.append(_EN_WEEKDAYS[part])
        else:
            return None
    return sorted(set(days)) if days else None


def _preset_cron(preset: Dict[str, object]) -> str:
    """preset -> cron：唯一权威 TS 核心，fail-closed 无回落。"""
    from src.dual_engine.computer import SidecarUnavailableError
    from src.dual_engine.routines import GLOBAL_SPACE, default_client

    try:
        return default_client().cron_from_preset(GLOBAL_SPACE, preset)
    except SidecarUnavailableError as exc:
        raise RuntimeError(
            f"例程时间核心不可用，无法构造 cron（fail-closed）：{exc}"
        ) from exc


def _clock_text(hour: int, minute: int) -> str:
    """(时, 分) -> preset 的 12 小时制时钟文本（语法翻译）。"""
    period = "PM" if hour >= 12 else "AM"
    hour12 = hour % 12 or 12
    return f"{hour12}:{minute:02d} {period}"


def _fields_cron(minute: int, hour: object, dom: str = "*", dow: str = "*") -> str:
    """preset 表示不了的型别：按解析字段拼 cron（语言字段翻译）。"""
    return f"{minute} {hour} {dom} * {dow}"


def parse_natural_schedule(text: str) -> Dict[str, str]:
    """自然语言时间 → {"cron": ..., "description": ...}。认不出抛 ValueError。"""
    raw = (text or "").strip()
    if not raw:
        raise ValueError(_HINT)
    # 已是 5 段 cron：原样过（调用方再用 CronSchedule 校验）。
    if re.fullmatch(
        r"[0-9*,/\-a-zA-Z]+\s+[0-9*,/\-a-zA-Z]+\s+[0-9*,/\-a-zA-Z]+\s+[0-9*,/\-a-zA-Z]+\s+[0-9*,/\-a-zA-Z]+",
        raw,
    ):
        return {"cron": " ".join(raw.split()), "description": f"按 cron {raw} 执行"}
    low = raw.lower()

    # 每分钟 / every minute
    if raw in ("每分钟", "每分", "每一分钟") or low in ("every minute", "each minute"):
        return {"cron": _preset_cron(
            {"freq": "Interval", "n": 1, "unit": "minutes"}),
            "description": "每分钟执行一次"}
    match = re.fullmatch(r"每\s*(\d{1,2})\s*分钟", raw) or re.fullmatch(
        r"every\s+(\d{1,2})\s+minutes?", low
    )
    if match:
        step = int(match.group(1))
        if 1 <= step <= 59:
            return {"cron": _preset_cron(
                {"freq": "Interval", "n": step, "unit": "minutes"}),
                "description": f"每 {step} 分钟执行一次"}
        raise ValueError(_HINT)
    # 每小时 / every hour
    if raw in ("每小时", "每小時") or low in ("every hour", "hourly"):
        return {"cron": _preset_cron({"freq": "Every hour"}),
                "description": "每小时执行一次"}
    match = re.fullmatch(r"每小时\s*(\d{1,2})\s*分", raw)
    if match and int(match.group(1)) <= 59:
        minute = int(match.group(1))
        return {"cron": _fields_cron(minute, "*"),
                "description": f"每小时第 {minute} 分执行"}

    head, at = _split_time_tail(raw)
    head, period = _strip_period(head)
    if period is not None and at is not None:
        at = (_cn_period_hour(period, at[0]), at[1])
        if at[0] > 23:
            raise ValueError(_HINT)
    # 英文句尾的 at（"every day at 9am" 拆时间后 head 剩 "every day at"）。
    head = re.sub(r"\s+at\s*$", "", head, flags=re.IGNORECASE).strip()
    head_low = head.lower()

    # 工作日 / 周末
    if head in ("工作日", "每个工作日", "每周工作日") or head_low in (
        "weekday", "weekdays", "every weekday", "every weekdays",
    ):
        if at is None:
            raise ValueError("工作日几点？例如：工作日 8:30")
        return {"cron": _preset_cron(
            {"freq": "Weekdays", "time": _clock_text(at[0], at[1])}),
            "description": f"每个工作日 {at[0]:02d}:{at[1]:02d} 执行"}
    if head in ("周末", "每个周末", "每周末") or head_low in (
        "weekend", "weekends", "every weekend",
    ):
        if at is None:
            raise ValueError("周末几点？例如：周末 10 点")
        return {"cron": _fields_cron(at[1], at[0], dow="0,6"), "description": f"每个周末 {at[0]:02d}:{at[1]:02d} 执行"}

    # 每月 X 号
    match = re.fullmatch(r"每月\s*(\d{1,2})\s*号", head) or re.fullmatch(
        r"(?:monthly on the|every month on day)\s+(\d{1,2})(?:st|nd|rd|th)?", head_low
    )
    if match:
        day = int(match.group(1))
        if not 1 <= day <= 31:
            raise ValueError(_HINT)
        if at is None:
            raise ValueError("每月几号几点？例如：每月 1 号 9 点")
        if day == 1:
            return {"cron": _preset_cron(
                {"freq": "Every month", "time": _clock_text(at[0], at[1])}),
                "description": f"每月 {day} 号 {at[0]:02d}:{at[1]:02d} 执行"}
        return {"cron": _fields_cron(at[1], at[0], dom=str(day)), "description": f"每月 {day} 号 {at[0]:02d}:{at[1]:02d} 执行"}

    # 每周 X（中文 / 英文）
    days = None
    if re.match(r"^(每)?(周|星期|礼拜)", head):
        days = _cn_weekday_list(head)
    elif head_low.startswith("every ") and any(
        word in head_low for word in ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
    ):
        days = _en_weekday_list(head_low[len("every "):])
    if days is not None:
        if at is None:
            raise ValueError("周几几点？例如：每周一三五 9:30")
        dow = ",".join(str(d) for d in days)
        names = "、".join("日一二三四五六"[d] for d in days)
        if days == [1]:
            return {"cron": _preset_cron(
                {"freq": "Every week", "time": _clock_text(at[0], at[1])}),
                "description": f"每周{names} {at[0]:02d}:{at[1]:02d} 执行"}
        return {"cron": _fields_cron(at[1], at[0], dow=dow), "description": f"每周{names} {at[0]:02d}:{at[1]:02d} 执行"}

    # 每天 / every day / daily
    if head in ("每天", "每日", "天天") or head_low in (
        "every day", "daily", "everyday",
    ):
        if at is None:
            raise ValueError("每天几点？例如：每天早上 8 点")
        return {"cron": _preset_cron(
            {"freq": "Every day", "time": _clock_text(at[0], at[1])}),
            "description": f"每天 {at[0]:02d}:{at[1]:02d} 执行"}

    # 裸时段 + 时间（“早上 8 点”“下午 3 点半”）或裸时间（“8 点”“9:30”）→ 每天该时间。
    if head == "" and at is not None:
        period_text = f"{period} " if period else ""
        return {"cron": _preset_cron(
            {"freq": "Every day", "time": _clock_text(at[0], at[1])}),
            "description": f"每天{period_text}{at[0]:02d}:{at[1]:02d} 执行"}
    parsed = _parse_hhmm(raw)
    if parsed is not None:
        return {"cron": _preset_cron(
            {"freq": "Every day", "time": _clock_text(parsed[0], parsed[1])}),
            "description": f"每天 {parsed[0]:02d}:{parsed[1]:02d} 执行"}

    raise ValueError(_HINT)


__all__ = ["parse_natural_schedule"]
