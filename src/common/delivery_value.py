"""投递判定唯一权威（delivery-check 20261226）。

系统告警投递（Apprise）与渠道外发回执（Twilio WhatsApp）的形状
判定只在这里：超时有界、严重级别/标题/正文单行有界、服务商回执
必须真确认。渠道 URL 秘密部件提取供日志脱敏（只内部使用）。
出站 webhook 投递判定归 callback_value，不在此重复。
"""
from __future__ import annotations

import math
import re
from typing import Any, List
from urllib.parse import parse_qsl, urlsplit

DEFAULT_TIMEOUT = 5.0
MAX_TIMEOUT = 60.0
TITLE_MAX = 200
BODY_MAX = 8000
_SEVERITIES = {"LOW", "MEDIUM", "HIGH", "CRITICAL"}
_CTRL_RE = re.compile(r"[\x00-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]")


def delivery_timeout_or_default(value: Any,
                                default: float = DEFAULT_TIMEOUT) -> float:
    """单渠道超时：数值/数字串、有限、(0,60]；巨值钳 60，垃圾回默认。

    bool 不是超时（True 曾读成 1 秒）；字符串直传曾在 isfinite 崩。
    """
    if isinstance(value, bool) or value is None:
        return default
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    if not math.isfinite(number) or number <= 0:
        return default
    return min(number, MAX_TIMEOUT)


def severity_name(value: Any) -> str:
    """枚举/存量字符串严重级别 → 规范名；未知读 UNKNOWN 不崩。"""
    name = getattr(value, "name", value)
    if isinstance(name, str) and name.strip().upper() in _SEVERITIES:
        return name.strip().upper()
    return "UNKNOWN"


def _single_line(value: Any, limit: int) -> str:
    if not isinstance(value, str):
        return ""
    text = _CTRL_RE.sub(" ", value)
    text = " ".join(text.split())
    return text[:limit]


def alert_title(severity: Any, name: Any) -> str:
    label = _single_line(name, TITLE_MAX) or "alert"
    return f"[JARVIS][{severity_name(severity)}] {label}"


def alert_body_or_empty(message: Any) -> str:
    """投递正文有界：超界截断并明示（告警落盘仍是全文）。"""
    if not isinstance(message, str):
        return ""
    text = _CTRL_RE.sub(
        lambda m: m.group(0) if m.group(0) in "\n\t" else " ", message)
    if len(text) <= BODY_MAX:
        return text
    return text[:BODY_MAX] + "\n…[truncated for delivery]"


def dedupe_channels(urls: List[str]) -> List[str]:
    """渠道去重保序：同一渠道配两遍只投递一次。"""
    seen = set()
    out = []
    for url in urls:
        if url not in seen:
            seen.add(url)
            out.append(url)
    return out


def channel_secret_parts(urls: List[str]) -> List[str]:
    """渠道 URL 的秘密部件（整串/主机/密码/查询值），供日志脱敏。

    Apprise 自身日志可能只带主机或令牌片段、或 legacy 迁移前的
    原始 https URL，只抹整串不够。短部件（<4）不抹防误伤常用词。
    """
    parts: List[str] = []
    for url in urls:
        if not isinstance(url, str) or not url:
            continue
        parts.append(url)
        try:
            split = urlsplit(url)
        except ValueError:
            continue
        for piece in (split.hostname, split.password, split.username):
            if piece and len(piece) >= 4:
                parts.append(piece)
        for _key, val in parse_qsl(split.query):
            if val and len(val) >= 4:
                parts.append(val)
    # 长的先抹，避免短部件先替换破坏整串匹配。
    return sorted(set(parts), key=len, reverse=True)


_FAILED_STATUSES = {"failed", "undelivered", "canceled", "cancelled"}


def provider_receipt_ok(result: Any) -> bool:
    """服务商回执真确认：dict + 非空字符串 sid + 状态非失败档。

    空 sid/失败状态曾被外发面报 sent=True（假送达）。
    """
    if not isinstance(result, dict):
        return False
    sid = result.get("sid")
    if not isinstance(sid, str) or not sid.strip():
        return False
    status = result.get("status")
    if isinstance(status, str) and status.strip().lower() in _FAILED_STATUSES:
        return False
    return True
