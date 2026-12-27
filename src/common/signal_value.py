"""信号形状判定唯一权威（signal-check 2026-12-27）。

探针实证的残留缺陷：物理暂停 signum 垃圾崩、bool 装上
SIGHUP、越界崩而非诚实 unsupported；诊断日志信号收集遇
垃圾 logs 整表崩；拒绝/失败信号的容器 reason 原样骑行进
审计记录；网关信号适配器裸串 events 崩、容器 space_id/seq
骑行进 SSE 帧、``__str__`` 冒充事件类型。

本模块只判形状：垃圾读无信号/中性文案，绝不装信号、绝不
把容器 repr 写进审计/前端。kind/合并判定仍归 TS 核心。
"""
from __future__ import annotations

import math as _math
import signal as _signal
from typing import Any, Optional

MAX_REASON = 256
MAX_TYPE = 256
MAX_SPACE = 256
MAX_SEQ = 9007199254740991

__all__ = [
    "bounded_text", "clean_finding", "clean_findings",
    "clean_signal", "clean_signals", "epoch_fact",
    "event_signal_parts", "goal_entries", "judged_timestamp",
    "judged_signal_method", "judged_signal_params",
    "judged_signal_space", "log_entries", "path_list",
    "reason_text", "signal_error_parts", "signum_or_none",
    "timeout_ms",
]


def signum_or_none(raw: Any) -> Optional[int]:
    """真信号号：真 int（非 bool）且在本机信号表内，否则 None。"""
    if isinstance(raw, bool) or not isinstance(raw, int):
        return None
    try:
        valid = {int(sig) for sig in _signal.Signals}
    except Exception:
        valid = set(range(1, 65))
    return int(raw) if int(raw) in valid else None


def reason_text(raw: Any, fallback: str) -> str:
    """真文本原因：单行有界，否则中性 fallback（不回吐垃圾）。"""
    if not isinstance(raw, str):
        return fallback
    text = raw.strip()
    if not text or len(text) > MAX_REASON:
        return fallback
    if any(ord(c) < 32 or ord(c) == 127 for c in text):
        return fallback
    return text


def log_entries(raw: Any) -> list[tuple[str, str]]:
    """日志表判定：只收真文本名/真文本内容的行，垃圾跳过。"""
    if not isinstance(raw, dict):
        return []
    out: list[tuple[str, str]] = []
    for name, text in raw.items():
        if isinstance(name, str) and isinstance(text, str):
            out.append((name, text))
    return out


def event_signal_parts(event: Any) -> Optional[tuple[str, Optional[str], int]]:
    """信号事件三件判定：真文本 type、真文本/None space_id、
    真 int seq；任一垃圾读无信号（None），不骑行进 SSE。"""
    event_type = getattr(event, "type", None)
    space_id = getattr(event, "space_id", None)
    seq = getattr(event, "seq", None)
    if not isinstance(event_type, str):
        return None
    event_type = event_type.strip()
    if not event_type or len(event_type) > MAX_TYPE:
        return None
    if any(ord(c) < 32 or ord(c) == 127 for c in event_type):
        return None
    if space_id is not None:
        if not isinstance(space_id, str):
            return None
        space_id = space_id.strip() or None
        if space_id is not None and len(space_id) > MAX_SPACE:
            return None
    if isinstance(seq, bool) or not isinstance(seq, int):
        return None
    if seq < 0 or seq > MAX_SEQ:
        return None
    return event_type, space_id, int(seq)


# --- signal-check-b: radar stored rows + kill-switch shapes ---

SIGNAL_KINDS = ("price", "inventory", "file", "schedule", "task")
VERDICTS = ("opportunity", "risk", "watch", "error")


def bounded_text(raw: Any, max_len: int = 256) -> Optional[str]:
    if not isinstance(raw, str):
        return None
    text = raw.strip()
    if not text or len(text) > max_len:
        return None
    if any(ord(c) < 32 or ord(c) == 127 for c in text):
        return None
    return text


def _finite_number(raw: Any) -> Optional[float]:
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        return None
    value = float(raw)
    return value if _math.isfinite(value) else None


def epoch_fact(raw: Any) -> Any:
    """Epoch fact for TS judge: finite number, 0.0 absent, else
    neutral "invalid" marker (garbage never rides, TS refuses)."""
    if raw is None or raw == 0:
        return 0.0
    value = _finite_number(raw)
    return value if value is not None else "invalid"


def _series_values(raw: Any) -> list:
    if not isinstance(raw, (list, tuple)):
        return []
    out = []
    for item in raw[:500]:
        value = _finite_number(item)
        if value is None:
            return []
        out.append(value)
    return out


