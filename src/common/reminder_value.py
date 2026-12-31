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

import re
import unicodedata
from datetime import datetime, timedelta, timezone
from itertools import islice
from typing import Any, Dict, List, Optional

from src.common.dispatch_value import judged_dispatch_text
from src.common.queue_value import (
    judged_queue_flag, judged_queue_identity, judged_queue_job_id,
    judged_queue_version)
from src.common.policy_value import strict_int
from src.common.policy_value import is_noncharacter
from src.common.session_value import secret_shaped_text

__all__ = [
    "clean_reminder_delivery", "clean_reminder_record",
    "judged_ack_status", "judged_delivery_id",
    "judged_delivery_ids", "judged_delivery_status",
    "judged_dispatch_status", "judged_lead_minutes",
    "judged_reminder_channels", "judged_reminder_error",
    "judged_reminder_flag", "judged_reminder_id",
    "judged_reminder_key", "judged_reminder_lateness",
    "judged_reminder_limit", "judged_reminder_occurrence",
    "judged_reminder_owner", "judged_reminder_space_id",
    "judged_reminder_space_ids", "judged_reminder_spec",
    "judged_reminder_stamp", "judged_reminder_status",
    "judged_reminder_text", "judged_reminder_title",
    "judged_reminder_version", "judged_snooze_minutes",
]

MAX_LEAD_MINUTES = 7 * 24 * 60
MAX_SNOOZE_MINUTES = 7 * 24 * 60
_ACK_STATUSES = ("seen", "done", "snoozed", "dismissed")
_REPEAT_KINDS = ("once", "daily", "weekly")
_STATUSES = ("active", "completed", "cancelled", "deferred")
_DELIVERY_STATUSES = ("delivered", "missed", "deferred", "failed",
                      "unknown")
_DISPATCH_STATUSES = ("intent", "delivered", "failed", "unknown")
_RESERVED_IDS = ("system", "admin", "root", "superuser")
_RECORD_KEYS = (
    "id", "user_id", "title", "source_text", "time_text", "repeat_kind",
    "weekday", "hour", "minute", "run_at", "lead_minutes", "space_id",
    "version", "status", "last_fired_at", "last_error", "created_at",
    "updated_at")


_noncharacter = is_noncharacter  # sole authority (ci-other-cluster-a18)


def _invisible(text: str, *, body: bool = False) -> bool:
    """隐形格式字符判定（reminder-check-f/g）：bidi/零宽/CGJ/非字符
    绝不拆影子身份或骑行标题；正文保留换行/制表与 emoji 变体
    选择符（补充变体选择符正文亦拒，g），ZWNJ/ZWJ 保留人名用法。"""
    for ch in text:
        if ch in "\u200c\u200d":
            continue
        if body and ch in "\n\t":
            continue
        if body and "\ufe00" <= ch <= "\ufe0f":
            continue
        if ch == "\u034f" or _noncharacter(ch) \
                or unicodedata.category(ch) in (
                    "Cc", "Cf", "Cs", "Zl", "Zp"):
            return True
        if "\U000e0100" <= ch <= "\U000e01ef" or (
                not body and "\ufe00" <= ch <= "\ufe0f"):
            return True
    return False


def _canonical(text: str, *, collapse: bool = False) -> str:
    """NFC + Zs 折叠规范形（g）：NFD/NBSP 拼写与普通形同一身份，
    绝不拆影子 id/Space/标题。"""
    folded = "".join(
        " " if unicodedata.category(ch) == "Zs" else ch
        for ch in unicodedata.normalize("NFC", text))
    return " ".join(folded.split()) if collapse else folded.strip()


def _has_substance(text: str) -> bool:
    """须有可见基字（g）：纯组合标记/纯连接符不是身份/标题。"""
    return any(
        ch not in "\u200c\u200d"
        and not ("\ufe00" <= ch <= "\ufe0f")
        and unicodedata.category(ch) not in ("Mn", "Me", "Zs")
        for ch in text)


