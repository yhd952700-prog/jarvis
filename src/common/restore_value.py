"""恢复形状判定唯一权威（restore-check 20261226）。

恢复是破坏性动作的入口：时间窗垃圾绝不字符串比大小蒙混
（``since="banana"`` 把全部条目筛没还报成功）、容器
created_at/id/trigger 绝不 str() repr 骑行、``dry_run="false"``
直构赋值绕过 pydantic 时绝不真值读成演练（假演练）或反之、
演练记录 ``ok="false"`` 绝不假报演练通过。通用旗标/计数/文本
判定委托 upgrade_value/backup_value，不另立副本。坏形状读
None/False 由调用方按各自口径拒绝。
"""
from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any, Optional, Tuple

from src.common.backup_value import judged_backup_id
from src.common.upgrade_value import judged_flag, judged_required_text

__all__ = [
    "clean_drill_record", "in_window", "judged_collection",
    "judged_dry_run", "judged_item_id", "judged_row_text",
    "judged_window",
]

_COLLECTIONS = frozenset({"auto", "pre-restore"})


def _parse_stamp(value: Any) -> Optional[datetime]:
    text = judged_required_text(value)
    if text is None:
        return None
    text = text.strip()
    if not text or len(text) > 64:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        try:
            day = date.fromisoformat(text)
        except ValueError:
            return None
        parsed = datetime(day.year, day.month, day.day)
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(timezone.utc).replace(tzinfo=None)
    return parsed


def judged_window(since: Any, until: Any) -> Optional[Tuple[str, str]]:
    """空界合法；非空须真 ISO 日期/时间且 since<=until，否则 None。"""
    out = []
    stamps = []
    for value in (since, until):
        if value is None or value == "":
            out.append("")
            stamps.append(None)
            continue
        stamp = _parse_stamp(value)
        if stamp is None:
            return None
        out.append(value.strip())
        stamps.append(stamp)
    if stamps[0] is not None and stamps[1] is not None \
            and stamps[0] > stamps[1]:
        return None
    return out[0], out[1]


def in_window(created_at: Any, since: Any, until: Any) -> bool:
    window = judged_window(since, until)
    if window is None:
        return False
    stamp = _parse_stamp(created_at)
    if stamp is None:
        return False
    low = _parse_stamp(window[0]) if window[0] else None
    high = _parse_stamp(window[1]) if window[1] else None
    if low is not None and stamp < low:
        return False
    if high is not None and stamp > high:
        return False
    return True


def judged_item_id(row: Any) -> str:
    if not isinstance(row, dict):
        return ""
    for key in ("id", "document_id", "decision_id"):
        value = row.get(key)
        if value is None or value == "":
            continue
        text = judged_required_text(value)
        return text.strip() if text and text.strip() else ""
    return ""


def judged_row_text(row: Any, key: str) -> str:
    if not isinstance(row, dict):
        return ""
    value = row.get(key)
    if value is None or value == "":
        return ""
    text = judged_required_text(value)
    return text.strip() if text else ""


def judged_dry_run(value: Any) -> bool:
    """只有真 True 是演练；"false"/1/容器一律按真恢复判定面拒绝假演练。"""
    return judged_flag(value)


def judged_collection(value: Any) -> Optional[str]:
    return value if isinstance(value, str) and value in _COLLECTIONS else None


def clean_drill_record(outcome: Any, *, at: str) -> dict:
    row = outcome if isinstance(outcome, dict) else {}

    def _count(key: str) -> Optional[int]:
        value = row.get(key)
        if isinstance(value, bool) or not isinstance(value, int):
            return None
        return value if 0 <= value <= 2**63 - 1 else None

    def _text(key: str) -> Optional[str]:
        value = row.get(key)
        if value is None or value == "":
            return None
        text = judged_required_text(value)
        return text.strip() if text and text.strip() else None

    message = _text("message")
    return {
        "at": at,
        "ok": judged_flag(row.get("ok")),
        "backup_id": judged_backup_id(row.get("backup_id")),
        "encryption_format": _text("encryption_format"),
        "restored_files": _count("restored_files"),
        "restored_bytes": _count("restored_bytes"),
        "message": message or "",
    }
