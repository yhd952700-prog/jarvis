"""投递判定唯一权威（delivery-check 20261226）。

系统告警投递（Apprise）与渠道外发回执（Twilio WhatsApp）的判定：
超时/严重级别/回执确认/渠道去重序归 TS 核心 ``delivery.value``
（sidecar/src/delivery-value-judgement.ts，dual-engine 335 batch A），
本模块只留探针（kind + float() repr、封顶标签串、渠道 sha256；
告警原文/渠道 URL/秘密不跨 IPC）。标题/正文文本塑形与渠道 URL
秘密部件提取因此留本地。核心不可用 fail-closed：默认超时、
UNKNOWN 严重级别、回执未确认、渠道不去重（重复投递胜于不投）。
出站 webhook 投递判定归 callback_value，不在此重复。
"""
from __future__ import annotations

from decimal import Decimal
from fractions import Fraction

import hashlib
import re
from typing import Any, List
from urllib.parse import parse_qsl, urlsplit

DEFAULT_TIMEOUT = 5.0
MAX_TIMEOUT = 60.0
TITLE_MAX = 200
BODY_MAX = 8000
_CTRL_RE = re.compile(r"[\x00-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]")


def _fact(value: Any):
    """Probe: kind + float() repr string; verdict in TS."""
    if value is None:
        return {"kind": "none", "value": None}
    if isinstance(value, bool):
        return {"kind": "bool", "value": None}
    if type(value) not in (int, float, str, Decimal, Fraction):
        return {"kind": "invalid", "value": None}
    try:
        return {"kind": "value", "value": repr(float(value))}
    except (TypeError, ValueError, OverflowError):
        return {"kind": "invalid", "value": None}


def _judge(method: str, params: dict):
    from src.dual_engine.delivery_value_judgement import judge

    try:
        verdict = judge(method, "global_legacy", params)
    except Exception:
        return None
    return verdict if isinstance(verdict, dict) else None


def delivery_timeout_or_default(value: Any,
                                default: float = DEFAULT_TIMEOUT) -> float:
    """单渠道超时：数值/数字串、有限、(0,60]；巨值钳 60，垃圾回默认。

    bool 不是超时（True 曾读成 1 秒）；字符串直传曾在 isfinite 崩。
    判定归 TS delivery.value，核心不可用回默认。
    """
    verdict = _judge("timeout", {
        "value": _fact(value), "default": _fact(default)})
    raw = verdict.get("timeout") if verdict else None
    if isinstance(raw, str):
        try:
            return float(raw)
        except ValueError:
            pass
    return float(default)


def severity_name(value: Any) -> str:
    """枚举/存量字符串严重级别 → 规范名；未知读 UNKNOWN 不崩。

    探针只送封顶标签串，判定归 TS；核心不可用读 UNKNOWN。
    """
    name = getattr(value, "name", value)
    label = name if isinstance(name, str) and len(name) <= 64 else None
    verdict = _judge("severity", {"name": label})
    raw = verdict.get("severity") if verdict else None
    return raw if isinstance(raw, str) else "UNKNOWN"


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
    """渠道去重保序：同一渠道配两遍只投递一次。

    探针只送 sha256，URL 原文不跨 IPC；核心不可用不去重
    （重复投递胜于不投递）。
    """
    if type(urls) is not list:
        return []
    hashes = [
        hashlib.sha256(
            url.encode("utf-8", "surrogatepass")
            if type(url) is str
            else type(url).__name__.encode("utf-8", "surrogatepass")
        ).hexdigest()
        for url in urls
    ]
    verdict = _judge("dedupe", {"hashes": hashes})
    keep = verdict.get("keep") if verdict else None
    if type(keep) is list and all(
            type(i) is int and 0 <= i < len(urls) for i in keep):
        return [urls[i] for i in keep]
    return list(urls)


def channel_secret_parts(urls: List[str]) -> List[str]:
    """渠道 URL 的秘密部件（整串/主机/密码/查询值），供日志脱敏。

    Apprise 自身日志可能只带主机或令牌片段、或 legacy 迁移前的
    原始 https URL，只抹整串不够。短部件（<4）不抹防误伤常用词。
    """
    if type(urls) not in (list, tuple):
        return []
    parts: List[str] = []
    for url in urls:
        if type(url) is not str or not url:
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


def provider_receipt_ok(result: Any) -> bool:
    """服务商回执真确认：dict + 非空字符串 sid + 状态非失败档。

    空 sid/失败状态曾被外发面报 sent=True（假送达）。探针只送
    形状事实与封顶状态标签，判定归 TS；核心不可用读未确认。
    """
    is_dict = type(result) is dict
    sid = result.get("sid") if is_dict else None
    status = result.get("status") if is_dict else None
    verdict = _judge("receipt", {
        "is_dict": is_dict,
        "sid_nonempty": isinstance(sid, str) and bool(sid.strip()),
        "status": status
        if isinstance(status, str) and len(status) <= 64 else None,
    })
    return bool(verdict and verdict.get("ok") is True)