def _shadow_word(value: Any, allowed: Any) -> Optional[str]:
    """可识别影子拼写读真词（g）：active+零宽/大写绝不读 cancelled
    停掉真提醒，daily+NBSP 绝不读 once；垃圾仍读 None。"""
    if type(value) is not str or len(value) > 64:
        return None
    kept = "".join(
        " " if unicodedata.category(ch) == "Zs" else ch
        for ch in unicodedata.normalize("NFC", value)
        if ch != "\u034f" and not _noncharacter(ch)
        and unicodedata.category(ch) not in ("Cc", "Cf", "Cs", "Zl", "Zp")
        and not ("\ufe00" <= ch <= "\ufe0f"
                 or "\U000e0100" <= ch <= "\U000e01ef"))
    word = kept.strip().lower()
    return word if word in allowed else None


_secret = secret_shaped_text  # sole authority (ci-other-cluster-a18)


def judged_reminder_id(value: Any) -> str:
    """身份只认有界真文本；容器/超长读空（绝不 repr/截断撞身份）。

    exact str + 原始长度先判 + secret 形/隐形字符拒绝（f）；
    命名空间/ADS/编码/Windows/穿越第二拼写委托 grant 唯一
    权威（h：agent:alice/alice:ads/%61lice/CON 与裸名并存，
    取消/归属永远够不着影子行），全角折叠同一身份，边缘
    标点/双点/保留名拒绝；email/café/__digest__ 保留。
    """
    if type(value) is not str or len(value) > 1024:
        return ""
    # ci57: service-generated reminder ids are uuid hex12; the
    # all-digit draw (~0.35%/id, 287 ids in the 24h stability
    # test) read as phone/PII and creation refused its own id.
    if re.fullmatch(r"[0-9a-f]{12}", value):
        return value
    judged = _canonical(judged_queue_identity(value), collapse=True)
    if not judged or not _has_substance(judged) \
            or _secret(judged) or _invisible(judged):
        return ""
    if judged == "__digest__":
        return judged
    from src.common.grant_value import grant_id_or_none
    granted = grant_id_or_none(judged)
    if granted is None or len(granted) > 200:
        return ""
    if granted != "__digest__" and (
            granted.casefold() in _RESERVED_IDS
            or ".." in granted or granted == "*"
            or not (granted[0].isalnum() and granted[-1].isalnum())):
        return ""
    if "@" in granted:
        local, _, domain = granted.partition("@")
        if not local or "." not in domain or "@" in domain:
            return ""
    return granted


def judged_reminder_text(value: Any, cap: int = 1000) -> str:
    """正文 exact + 原始长度先判 + 隐形字符拒绝（f）；主人正文
    secret 形内容保留（内容口径），审计面另判。"""
    if type(cap) is not int or not 0 <= cap <= 100000:
        cap = 1000
    if type(value) is not str:
        return ""
    # 巨长正文有界头部截断（g）：绝不整段扫描，亦不整份丢弃。
    judged = _canonical(judged_dispatch_text(value[:cap + 1024], cap))
    if _invisible(judged, body=True) \
            or (judged and not _has_substance(judged)):
        return ""
    return judged


def judged_reminder_title(value: Any) -> str:
    """标题只认真文本封顶；容器读空（调用方中性报错，绝不 repr 落盘）。"""
    if type(value) is not str:
        return ""
    judged = _canonical(
        judged_dispatch_text(value[:1524], 500), collapse=True)
    if _invisible(judged) or (judged and not _has_substance(judged)):
        return ""
    return judged


def judged_reminder_flag(value: Any) -> bool:
    """旗标只认真 True；"false"/1/容器绝不读成 snooze/quiet_deferred。"""
    return judged_queue_flag(value)


def judged_reminder_version(value: Any) -> int:
    """版本只认非负真整数封顶；垃圾读 0（永不匹配真 payload 版本）。"""
    return judged_queue_version(value)


