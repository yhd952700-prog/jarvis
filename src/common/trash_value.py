"""回收站形状判定唯一权威（trash-check 20261226）。

回收站是删除的最后一道门，坏形状的代价是真删错东西：
``confirm="false"`` 直构绕过 pydantic 时绝不真值读成已确认、
``stored_name=".."``/空名绝不把回收站根/条目目录本身当备份
移走、Space 条目 area 垃圾绝不默认当共享区对全员可见、
账号回收站 status 不是 ``in_trash``（如已恢复）绝不到期真删、
naive ``purge_after`` 绝不与 aware 时钟比较崩整批。通用旗标/
文本判定委托 upgrade_value，不另立副本。坏形状读 None/False，
由调用方按各自口径拒绝；存量坏行只跳过不回写（删数据待
Hughes 批）。
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

from src.common.upgrade_value import judged_flag, judged_required_text
from src.common.policy_value import PRIVATE_SHARED_AREAS

__all__ = [
    "clean_account_trash", "clean_account_trash_entry",
    "judged_confirm", "judged_moment", "judged_principal",
    "judged_purge_due", "judged_reason", "judged_stored_name",
    "judged_trash_area",
]

_SPACE_AREAS = PRIVATE_SHARED_AREAS
_LEGACY_AREAS = frozenset({"legacy", "public"})
_TRASH_STATUSES = frozenset({"in_trash", "purged"})


def _clean_text(value: Any, *, cap: int = 512) -> Optional[str]:
    text = judged_required_text(value)
    if text is None or len(text) > cap:
        return None
    if any(ord(c) < 0x20 or ord(c) == 0x7F for c in text):
        return None
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return text


def judged_confirm(payload: Any) -> bool:
    """彻底删除确认：只有 payload.confirm 是真 True 才算确认。

    ``"false"``/1/容器/None 一律未确认（直构绕过 pydantic 时
    真值读法会把 ``"false"`` 读成已确认真删）。
    """
    return judged_flag(getattr(payload, "confirm", None))


def judged_stored_name(value: Any) -> Optional[str]:
    """回收站条目内备份文件名：单层普通名才认。

    空名/``.``/``..`` 指向条目目录或回收站根，移走即搬空
    回收站；``backup.json`` 是记录本身不是备份内容；带分隔符
    的名字绝不 basename 折叠成另一个文件。
    """
    text = _clean_text(value, cap=1024)
    if text is None or text != text.strip():
        return None
    if text in (".", "..", "backup.json"):
        return None
    if "/" in text or "\\" in text:
        return None
    return text


def judged_trash_area(value: Any, *, space: bool) -> Optional[str]:
    """回收站条目 area 白名单；垃圾读 None（调用方 fail-closed
    不可见，绝不默认共享区）。旧条目空 area 读 legacy。"""
    if not space and (value is None or (type(value) is str and value == "")):
        return "legacy"
    text = _clean_text(value, cap=32)
    if text is None:
        return None
    allowed = _SPACE_AREAS if space else _LEGACY_AREAS
    return text if text in allowed else None


def judged_principal(value: Any) -> Optional[str]:
    text = _clean_text(value, cap=256)
    if text is None or text != text.strip():
        return None
    if any(c.isspace() for c in text):
        return None
    return text


def judged_reason(value: Any) -> Optional[str]:
    if value is None or (type(value) is str and value == ""):
        return ""
    return _clean_text(value, cap=512)


def _parse_stamp(value: Any) -> Optional[datetime]:
    text = _clean_text(value, cap=64)
    if text is None:
        return None
    try:
        parsed = datetime.fromisoformat(text.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        # 存量 naive 时间按 UTC 读，绝不与 aware 时钟比较崩整批。
        parsed = parsed.replace(tzinfo=timezone.utc)
    try:
        return parsed.astimezone(timezone.utc)
    except Exception:  # broken tzinfo hooks too (a27)
        return None  # extreme stamp, UTC out of range (a26)


def judged_moment(value: Any) -> Optional[datetime]:
    """到期判定钟：None 读现在；真 datetime 归一 UTC（naive 按
    UTC）；其余垃圾读 None（调用方整批不删，fail-closed）。"""
    if value is None:
        return datetime.now(timezone.utc)
    if not isinstance(value, datetime):
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    try:
        return value.astimezone(timezone.utc)
    except Exception:  # broken tzinfo hooks too (a27)
        return None  # extreme stamp, UTC out of range (a26)


def clean_account_trash_entry(key: Any, entry: Any) -> Optional[dict]:
    """账号回收站单条清洗：身份以登记键为准（条目内 principal
    垃圾/冒充不骑行），status 只认 in_trash/purged（已恢复等
    状态不是回收站条目，读 None 跳过不真删）。"""
    principal = judged_principal(key)
    if principal is None or type(entry) is not dict:
        return None
    status = entry.get("status")
    if type(status) is not str or status not in _TRASH_STATUSES:
        return None
    deleted_at = _parse_stamp(entry.get("deleted_at"))
    purge_after = _parse_stamp(entry.get("purge_after"))
    retention = entry.get("retention_days")
    if type(retention) is not int \
            or not 0 <= retention <= 36500:
        retention = None
    reason = judged_reason(entry.get("reason"))
    purged_at = _parse_stamp(entry.get("purged_at"))
    out = {
        "principal": principal,
        "deleted_at": deleted_at.isoformat() if deleted_at else None,
        "purge_after": purge_after.isoformat() if purge_after else None,
        "retention_days": retention,
        "reason": reason or "",
        "status": status,
    }
    if purged_at is not None:
        out["purged_at"] = purged_at.isoformat()
    return out


def clean_account_trash(state: Any) -> dict:
    """账号回收站登记表清洗：非 dict 状态/登记表读空表，
    垃圾条目跳过不回写。"""
    if type(state) is not dict:
        return {}
    trash = state.get("account_trash")
    if type(trash) is not dict:
        return {}
    out = {}
    for key in sorted(trash, key=lambda item: str(item)):
        entry = clean_account_trash_entry(key, trash.get(key))
        if entry is not None:
            out[entry["principal"]] = entry
    return out


def judged_purge_due(entry: Any, moment: Any) -> bool:
    """到期真删判定：只有 in_trash 且 purge_after 真时间已到
    才真删；已恢复/垃圾状态/垃圾时间一律不删。"""
    if type(entry) is not dict:
        return False
    if entry.get("status") != "in_trash":
        return False
    due_at = _parse_stamp(entry.get("purge_after"))
    clock = judged_moment(moment)
    if due_at is None or clock is None:
        return False
    return due_at <= clock
