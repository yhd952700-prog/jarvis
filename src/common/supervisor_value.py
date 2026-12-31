"""进程监管形状判定唯一权威（supervisor-check 2026-12-27，续批 b）。

process_supervisor 共用：程序名（状态文件单段名）、命令 argv、计数、
时长、RSS 上限、路径、kind、存量状态恢复字段、env 数值、状态文件
呈现。垃圾一律读 None，调用方决定 raise 还是回默认，绝不 repr 骑行、
绝不把裸串逐字拆成 argv、绝不让 NaN/Inf 时长进退避与停机判定。
续批 b：全 exact 类型（evil 子类钩子永不跑）、secret 形/bidi 文本与
路径拒绝、命令呈现脱敏（执行 argv 不变）、状态文件白名单判定呈现。
"""
from __future__ import annotations
from src.common.policy_value import finite_number_or_none
from src.common.policy_value import int_in_range_or_default

import json
import math
import re
from pathlib import Path, PosixPath, WindowsPath
from typing import Any

from src.common.redaction import contains_secret

MAX_NAME_LEN = 128
MAX_ARGV_ITEMS = 256
MAX_ARG_LEN = 8192
MAX_FAILURES = 10_000
MAX_SECONDS = 86_400.0
MAX_MULTIPLIER = 1000.0
MAX_RSS_LIMIT_KB = 10**15
MAX_TEXT_LEN = 512
MAX_PATH_LEN = 4096
MAX_HISTORY_ENTRIES = 20
_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
_BIDI = frozenset(
    "\u061c\u200e\u200f\u202a\u202b\u202c\u202d\u202e"
    "\u2066\u2067\u2068\u2069\ufeff")
_SENSITIVE_FLAG = re.compile(
    r"^--?(api[-_]?key|access[-_]?token|auth|authorization|password|"
    r"passwd|secret|token|credential|private[-_]?key)(=.*)?$",
    re.IGNORECASE)
_SENSITIVE_ASSIGN = re.compile(
    r"^([A-Za-z_][A-Za-z0-9_]*)=(.*)$", re.DOTALL)
_SENSITIVE_KEY = re.compile(
    r"(api[-_]?key|access[-_]?token|auth|authorization|password|"
    r"passwd|secret|token|credential|private[-_]?key)",
    re.IGNORECASE)
_STATES = ("running", "backoff", "dead", "stopped")


def _has_bidi(value: str) -> bool:
    return any(ch in _BIDI for ch in value)


def _exact_text(value: Any, maximum: int) -> str | None:
    if type(value) is not str or len(value) > maximum or _has_bidi(value):
        return None
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return value


def clean_name(value: Any) -> str | None:
    """状态文件单段名：拒穿越/分隔符/点开头/容器/控制字符。"""
    if _exact_text(value, MAX_NAME_LEN) is None or not value:
        return None
    if ".." in value or not _NAME.match(value):
        return None
    return value


def clean_command(value: Any) -> list[str] | None:
    """argv 只认 exact list/tuple 真文本；裸串不逐字拆，容器不 repr。

    secret 形 argv 可执行（操作员自备），但呈现走 judged_command 脱敏；
    bidi 伪造参数拒绝。
    """
    if type(value) not in (list, tuple) or not value:
        return None
    if len(value) > MAX_ARGV_ITEMS:
        return None
    out: list[str] = []
    for item in value:
        if _exact_text(item, MAX_ARG_LEN) is None or "\x00" in item:
            return None
        out.append(item)
    if not out[0]:
        return None
    return out


def judged_command(value: Any) -> list[str]:
    """命令呈现判定：敏感旗标值/secret 形参数脱敏，bidi 剥离封顶。"""
    if type(value) not in (list, tuple):
        return []
    out: list[str] = []
    redact_next = False
    for item in value[:MAX_ARGV_ITEMS]:
        if type(item) is not str:
            out.append("[redacted]")
            redact_next = False
            continue
        text = "".join(ch for ch in item if ch not in _BIDI)[:MAX_TEXT_LEN]
        try:
            text.encode("utf-8")
        except UnicodeEncodeError:
            out.append("[redacted]")
            redact_next = False
            continue
        if redact_next:
            out.append("[redacted]")
            redact_next = False
            continue
        flag = _SENSITIVE_FLAG.match(text)
        if flag:
            if "=" in text:
                out.append(text.split("=", 1)[0] + "=[redacted]")
            else:
                out.append(text)
                redact_next = True
            continue
        assign = _SENSITIVE_ASSIGN.match(text)
        if assign and (_SENSITIVE_KEY.search(assign.group(1))
                       or contains_secret(assign.group(2))):
            out.append(assign.group(1) + "=[redacted]")
            continue
        out.append("[redacted]" if contains_secret(text) else text)
    return out


def clean_count(value: Any, *, minimum: int = 1,
                maximum: int = MAX_FAILURES) -> int | None:
    if type(value) is not int or type(minimum) is not int \
            or type(maximum) is not int:
        return None
    return value if minimum <= value <= maximum else None


def clean_seconds(value: Any, *, minimum: float = 0.0,
                  exclusive_minimum: bool = False,
                  maximum: float | None = MAX_SECONDS) -> float | None:
    lo = finite_number_or_none(minimum)
    hi = None if maximum is None else finite_number_or_none(maximum)
    if lo is None or (maximum is not None and hi is None):
        return None
    out = finite_number_or_none(value)
    if out is None or (hi is not None and out > hi):
        return None
    if exclusive_minimum:
        return out if out > lo else None
    return out if out >= lo else None