def _judged_int(value: Any) -> Optional[int]:
    """真整数或十进制数字文本（工具层 LLM 传参）；bool/float/容器读 None。"""
    if type(value) is int:
        return value
    if type(value) is str and len(value) <= 64:
        text = value.strip()
        digits = text[1:] if text.startswith("-") else text
        if digits and len(digits) <= 19 and digits.isascii() \
                and digits.isdigit():
            return int(text)
    return None


def judged_delivery_id(value: Any) -> Optional[int]:
    """投递 id 只认 rowid 带内真整数/数字文本；bool/float 绝不冒充。"""
    return judged_queue_job_id(_judged_int(value))


def judged_delivery_ids(value: Any) -> List[int]:
    """投递 id 名单只认 list/tuple 真整数；裸串绝不逐字拆。"""
    if type(value) not in (list, tuple):
        return []
    out: List[int] = []
    for item in islice(value, 5000):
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
    """exact int 才认；垃圾 default 绝不原样回吐（f）。"""
    if type(value) is int:
        return max(1, min(value, 500))
    return max(1, min(default, 500)) if type(default) is int else 50


def judged_ack_status(value: Any) -> Optional[str]:
    return _shadow_word(value, _ACK_STATUSES)


def judged_reminder_space_id(value: Any) -> Optional[str]:
    return judged_reminder_id(value) or None


def judged_reminder_space_ids(value: Any) -> List[str]:
    """Space 名单：裸串读单个 Space，绝不逐字拆；容器条目不 repr。

    exact 容器 + 有界扫描 + 逐个身份判定（f）：evil list 迭代
    钩子与 secret 形 Space 绝不骑行，巨名单绝不整表物化。
    """
    if type(value) is str:
        items: Any = [value]
    elif type(value) in (list, tuple):
        items = islice(value, 1000)
    else:
        return []
    out: List[str] = []
    seen = set()
    for item in items:
        space_id = judged_reminder_space_id(item)
        # 大小写/全角影子是同一 Space（h），绝不两份进过滤名单。
        if space_id and space_id.casefold() not in seen:
            seen.add(space_id.casefold())
            out.append(space_id)
        if len(out) >= 64:
            break
    return out


def _judged_clock(value: Any, high: int) -> Optional[int]:
    if type(value) is not int:
        return None
    return value if 0 <= value <= high else None


def _judged_run_at(value: Any, *, past: bool = False) -> str:
    """时刻规范形（g）：须带时间成分、年份 2000–2100，带时区
    折算 naive UTC（生产者形状，describe 按 naive UTC 读）；
    裸日期/古代/9999 绝不钉死提醒，created/last_fired 未来读空。"""
    if type(value) is not str or len(value) > 128:
        return ""
    text = value.strip()[:64]
    if "T" not in text and " " not in text:
        return ""
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return ""
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(timezone.utc).replace(tzinfo=None)
    if not 2000 <= parsed.year <= 2100:
        return ""
    if past and parsed > datetime.now(timezone.utc).replace(
            tzinfo=None) + timedelta(seconds=300):
        return ""
    return parsed.isoformat()


def judged_reminder_stamp(value: Any, *, past: bool = False) -> str:
    """写面时刻判定（h）：与读面同一规范形，垃圾/9999 读空。"""
    return _judged_run_at(value, past=past)


def judged_reminder_status(value: Any) -> Optional[str]:
    return _shadow_word(value, _STATUSES)


def judged_delivery_status(value: Any) -> Optional[str]:
    return _shadow_word(value, _DELIVERY_STATUSES)


def judged_dispatch_status(value: Any) -> Optional[str]:
    return _shadow_word(value, _DISPATCH_STATUSES)