def _interval_rows(raw: Any) -> list:
    if not isinstance(raw, (list, tuple)):
        return []
    out = []
    for row in raw[:200]:
        if not isinstance(row, dict):
            continue
        out.append({
            "label": bounded_text(row.get("label"), 80) or "",
            "start": bounded_text(row.get("start"), 64) or "",
            "end": bounded_text(row.get("end"), 64) or "",
            "_start_ts": epoch_fact(row.get("_start_ts")),
            "_end_ts": epoch_fact(row.get("_end_ts")),
        })
    return out


def clean_signal(raw: Any) -> Optional[dict]:
    """Stored radar signal row judged; garbage row reads None."""
    if not isinstance(raw, dict):
        return None
    kind = bounded_text(raw.get("kind"), 32)
    space_id = bounded_text(raw.get("space_id"))
    if kind not in SIGNAL_KINDS or space_id is None:
        return None
    return {
        "id": bounded_text(raw.get("id"), 128),
        "space_id": space_id,
        "kind": kind,
        "label": bounded_text(raw.get("label"), 80) or "",
        "favorable": raw.get("favorable")
        if raw.get("favorable") in ("up", "down") else "down",
        "values": _series_values(raw.get("values")),
        "intervals": _interval_rows(raw.get("intervals")),
        "file_path": bounded_text(raw.get("file_path"), 1024) or "",
        "fingerprint": bounded_text(raw.get("fingerprint"), 256),
        "created_at": _finite_number(raw.get("created_at")),
    }


def clean_signals(raw: Any) -> list:
    if not isinstance(raw, (list, tuple)):
        return []
    return [s for s in (clean_signal(r) for r in raw) if s is not None]


def clean_finding(raw: Any) -> Optional[dict]:
    if not isinstance(raw, dict):
        return None
    space_id = bounded_text(raw.get("space_id"))
    verdict = bounded_text(raw.get("verdict"), 32)
    if space_id is None or verdict not in VERDICTS:
        return None
    from src.common.log_value import judged_jsonable

    detail = raw.get("detail")
    return {
        "id": bounded_text(raw.get("id"), 128),
        "space_id": space_id,
        "signal_id": bounded_text(raw.get("signal_id"), 128),
        "kind": bounded_text(raw.get("kind"), 32)
        if bounded_text(raw.get("kind"), 32) in SIGNAL_KINDS else None,
        "label": bounded_text(raw.get("label"), 80) or "",
        "verdict": verdict,
        "reason": bounded_text(raw.get("reason"), 512) or "",
        "plan": bounded_text(raw.get("plan"), 512) or "",
        "requires_approval": raw.get("requires_approval") is True,
        "detail": judged_jsonable(detail) if isinstance(detail, dict)
        else {},
        "at": _finite_number(raw.get("at")),
    }


def clean_findings(raw: Any) -> list:
    if not isinstance(raw, (list, tuple)):
        return []
    return [f for f in (clean_finding(r) for r in raw) if f is not None]


def goal_entries(raw: Any) -> list:
    if not isinstance(raw, (list, tuple)):
        return []
    out = []
    for entry in raw[:500]:
        if not isinstance(entry, dict):
            continue
        verdict = bounded_text(entry.get("verdict"), 32)
        goal_id = bounded_text(entry.get("goal_id"), 128)
        if verdict is None or goal_id is None:
            continue
        out.append({
            "verdict": verdict,
            "goal_id": goal_id,
            "space_id": bounded_text(entry.get("space_id"))
            or "global_legacy",
        })
    return out


def path_list(raw: Any) -> list:
    if not isinstance(raw, (list, tuple)):
        return []
    return [p for p in (bounded_text(x, 1024) for x in raw[:500])
            if p is not None]


def timeout_ms(raw: Any, default: int = 200) -> int:
    if isinstance(raw, bool) or not isinstance(raw, int):
        return default
    return min(max(raw, 1), 60000)


def judged_timestamp(raw: Any) -> Optional[float]:
    value = _finite_number(raw)
    return value if value is not None and value > 0 else None


# --- signal-check-c: coalesce contract shapes ---
# Residual face: dual signal-coalesce contract envelope/build/
# unwrap/transport/sidecar echoed container reprs (secrets),
# crashed on unhashable method / bare params / non-mapping
# response or sidecar outcome. Delegates failure_value.

def judged_signal_space(value: Any) -> Optional[str]:
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_signal_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_signal_params(value: Any) -> Optional[dict]:
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def signal_error_parts(error: Any, fallback: str) -> dict:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = fallback
    return parts