def clean_multiplier(value: Any, *, capped: bool = True) -> float | None:
    return clean_seconds(
        value, minimum=1.0,
        maximum=MAX_MULTIPLIER if capped is not False else None)


def clean_rss_limit_kb(value: Any) -> int | None:
    """None 合法（无上限）；其余只认 exact int。"""
    if value is None:
        return None
    return clean_count(value, minimum=1, maximum=MAX_RSS_LIMIT_KB)


def clean_path(value: Any) -> Path | None:
    if type(value) in (Path, PosixPath, WindowsPath):
        value = str(value)
    if _exact_text(value, MAX_PATH_LEN) is None or not value.strip():
        return None
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        return None
    if contains_secret(value):
        return None
    return Path(value)


def clean_kind(value: Any, allowed: Any) -> str | None:
    if _exact_text(value, MAX_NAME_LEN) is None:
        return None
    if type(allowed) not in (list, tuple) or len(allowed) > 64:
        return None
    return value if any(type(item) is str and item == value
                        for item in allowed) else None


def judged_count_or_zero(value: Any) -> int:
    """存量计数读面：垃圾读 0，不崩不骑行。"""
    out = clean_count(value, minimum=0)
    return out if out is not None else 0


def judged_seconds_or_none(value: Any) -> float | None:
    return clean_seconds(value)


def clean_text_or_none(value: Any) -> str | None:
    if _exact_text(value, MAX_TEXT_LEN * 4) is None or not value:
        return None
    text = " ".join(value.split())[:MAX_TEXT_LEN]
    if not text or contains_secret(text):
        return None
    return text


def clean_exit_code(value: Any) -> int | None:
    return int_in_range_or_default(value, -1024, 65535, None)


def parse_env_float(raw: Any) -> float | None:
    """env 数值：垃圾/NaN/Inf/下划线字面量读 None，调用方回默认。"""
    if _exact_text(raw, 64) is None or not raw.strip() or "_" in raw:
        return None
    try:
        out = float(raw)
    except ValueError:
        return None
    return out if math.isfinite(out) else None


def parse_env_int(raw: Any) -> int | None:
    if _exact_text(raw, 64) is None or not raw.strip() or "_" in raw:
        return None
    try:
        return int(raw, 10)
    except ValueError:
        return None


def _judged_history(value: Any) -> list[dict[str, Any]]:
    if type(value) is not list:
        return []
    out: list[dict[str, Any]] = []
    for row in value[-MAX_HISTORY_ENTRIES:]:
        if type(row) is not dict:
            continue
        judged: dict[str, Any] = {}
        for key in ("at", "event", "reason"):
            if key in row:
                judged[key] = clean_text_or_none(row.get(key))
        if "exit_code" in row:
            judged["exit_code"] = clean_exit_code(row.get("exit_code"))
        for key in ("run_seconds", "delay_seconds"):
            if key in row:
                judged[key] = judged_seconds_or_none(row.get(key))
        if "restart_count" in row:
            judged["restart_count"] = judged_count_or_zero(
                row.get("restart_count"))
        out.append(judged)
    return out


def judged_state(value: Any) -> dict[str, Any] | None:
    """状态文件/快照白名单判定呈现：额外键/secret/垃圾不骑行。"""
    if type(value) is not dict:
        return None
    out: dict[str, Any] = {}
    if "name" in value:
        name = clean_name(value.get("name"))
        if name is not None:
            out["name"] = name
    if "command" in value:
        out["command"] = judged_command(value.get("command"))
    if "state" in value:
        out["state"] = clean_kind(value.get("state"), _STATES)
    if "pid" in value:
        out["pid"] = clean_count(value.get("pid"), minimum=1,
                                 maximum=2**31 - 1)
    for key in ("restart_count", "consecutive_failures"):
        if key in value:
            out[key] = judged_count_or_zero(value.get(key))
    if "last_exit_code" in value:
        out["last_exit_code"] = clean_exit_code(value.get("last_exit_code"))
    for key in ("last_exit_reason", "last_started_at", "last_ended_at",
                "next_restart_at", "dead_lettered_at"):
        if key in value:
            out[key] = clean_text_or_none(value.get(key))
    for key in ("last_run_seconds", "next_delay_seconds"):
        if key in value:
            out[key] = judged_seconds_or_none(value.get(key))
    if "last_death_report" in value:
        path = clean_path(value.get("last_death_report"))
        out["last_death_report"] = str(path) if path is not None else None
    if "history" in value:
        out["history"] = _judged_history(value.get("history"))
    return out


from src.common.json_codec import strict_object_pairs as _no_duplicates


def parse_state_text(text: Any) -> dict[str, Any] | None:
    """状态文件严格解析：重复键整文件拒绝；NaN/Infinity 常量与溢出
    浮点读 None 后由 judged_state 字段级清洗（计数等真字段保留）。"""
    if type(text) is not str or len(text) > 1024 * 1024:
        return None
    try:
        parsed = json.loads(
            text,
            object_pairs_hook=_no_duplicates,
            parse_constant=lambda _name: None,
            parse_float=lambda raw: (
                float(raw) if math.isfinite(float(raw)) else None),
        )
    except (ValueError, RecursionError):
        return None
    return judged_state(parsed)