def judged_reminder_occurrence(value: Any) -> str:
    """触发时刻段：规范 ISO 或 snooze:<token> 生产者形状（h）。"""
    stamp = _judged_run_at(value)
    if stamp:
        return stamp
    if type(value) is str and value.startswith("snooze:"):
        token = value[len("snooze:"):]
        if 1 <= len(token) <= 64 and all(
                ch.isascii() and (ch.isalnum() or ch in "-_")
                for ch in token):
            return value
    if type(value) is str and value.startswith("digest:"):
        lo, sep, hi = value[len("digest:"):].partition("-")
        if sep and lo.isascii() and lo.isdigit() \
                and hi.isascii() and hi.isdigit() \
                and len(lo) <= 19 and len(hi) <= 19:
            return value
    return ""


def judged_reminder_error(value: Any) -> Optional[str]:
    """审计错误面（h）：secret/拆分 secret/容器读 None，绝不落盘。"""
    text = judged_reminder_text(value, 1000)
    if not text:
        return None
    compact = "".join(
        ch for ch in text
        if not ch.isspace() and unicodedata.category(ch) != "Zs"
        and ch != "\u034f" and not _noncharacter(ch)
        and unicodedata.category(ch) not in ("Cc", "Cf", "Cs", "Zl", "Zp")
        and not ("\ufe00" <= ch <= "\ufe0f"
                 or "\U000e0100" <= ch <= "\U000e01ef"))
    return text if not _secret(text) and not _secret(compact) else None


def judged_reminder_channels(value: Any) -> Optional[List[Dict[str, Any]]]:
    """投递通道名单（h）：白名单键，secret detail/额外键绝不落盘；
    容器整体读 None（写面拒绝），坏条目丢弃。"""
    if type(value) not in (list, tuple) or len(value) > 32:
        return None
    out: List[Dict[str, Any]] = []
    for item in value:
        if type(item) is not dict:
            continue
        channel = judged_reminder_id(item.get("channel"))
        if not channel or type(item.get("ok")) is not bool:
            continue
        out.append({
            "channel": channel, "ok": item["ok"],
            "detail": judged_reminder_error(item.get("detail")) or "",
        })
    return out


def judged_reminder_lateness(value: Any) -> Optional[float]:
    """迟到秒数（h）：exact 有限数封顶，inf/bool/-0.0 绝不骑行。"""
    if value is None:
        return None
    if type(value) not in (int, float):
        return None
    number = float(value)
    if number != number or number in (float("inf"), float("-inf")) \
            or not -3660 * 86400 <= number <= 3660 * 86400:
        return None
    return number + 0.0 if number else 0.0


def judged_reminder_owner(value: Any) -> str:
    """dispatch owner（host:pid:hex 生产者形状）：有界真文本。"""
    text = judged_reminder_text(value, 200)
    return text if text and not _secret(text) else ""


def judged_reminder_key(value: Any) -> str:
    """dispatch 幂等键（h）：reminder:<id>:v<n>:<occurrence>[:dispatch]
    逐段判定重建，secret/影子键绝不落盘或冒充他人标记。"""
    if type(value) is not str or len(value) > 512:
        return ""
    text = value.strip()
    suffix = ""
    if text.endswith(":dispatch"):
        suffix, text = ":dispatch", text[:-len(":dispatch")]
    parts = text.split(":", 3)
    if len(parts) != 4 or parts[0] != "reminder":
        return ""
    reminder_id = judged_reminder_id(parts[1])
    version = parts[2]
    occurrence = judged_reminder_occurrence(parts[3])
    if not reminder_id or not occurrence or len(version) < 2 \
            or version[0] != "v" or not version[1:].isascii() \
            or not version[1:].isdigit() \
            or int(version[1:]) > 1_000_000_000:
        return ""
    return (f"reminder:{reminder_id}:v{int(version[1:])}:"
            f"{occurrence}{suffix}")


