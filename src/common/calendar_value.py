"""日历形状判定唯一权威（calendar-check 20261227）。

残留面：本机日历 store 的入参/存量行/账号集/提醒窗与
.ics/CalDAV 入口形状。标题倒置、UID upsert、空账号集、
写闸与 UTC 窗口排序归既有 TS 判定/前批，本模块只判形状：
容器/垃圾/无界文本不进 sqlite、不进 IPC 信封、不回吐；
裸串账号集是一个 principal 不是逐字拆；一坏存量行跳过
不毒化整表；提醒分钟有界。存量坏行只跳过不回写不删。
"""
from __future__ import annotations

import unicodedata
from datetime import date, datetime, timezone
from itertools import islice
from pathlib import Path
from typing import Any, List, Optional

TITLE_MAX = 1000
LOCATION_MAX = 1000
DESCRIPTION_MAX = 10000
ID_MAX = 256
ACCOUNT_MAX = 256
UID_MAX = 256
SOURCE_MAX = 64
DUE_MINUTES_DEFAULT = 60
DUE_MINUTES_MAX = 1440

ACCOUNT_SET_MAX = 1000
ICS_MAX_BYTES = 5 * 1024 * 1024
EVENT_SCAN_MAX = 100000
COMPONENT_MAX = 10000

__all__ = [
    "account_ids_or_none", "account_or_none", "calendar_error_parts",
    "caldav_url_or_none", "datetime_or_none", "due_minutes",
    "event_id_or_none", "judged_calendar_method",
    "judged_calendar_params", "judged_calendar_space",
    "judged_calendar_verdict", "path_or_none", "text_or_none",
]


def text_or_none(value: Any, max_len: int, *,
                 allow_empty: bool = False) -> Optional[str]:
    """有界真文本（strip 后）；容器/超界/空（不许空时）读 None。

    calendar-check-c: exact str only, evil subclass strip
    hooks never run; the copy is a plain str."""
    if type(value) is not str or len(value) > max_len:
        return None
    text = str.strip(value)
    if not text:
        return "" if allow_empty else None
    # calendar-check-d: control/format/surrogate chars and
    # secret-shaped text never ride into the store or back out.
    if any(unicodedata.category(ch) in ("Cc", "Cf", "Cs")
           and ch not in "\n\t" for ch in text):
        return None
    from src.common.redaction import contains_secret

    if contains_secret(text):
        return None
    return text


def account_or_none(value: Any) -> Optional[str]:
    """账号 principal：空串是分账前旧数据合法值，容器读 None。"""
    return text_or_none(value, ACCOUNT_MAX, allow_empty=True)


def event_id_or_none(value: Any) -> Optional[str]:
    return text_or_none(value, ID_MAX)


def account_ids_or_none(value: Any) -> Optional[List[str]]:
    """账号集：None 不过滤；裸串一个 principal；垃圾元素丢弃
    （全垃圾读空集 fail-closed），去重保序。"""
    if value is None:
        return None
    if type(value) is str:
        account = account_or_none(value)
        return [account] if account is not None else []
    if type(value) not in (list, tuple, set, frozenset):
        # dict keys / generators / containers never split
        return []
    ids: List[str] = []
    seen = set()
    # calendar-check-d: bounded scan, a garbage flood cannot
    # make the judgement walk an unbounded container.
    for item in islice(value, ACCOUNT_SET_MAX * 10):
        if len(ids) >= ACCOUNT_SET_MAX:
            break
        account = account_or_none(item)
        if account is not None and account not in seen:
            seen.add(account)
            ids.append(account)
    return ids


def datetime_or_none(value: Any) -> Optional[datetime]:
    """真 datetime，或 date 按当天 00:00 UTC（全天日程）；其余 None。

    calendar-check-c: exact types only, evil subclass
    tzinfo hooks never run; returns a plain copy."""
    if type(value) is datetime:
        plain = datetime(value.year, value.month, value.day,
                         value.hour, value.minute, value.second,
                         value.microsecond, tzinfo=value.tzinfo,
                         fold=value.fold)
        if plain.tzinfo is None:
            return plain.replace(tzinfo=timezone.utc)
        # calendar-check-d: a tampered tzinfo hook must not
        # crash or echo later; normalise to plain UTC here.
        try:
            offset = plain.utcoffset()
            if offset is None:
                return plain.replace(tzinfo=timezone.utc)
            return plain.astimezone(timezone.utc)
        except Exception:
            return None
    if type(value) is date:
        return datetime(value.year, value.month, value.day,
                        tzinfo=timezone.utc)
    return None


