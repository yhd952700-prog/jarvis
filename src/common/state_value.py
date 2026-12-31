"""自升级状态形状判定唯一权威（state-check 20261228）。

状态机判定（合法/瞬态状态集、锁死门槛、转移）唯一权威仍在 TS
核心 ``sidecar/src/selfupgrade-state.ts``，本模块只判适配层形状：
快照计数/状态 token/文本/历史、known-good 白名单、journal 记录、
verdict 计数回填。垃圾快照结构（非 dict、计数 bool/负数/巨数/
字符串、状态影子拼写）读 None 由调用方 fail-closed 拒绝，绝不
静默清零绕过锁死门槛；secret/容器文本清洗读空，绝不落盘。
secret 形状与文本清洗委托 session_value，不另立副本。
"""
from __future__ import annotations

import re
import unicodedata
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from src.common.session_value import secret_shaped_text, session_text_clean

_COUNTER_CAP = 1_000_000
_STATE_RE = re.compile(r"^[A-Z][A-Z0-9_]{0,63}$")
_SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")
_KEY_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,63}$")
_DETAIL_CAP = 1024
_HISTORY_CAP = 50


def state_counter_or_none(value: Any, *, minimum: int = 0) -> Optional[int]:
    """Exact bounded counter; bool/float/str/negative/huge refuse."""
    if type(value) is not int or type(minimum) is not int:
        return None
    if value < minimum or value > _COUNTER_CAP:
        return None
    return value


def state_token_or_none(value: Any) -> Optional[str]:
    """State enum token shape only; membership is the TS core's."""
    if type(value) is not str or not _STATE_RE.match(value):
        return None
    return value


def state_detail_clean(value: Any) -> str:
    """Detail/reason/last-error text: garbage or secret reads empty."""
    return session_text_clean(value, _DETAIL_CAP)


def _history_entry_clean(entry: Any) -> Optional[Dict[str, Any]]:
    if type(entry) is not dict:
        return None
    out: Dict[str, Any] = {}
    for key in ("at", "event", "state", "detail", "reason"):
        if key in entry:
            text = session_text_clean(entry.get(key), _DETAIL_CAP)
            if text:
                out[key] = text
    failures = state_counter_or_none(entry.get("failures"))
    if failures is not None:
        out["failures"] = failures
    return out or None


def state_history_clean(value: Any) -> List[Dict[str, Any]]:
    if type(value) is not list:
        return []
    out = []
    for entry in value[-_HISTORY_CAP:]:
        clean = _history_entry_clean(entry)
        if clean is not None:
            out.append(clean)
    return out


def _updated_at_clean(value: Any) -> str:
    text = session_text_clean(value, 64)
    if not text:
        return ""
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return ""
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    if parsed > datetime.now(timezone.utc) + timedelta(seconds=300):
        return ""
    return text


def clean_state_snapshot(data: Any) -> Optional[Dict[str, Any]]:
    """Snapshot dict or None (structural garbage, fail closed)."""
    if type(data) is not dict:
        return None
    state = state_token_or_none(data.get("state", "IDLE"))
    failures = state_counter_or_none(data.get("consecutive_failures", 0))
    cap = state_counter_or_none(
        data.get("max_consecutive_failures", 3), minimum=1)
    if state is None or failures is None or cap is None:
        return None
    return {
        "state": state,
        "consecutive_failures": failures,
        "max_consecutive_failures": cap,
        "attempt_id": session_text_clean(data.get("attempt_id", ""), 256),
        "last_error": state_detail_clean(data.get("last_error", "")),
        "updated_at": _updated_at_clean(data.get("updated_at", "")),
        "history": state_history_clean(data.get("history", [])),
    }


_KNOWN_GOOD_TEXT = ("version", "installer", "install_dir", "data_dir",
                    "recorded_at")


def clean_known_good(data: Any) -> Optional[Dict[str, Any]]:
    """Known-good whitelist; unknown/secret keys never ride along."""
    if type(data) is not dict:
        return None
    out: Dict[str, Any] = {}
    for key in _KNOWN_GOOD_TEXT:
        if key in data:
            text = session_text_clean(data.get(key), 4096)
            if text:
                out[key] = text
    sha = data.get("sha256")
    if type(sha) is str and _SHA256_RE.match(sha.strip()):
        out["sha256"] = sha.strip().lower()
    port = data.get("port")
    if type(port) is int and 1 <= port <= 65535:
        out["port"] = port
    return out or None


def clean_journal_record(record: Any) -> Dict[str, Any]:
    """Journal scalar whitelist: nested/secret/container values drop."""
    if type(record) is not dict:
        return {}
    out: Dict[str, Any] = {}
    for key, value in list(record.items())[:32]:
        if type(key) is not str or not _KEY_RE.match(key):
            continue
        if key in ("prev", "line_sha256"):
            continue
        if type(value) is bool:
            out[key] = value
        elif type(value) is int:
            counter = state_counter_or_none(value)
            if counter is not None:
                out[key] = counter
        elif type(value) is str:
            text = session_text_clean(value, 4096)
            if text and not secret_shaped_text(text):
                out[key] = text
    return out


def verdict_counter_or_none(value: Any) -> Optional[int]:
    """Verdict counter backfill: exact int only, -0.0/bool refuse."""
    return state_counter_or_none(value)


def verdict_token_or_none(value: Any) -> Optional[str]:
    if type(value) is not str or len(value) > 64:
        return None
    if any(unicodedata.category(ch).startswith("C") for ch in value):
        return None
    return value if value and not secret_shaped_text(value) else None


__all__ = [
    "clean_journal_record", "clean_known_good", "clean_state_snapshot",
    "state_counter_or_none", "state_detail_clean", "state_history_clean",
    "state_token_or_none", "verdict_counter_or_none",
    "verdict_token_or_none",
]