def judged_reminder_spec(spec: Any) -> Optional[Dict[str, Any]]:
    """创建/重排 spec 写面判定（h）：空标题/重复不一致/9999 时刻
    /容器字段绝不落盘，判定归本权威不另立副本。"""
    title = judged_reminder_title(getattr(spec, "title", None))
    repeat = _shadow_word(getattr(spec, "repeat_kind", None),
                          _REPEAT_KINDS)
    run_at = getattr(spec, "run_at", None)
    if not title or repeat is None or type(run_at) is not datetime:
        return None
    if run_at.tzinfo is not None:
        run_at = run_at.astimezone(timezone.utc).replace(tzinfo=None)
    if not 2000 <= run_at.year <= 2100:
        return None
    weekday = getattr(spec, "weekday", None)
    hour = getattr(spec, "hour", None)
    minute = getattr(spec, "minute", None)
    if weekday is not None and _judged_clock(weekday, 6) is None:
        return None
    if hour is not None and _judged_clock(hour, 23) is None:
        return None
    if minute is not None and _judged_clock(minute, 59) is None:
        return None
    if (hour is None) != (minute is None):
        return None
    if repeat in ("daily", "weekly") and hour is None:
        return None
    if repeat == "weekly" and weekday is None:
        return None
    if repeat != "weekly" and weekday is not None:
        return None
    lead = judged_lead_minutes(getattr(spec, "lead_minutes", None))
    if lead is None:
        return None
    return {
        "title": title,
        "source_text": judged_reminder_text(
            getattr(spec, "source_text", None), 2000),
        "time_text": judged_reminder_text(
            getattr(spec, "time_text", None), 200),
        "repeat_kind": repeat, "weekday": weekday, "hour": hour,
        "minute": minute, "run_at": run_at.isoformat(),
        "lead_minutes": lead,
    }


def clean_reminder_delivery(record: Any) -> Optional[Dict[str, Any]]:
    """存量投递行读面清洗（h）：影子状态读真词，secret 通道/错误
    /inf 迟到/垃圾时刻绝不骑行读面；只清洗不回写不删。"""
    if type(record) is not dict:
        return None
    import json as _json
    channels_raw = record.get("channels")
    if type(channels_raw) is str:
        try:
            channels_raw = _json.loads(channels_raw) \
                if channels_raw else []
        except ValueError:
            channels_raw = []
    delivery_id = record.get("id")
    return {
        "id": delivery_id if type(delivery_id) is int
        and 1 <= delivery_id <= 2 ** 63 - 1 else None,
        "reminder_id": judged_reminder_id(record.get("reminder_id")),
        "user_id": judged_reminder_id(record.get("user_id")),
        "occurrence": judged_reminder_occurrence(
            record.get("occurrence")),
        "status": judged_delivery_status(record.get("status")) or "",
        "channels": judged_reminder_channels(channels_raw) or [],
        "error": judged_reminder_error(record.get("error")),
        "lateness_seconds": judged_reminder_lateness(
            record.get("lateness_seconds")),
        "created_at": _judged_run_at(record.get("created_at")),
        "ack_status": judged_ack_status(record.get("ack_status")),
        "acked_at": _judged_run_at(record.get("acked_at")) or None,
        "digested_at": _judged_run_at(record.get("digested_at")) or None,
    }


