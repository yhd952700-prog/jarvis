"""提醒形状判定唯一权威（reminder-check 20261227）。

提醒的声明字段来自调用方输入与盘上可改坏的存量行：
容器标题/space 绝不 str() repr（含 secret）落盘，
``"false"`` 绝不真值读成 snooze 旗标让已完成提醒重响，
bool/float 绝不冒充 version/delivery_id，inf/天文分钟
绝不崩 snooze（且绝不在 ack 之后才崩丢账），裸串
delivery_ids 绝不逐字拆标记，存量坏行（version/hour/
lead/run_at 垃圾）绝不拖垮整表 list/describe。通用
判定委托 queue_value / dispatch_value，不另立副本。
存量坏行只清洗读面，不回写不删。
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from src.common.dispatch_value import judged_dispatch_text
from src.common.queue_value import (
    judged_queue_flag, judged_queue_identity, judged_queue_job_id,
    judged_queue_space_ids, judged_queue_version)

__all__ = [
    "clean_reminder_record", "judged_ack_status",
    "judged_delivery_id", "judged_delivery_ids",
    "judged_lead_minutes", "judged_reminder_flag",
    "judged_reminder_id", "judged_reminder_limit",
    "judged_reminder_space_id", "judged_reminder_space_ids",
    "judged_reminder_text", "judged_reminder_title",
    "judged_reminder_version", "judged_snooze_minutes",
]

MAX_LEAD_MINUTES = 7 * 24 * 60
MAX_SNOOZE_MINUTES = 7 * 24 * 60
_ACK_STATUSES = ("seen", "done", "snoozed", "dismissed")
_REPEAT_KINDS = ("once", "daily", "weekly")


def judged_reminder_id(value: Any) -> str:
    """身份只认有界真文本；容器/超长读空（绝不 repr/截断撞身份）。"""
    return judged_queue_identity(value)


def judged_reminder_text(value: Any, cap: int = 1000) -> str:
    return judged_dispatch_text(value, cap)


def judged_reminder_title(value: Any) -> str:
    """标题只认真文本封顶；容器读空（调用方中性报错，绝不 repr 落盘）。"""
    return judged_dispatch_text(value, 500)


def judged_reminder_flag(value: Any) -> bool:
    """旗标只认真 True；"false"/1/容器绝不读成 snooze/quiet_deferred。"""
    return judged_queue_flag(value)


def judged_reminder_version(value: Any) -> int:
    """版本只认非负真整数封顶；垃圾读 0（永不匹配真 payload 版本）。"""
    return judged_queue_version(value)


def _judged_int(value: Any) -> Optional[int]:
    """真整数或十进制数字文本（工具层 LLM 传参）；bool/float/容器读 None。"""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        text = value.strip()
        if text and len(text) <= 19 and text.lstrip("-").isdigit():
            return int(text)
    return None


def judged_delivery_id(value: Any) -> Optional[int]:
    """投递 id 只认 rowid 带内真整数/数字文本；bool/float 绝不冒充。"""
    return judged_queue_job_id(_judged_int(value))


def judged_delivery_ids(value: Any) -> List[int]:
    """投递 id 名单只认 list/tuple 真整数；裸串绝不逐字拆。"""
    if not isinstance(value, (list, tuple)):
        return []
    out: List[int] = []
    for item in value:
        judged = judged_delivery_id(item)
        if judged is not None and judged not in out:
            out.append(judged)
        if len(out) >= 500:
            break
    return out


def judged_lead_minutes(value: Any) -> Optional[int]:
    """提前量：None 读 0，真整数钳 [0, 7天]，垃圾读 None（调用方报错）。"""
    if value is None:
        return 0
    judged = _judged_int(value)
    if judged is None:
        return None
    return max(0, min(judged, MAX_LEAD_MINUTES))


def judged_snooze_minutes(value: Any) -> Optional[int]:
    """稍后分钟：只认 [1, 7天] 真整数；inf/天文/bool/容器读 None。"""
    judged = _judged_int(value)
    if judged is None:
        return None
    return judged if 1 <= judged <= MAX_SNOOZE_MINUTES else None


def judged_reminder_limit(value: Any, default: int = 50) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return default
    return max(1, min(value, 500))


def judged_ack_status(value: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None
    text = value.strip().lower()
    return text if text in _ACK_STATUSES else None


def judged_reminder_space_id(value: Any) -> Optional[str]:
    return judged_queue_identity(value) or None


def judged_reminder_space_ids(value: Any) -> List[str]:
    """Space 名单：裸串读单个 Space，绝不逐字拆；容器条目不 repr。"""
    return judged_queue_space_ids(value)


def _judged_clock(value: Any, high: int) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 0 <= value <= high else None


def _judged_run_at(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    text = value.strip()[:64]
    try:
        datetime.fromisoformat(text)
    except ValueError:
        return ""
    return text


def clean_reminder_record(record: Any) -> Optional[Dict[str, Any]]:
    """存量提醒行读面清洗：坏字段读中性值，一行坏不拖垮整表。

    只清洗不回写不删（Hughes 已批删坏行，须备份+清单+CI 绿轮）。
    """
    if not isinstance(record, dict):
        return None
    cleaned = dict(record)
    cleaned["id"] = judged_reminder_id(record.get("id"))
    cleaned["user_id"] = judged_reminder_id(record.get("user_id"))
    cleaned["title"] = judged_reminder_title(record.get("title"))
    cleaned["source_text"] = judged_reminder_text(
        record.get("source_text"), 2000)
    cleaned["time_text"] = judged_reminder_text(record.get("time_text"), 200)
    repeat = record.get("repeat_kind")
    cleaned["repeat_kind"] = repeat if repeat in _REPEAT_KINDS else "once"
    status = record.get("status")
    cleaned["status"] = (
        status.strip()[:32] if isinstance(status, str) and status.strip()
        else "cancelled")
    cleaned["weekday"] = _judged_clock(record.get("weekday"), 6)
    cleaned["hour"] = _judged_clock(record.get("hour"), 23)
    cleaned["minute"] = _judged_clock(record.get("minute"), 59)
    cleaned["run_at"] = _judged_run_at(record.get("run_at"))
    lead = judged_lead_minutes(record.get("lead_minutes"))
    cleaned["lead_minutes"] = lead if lead is not None else 0
    cleaned["space_id"] = judged_reminder_space_id(record.get("space_id"))
    cleaned["version"] = judged_reminder_version(record.get("version"))
    cleaned["last_fired_at"] = (
        judged_reminder_text(record.get("last_fired_at"), 64) or None)
    cleaned["last_error"] = (
        judged_reminder_text(record.get("last_error"), 1000) or None)
    return cleaned


def judged_reminder_contract_space(value: Any) -> Optional[str]:
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_reminder_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_reminder_params(value: Any) -> Optional[Dict[str, Any]]:
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def reminder_error_parts(error: Any) -> Dict[str, Any]:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "reminder time core refused"
    return parts


def reminder_cli_error_parts(error: Any) -> Dict[str, Any]:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "reminders cli core refused"
    return parts


def judged_reminder_outcome(outcome: Any) -> Optional[Dict[str, Any]]:
    """TS parse outcome judged fail-closed; garbage reads None.

    Container title/text never str() repr into a ReminderSpec,
    bool never poses as epoch/lead, repeat/clock fields only
    canonical values.
    """
    if not isinstance(outcome, dict):
        return None
    epoch_us = outcome.get("run_at_epoch_us")
    if isinstance(epoch_us, bool) or not isinstance(epoch_us, int):
        return None
    if not 0 <= epoch_us <= 253402300799_000000:
        return None
    title = judged_reminder_title(outcome.get("title"))
    repeat = outcome.get("repeat_kind")
    if not title or repeat not in _REPEAT_KINDS:
        return None
    weekday = outcome.get("weekday")
    if weekday is not None and _judged_clock(weekday, 6) is None:
        return None
    hour = outcome.get("hour")
    minute = outcome.get("minute")
    if hour is not None and _judged_clock(hour, 23) is None:
        return None
    if minute is not None and _judged_clock(minute, 59) is None:
        return None
    lead_raw = outcome.get("lead_minutes")
    if isinstance(lead_raw, bool) or not isinstance(lead_raw, int) \
            or not 0 <= lead_raw <= MAX_LEAD_MINUTES:
        return None
    lead = lead_raw
    return {
        "run_at_epoch_us": epoch_us, "title": title,
        "repeat_kind": repeat, "weekday": weekday,
        "hour": hour, "minute": minute,
        "time_text": judged_reminder_text(outcome.get("time_text"), 200),
        "source_text": judged_reminder_text(
            outcome.get("source_text"), 2000),
        "lead_minutes": lead,
    }
