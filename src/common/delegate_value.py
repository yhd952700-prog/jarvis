"""委派形状判定唯一权威（delegate-check 20261226）。

委派登记准入判定在 TS 核（chain-check 已硬化 id/链/暂停）；
本模块管残留面：DelegationRecord 直构、finish/recent 键、
Bot 分派子任务（a2b delegate_subtask）、队长派活工具
（delegate_to_team / team dispatch）的声明字段。容器绝不
str() repr 落盘/进审批，裸串链绝不逐字拆，``"false"`` 绝不
真值读成需审批，无可见字标题绝不建审批，步数/超时垃圾绝不
照收。通用 id/文本/旗标判定委托 chain_value/upgrade_value。
"""
from __future__ import annotations

import math
import unicodedata
from typing import Any, Optional, Tuple

from src.common.chain_value import judged_chain_ids, judged_id, judged_text
from src.common.sanitize_value import judged_text as _raw_text
from src.common.upgrade_value import judged_flag

__all__ = [
    "DELEGATE_ROLES", "DELEGATE_STATUSES", "judged_approval_required",
    "judged_chain", "judged_danger_kind", "judged_delegate_id",
    "judged_delegate_text", "judged_role", "judged_status",
    "judged_step_total", "judged_timeout", "judged_timestamp",
    "judged_title",
]

DELEGATE_STATUSES = ("active", "completed", "failed", "cancelled")
DELEGATE_ROLES = ("researcher", "analyst", "reminder", "coder")
_TITLE_CAP = 500
_STEP_CAP = 10000


def judged_delegate_id(value: Any) -> str:
    return judged_id(value)


def judged_delegate_text(value: Any, cap: int = 500) -> str:
    return judged_text(value, cap)


def _visible(text: str) -> bool:
    return any(not unicodedata.category(ch).startswith(("C", "Z"))
               for ch in text)


def judged_title(value: Any) -> Optional[str]:
    """标题须为有可见字的文本，封顶；容器/隐形/空白读 None。"""
    text = judged_text(value, _TITLE_CAP)
    text = text.strip()
    if not text or not _visible(text):
        return None
    return text


def judged_chain(value: Any) -> Tuple[str, ...]:
    return judged_chain_ids(value)


def judged_status(value: Any) -> Optional[str]:
    text = judged_text(value, 32).strip()
    return text if text in DELEGATE_STATUSES else None


def judged_role(value: Any) -> Optional[str]:
    text = judged_text(value, 64).strip().lower()
    return text if text in DELEGATE_ROLES else None


def judged_danger_kind(value: Any, known: Any) -> Optional[str]:
    raw = _raw_text(value)
    if raw is None:
        return None
    text = raw.strip()[:64]
    if not text:
        return ""
    return text if text in known else None


def judged_approval_required(value: Any) -> bool:
    return judged_flag(value)


def judged_step_total(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    if value < 1 or value > _STEP_CAP:
        return None
    return value


def judged_timeout(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    out = float(value)
    if not math.isfinite(out) or out <= 0 or out > 600:
        return None
    return out


def judged_timestamp(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    out = float(value)
    if not math.isfinite(out) or out < 0:
        return None
    return out