def clean_reminder_record(record: Any) -> Optional[Dict[str, Any]]:
    """存量提醒行读面清洗：坏字段读中性值，一行坏不拖垮整表。

    只清洗不回写不删（Hughes 已批删坏行，须备份+清单+CI 绿轮）。
    """
    if type(record) is not dict:
        return None
    # 白名单列（f）：额外键/secret 字段绝不骑行读面，
    # created/updated/last_fired 同 run_at 时间判定，
    # status 只认合法集，last_error 审计面 secret 形读空。
    cleaned: Dict[str, Any] = {key: None for key in _RECORD_KEYS}
    cleaned["id"] = judged_reminder_id(record.get("id"))
    cleaned["user_id"] = judged_reminder_id(record.get("user_id"))
    cleaned["title"] = judged_reminder_title(record.get("title"))
    cleaned["source_text"] = judged_reminder_text(
        record.get("source_text"), 2000)
    cleaned["time_text"] = judged_reminder_text(record.get("time_text"), 200)
    cleaned["repeat_kind"] = (
        _shadow_word(record.get("repeat_kind"), _REPEAT_KINDS) or "once")
    cleaned["status"] = (
        _shadow_word(record.get("status"), _STATUSES) or "cancelled")
    cleaned["weekday"] = _judged_clock(record.get("weekday"), 6)
    cleaned["hour"] = _judged_clock(record.get("hour"), 23)
    cleaned["minute"] = _judged_clock(record.get("minute"), 59)
    cleaned["run_at"] = _judged_run_at(record.get("run_at"))
    lead = judged_lead_minutes(record.get("lead_minutes"))
    cleaned["lead_minutes"] = lead if lead is not None else 0
    cleaned["space_id"] = judged_reminder_space_id(record.get("space_id"))
    cleaned["version"] = judged_reminder_version(record.get("version"))
    cleaned["last_fired_at"] = _judged_run_at(
        record.get("last_fired_at"), past=True) or None
    cleaned["last_error"] = judged_reminder_error(
        record.get("last_error"))
    cleaned["created_at"] = _judged_run_at(
        record.get("created_at"), past=True)
    cleaned["updated_at"] = _judged_run_at(
        record.get("updated_at"), past=True)
    # 重复一致性（g，生产者形状）：daily/weekly 须时刻、weekly 须
    # weekday，缺则读 once 绝不假装重复；once/daily 不带 weekday。
    if cleaned["repeat_kind"] in ("daily", "weekly") and (
            cleaned["hour"] is None or cleaned["minute"] is None
            or (cleaned["repeat_kind"] == "weekly"
                and cleaned["weekday"] is None)):
        cleaned["repeat_kind"] = "once"
    if cleaned["repeat_kind"] != "weekly":
        cleaned["weekday"] = None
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
    if type(outcome) is not dict:
        return None
    epoch_us = outcome.get("run_at_epoch_us")
    if type(epoch_us) is not int:
        return None
    # 年份 2000–2100（g）：epoch 0/9999 篡改绝不读真提醒时刻。
    if not 946684800_000000 <= epoch_us <= 4102444800_000000:
        return None
    title = judged_reminder_title(outcome.get("title"))
    repeat = outcome.get("repeat_kind")
    if not title or type(repeat) is not str or repeat not in _REPEAT_KINDS:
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
    if type(lead_raw) is not int \
            or not 0 <= lead_raw <= MAX_LEAD_MINUTES:
        return None
    lead = lead_raw
    # 生产者一致性（g）：daily/weekly 须时刻、weekly 须 weekday、
    # once/daily 不带 weekday，篡改 verdict 整份 fail-closed。
    if repeat in ("daily", "weekly") and (hour is None or minute is None):
        return None
    if repeat == "weekly" and weekday is None:
        return None
    if repeat != "weekly" and weekday is not None:
        return None
    return {
        "run_at_epoch_us": epoch_us, "title": title,
        "repeat_kind": repeat, "weekday": weekday,
        "hour": hour, "minute": minute,
        "time_text": judged_reminder_text(outcome.get("time_text"), 200),
        "source_text": judged_reminder_text(
            outcome.get("source_text"), 2000),
        "lead_minutes": lead,
    }


_SETTINGS_PLANS = {
    "settings_plan": ["quiet_enabled", "quiet_start", "quiet_end",
                      "threshold", "snooze", "shape"],
    "update_plan": ["unknown", "quiet_enabled", "quiet_start",
                    "quiet_end", "quiet_start_minutes",
                    "quiet_end_minutes", "missed_threshold_minutes",
                    "missed_threshold_hours", "snooze_minutes",
                    "outcome"],
}
_TRUTHY_WORDS = ("1", "true", "yes", "on", "enabled")
_FALSY_WORDS = ("0", "false", "no", "off", "disabled")
_ALLOWED_SORTED = [6, 5, 0, 2, 4, 1, 3, 7]