def due_minutes(value: Any) -> int:
    """提醒窗分钟：真 int 钳 [1,1440]，垃圾读默认 60。"""
    if type(value) is not int:
        return DUE_MINUTES_DEFAULT
    return max(1, min(DUE_MINUTES_MAX, value))


def path_or_none(value: Any) -> Optional[Path]:
    if type(value).__name__ in ("Path", "PosixPath", "WindowsPath") \
            and type(value).__module__ == "pathlib":
        value = str(value)
    # calendar-check-d: NUL/control/bidi/secret-shaped paths
    # are judged text first, never handed to the filesystem.
    text = text_or_none(value, 4096)
    return Path(text) if text is not None else None


def caldav_url_or_none(value: Any) -> Optional[str]:
    """CalDAV 入口只认 http/https 有主机无凭据 URL；
    file: 等 scheme 与 userinfo 凭据不进连接。"""
    from urllib.parse import urlsplit

    url = text_or_none(value, 2048)
    if url is None:
        return None
    try:
        parts = urlsplit(url)
        host = parts.hostname
        port = parts.port
    except ValueError:
        return None
    # calendar-check-d: bad written port, percent-encoded
    # host and fragment (secret riding) never connect.
    if parts.scheme not in ("http", "https") or not host \
            or parts.username or parts.password or parts.fragment \
            or "%" in host or (port is not None
                                and not 1 <= port <= 65535):
        return None
    return url


def judged_calendar_verdict(verdict: Any, facts: Any) -> Optional[dict]:
    """调用方 verdict 回填对账（calendar-check-c）。

    TS 核心仍是判定权威；这里只拒与 staged facts
    自相矛盾的 verdict（bogus action 照过 validate、
    fake empty 藏日程、insert_new 造重复、extra_count
    扩删、import bogus 崩 dtstart、raise source 容器
    repr 回吐）。exact 键集，额外 secret 键拒绝。"""
    if type(verdict) is not dict or type(facts) is not dict:
        return None
    action = verdict.get("action")
    if type(action) is not str:
        return None
    if facts.get("outcome") == "error":
        stage = facts.get("error_stage")
        if set(verdict) == {"action", "source"} \
                and action == "raise" and type(stage) is str \
                and verdict.get("source") == stage:
            return {"action": "raise", "source": stage}
        return None
    phase = facts.get("phase")
    expected = None
    if phase == "validate":
        title_empty = facts.get("title_empty")
        inverted = facts.get("end_before_start")
        if type(title_empty) is not bool \
                or type(inverted) is not bool:
            return None
        expected = "refuse_title" if title_empty else \
            "refuse_range" if inverted else "proceed"
    elif phase == "account_set":
        filtered = facts.get("filtered")
        count = facts.get("account_count")
        if type(filtered) is not bool or type(count) is not int \
                or count < 0:
            return None
        expected = "empty" if filtered and count == 0 else "proceed"
    elif phase == "import_row":
        flags = [facts.get(k) for k in
                 ("summary_empty", "has_dtstart", "inverted")]
        if any(type(f) is not bool for f in flags):
            return None
        expected = "skip" if flags[0] or not flags[1] or flags[2] \
            else "proceed"
    elif phase == "upsert":
        uid_empty = facts.get("uid_empty")
        match = facts.get("match_count")
        if type(uid_empty) is not bool or type(match) is not int \
                or match < 0:
            return None
        if uid_empty:
            expected = "insert_new"
        elif match == 0:
            expected = "insert"
        else:
            if set(verdict) != {"action", "extra_count"} \
                    or action != "update_keep" \
                    or type(verdict.get("extra_count")) is not int \
                    or verdict["extra_count"] != match - 1:
                return None
            return {"action": "update_keep",
                    "extra_count": match - 1}
    else:
        return None
    if set(verdict) != {"action"} or action != expected:
        return None
    return {"action": expected}


def judged_calendar_space(value: Any) -> Optional[str]:
    """双引擎 calendar.store 信封 Space（账号 envelope）：
    有界账号文本，容器/超界/空读 None，不 repr 骑行。"""
    account = account_or_none(value)
    return account or None


def judged_calendar_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none

    return failure_method_or_none(value, methods)


def judged_calendar_params(value: Any) -> Optional[dict]:
    """真映射 params，secret 键丢弃；裸串/容器读 None。"""
    from src.common.failure_value import failure_params_or_none

    return failure_params_or_none(value)


def calendar_error_parts(error: Any, label: str) -> dict:
    """判定错误部件；中性标签，容器不 repr 骑行。"""
    from src.common.failure_value import failure_error_parts

    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = label
    return parts