_exact_int = strict_int  # sole authority (ci-other-cluster-a18)


def _fact_int(fact: Any) -> Optional[int]:
    if type(fact) is not dict or set(fact) != {"value"}:
        return None
    text = fact["value"]
    if type(text) is not str or not text or len(text) > 19:
        return None
    digits = text[1:] if text.startswith("-") else text
    if not digits.isdigit():
        return None
    return int(text)


def _fact_error(fact: Any) -> Optional[str]:
    if type(fact) is not dict or set(fact) != {"error"}:
        return None
    return fact["error"] if fact["error"] in ("int", "other") else None


def _hhmm_text(minutes: int) -> str:
    hour, minute = divmod(minutes, 60)
    return f"{hour:02d}:{minute:02d}"


def judged_settings_verdict(method: Any, verdict: Any,
                            params: Any) -> Dict[str, Any]:
    """TS settings verdict judged exact against staged facts.

    A tampered verdict never reads "false" as quiet-on, stores a
    container flag, wraps unknown indices, writes on a bogus
    outcome, or rides garbage shape values / secret keys to the
    caller. Garbage raises ValueError (neutral, zero echo).
    """
    bad = ValueError("bad reminder settings verdict")
    if type(method) is not str or type(verdict) is not dict \
            or type(params) is not dict:
        raise bad
    keys = set(verdict)
    if method in _SETTINGS_PLANS:
        if keys != {"steps"} or verdict["steps"] != _SETTINGS_PLANS[method]:
            raise bad
        return verdict
    if method == "truthy":
        normalized = params.get("normalized")
        if keys != {"value"} or type(verdict["value"]) is not bool \
                or type(normalized) is not str or len(normalized) > 64 \
                or verdict["value"] != (normalized in _TRUTHY_WORDS):
            raise bad
        return verdict
    if method == "hhmm":
        fact = params.get("fact")
        if _fact_error(fact) is not None:
            if verdict != {"action": "raise", "source": "int"}:
                raise bad
            return verdict
        value = _fact_int(fact)
        if value is None or keys != {"action", "text"} \
                or verdict["action"] != "ok" \
                or verdict["text"] != _hhmm_text(value):
            raise bad
        return verdict
    if method == "setting_minutes":
        fact = params.get("fact")
        minimum = _exact_int(params.get("minimum"))
        maximum = _exact_int(params.get("maximum"))
        if minimum is None or maximum is None or minimum > maximum:
            raise bad
        error = _fact_error(fact)
        if error == "other":
            if verdict != {"action": "raise", "source": "int"}:
                raise bad
            return verdict
        if error == "int":
            if verdict != {"action": "raise_int"}:
                raise bad
            return verdict
        value = _fact_int(fact)
        if value is None:
            raise bad
        if not minimum <= value <= maximum:
            if verdict != {"action": "raise_range", "value": str(value)}:
                raise bad
            return verdict
        if verdict != {"action": "ok", "value": value}:
            raise bad
        return verdict
    if method == "parse_hhmm":
        parts = _exact_int(params.get("parts"))
        if parts is None:
            raise bad
        if parts != 2:
            if verdict != {"action": "raise_format"}:
                raise bad
            return verdict
        hour_fact, minute_fact = params.get("hour"), params.get("minute")
        for fact, source in ((hour_fact, "hour_int"),
                             (minute_fact, "minute_int")):
            error = _fact_error(fact)
            if error == "other":
                if verdict != {"action": "raise", "source": source}:
                    raise bad
                return verdict
            if error == "int":
                if verdict != {"action": "raise_format"}:
                    raise bad
                return verdict
        hour, minute = _fact_int(hour_fact), _fact_int(minute_fact)
        if hour is None or minute is None:
            raise bad
        if not (0 <= hour <= 23 and 0 <= minute <= 59):
            if verdict != {"action": "raise_invalid"}:
                raise bad
            return verdict
        if verdict != {"action": "ok", "value": hour * 60 + minute}:
            raise bad
        return verdict
    if method == "quiet_enabled":
        present = params.get("present")
        if present is not True:
            if present is not False or verdict != {"action": "skip"}:
                raise bad
            return verdict
        if params.get("is_bool") is True:
            bool_value = params.get("bool_value")
            if type(bool_value) is not bool or verdict != {
                    "action": "set", "value": "1" if bool_value else "0"}:
                raise bad
            return verdict
        if params.get("is_bool") is not False:
            raise bad
        normalized = params.get("normalized")
        if type(normalized) is not str or len(normalized) > 64:
            raise bad
        expected = ({"action": "set", "value": "0"}
                    if normalized in _FALSY_WORDS
                    else {"action": "check_truthy"})
        if verdict != expected:
            raise bad
        return verdict
    if method == "unknown":
        indices = params.get("allowed_index")
        if type(indices) is not list or len(indices) > 1000 or any(
                type(i) is not int or not -1 <= i <= 7 for i in indices):
            raise bad
        unknown = [pos for pos, i in enumerate(indices) if i == -1]
        expected = ({"action": "ok"} if not unknown else {
            "action": "error", "unknown": unknown,
            "allowed_sorted": list(_ALLOWED_SORTED)})
        if verdict != expected:
            raise bad
        return verdict
    if method == "missed_hours":
        fact = params.get("fact")
        if type(fact) is not dict or len(fact) != 1:
            raise bad
        if "error" in fact:
            expected = ({"action": "raise", "source": "float"}
                        if fact["error"] == "other"
                        else {"action": "raise_float"}
                        if fact["error"] == "float" else None)
            if verdict != expected:
                raise bad
            return verdict
        if "special" in fact:
            if fact["special"] not in ("nan", "inf", "-inf") \
                    or verdict != {"action": "raise_range"}:
                raise bad
            return verdict
        hours = fact.get("value")
        if type(hours) not in (int, float) or hours != hours \
                or hours in (float("inf"), float("-inf")):
            raise bad
        if not 0 < hours <= 7 * 24:
            if verdict != {"action": "raise_range"}:
                raise bad
            return verdict
        if verdict != {"action": "ok",
                       "value": max(1, round(hours * 60))}:
            raise bad
        return verdict
    if method == "shape":
        quiet = params.get("quiet_enabled")
        start = _exact_int(params.get("start"))
        end = _exact_int(params.get("end"))
        threshold = _exact_int(params.get("threshold"))
        snooze = _exact_int(params.get("snooze"))
        if type(quiet) is not bool or start is None or end is None \
                or threshold is None or snooze is None \
                or not 0 <= start <= 1439 or not 0 <= end <= 1439 \
                or not 1 <= threshold <= 7 * 24 * 60 \
                or not 1 <= snooze <= 24 * 60:
            raise bad
        quiet_start, quiet_end = _hhmm_text(start), _hhmm_text(end)
        cents_num = threshold * 5
        cents = cents_num // 3 + (1 if cents_num % 3 == 2 else 0)
        expected = {
            "quiet_enabled": quiet, "quiet_start": quiet_start,
            "quiet_end": quiet_end, "quiet_start_minutes": start,
            "quiet_end_minutes": end,
            "missed_threshold_minutes": threshold,
            "missed_threshold_hours": cents / 100,
            "snooze_minutes": snooze,
            "quiet_text": (f"勿扰 {quiet_start}–{quiet_end}"
                           if quiet else "勿扰已关闭"),
        }
        if verdict != expected:
            raise bad
        return verdict
    if method == "outcome":
        updates = _exact_int(params.get("updates"))
        if updates is None or updates < 0 or verdict != {
                "action": "updated" if updates > 0 else "noop"}:
            raise bad
        return verdict
    raise bad
