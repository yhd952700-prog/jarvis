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
import unicodedata as _unicodedata
from typing import Any, Optional
from src.common.distill_value import secret_shaped
from src.common.policy_value import JOINER_CHARS
from src.common.failure_value import failure_space_or_none as _failure_space_or_none
from src.common.failure_value import failure_method_or_none as _failure_method_or_none
from src.common.failure_value import failure_params_judged as _failure_params_judged
from src.common.failure_value import fallback_error_parts as _fallback_error_parts
judged_signal_space = _failure_space_or_none
judged_signal_method = _failure_method_or_none
judged_signal_params = _failure_params_judged
signal_error_parts = _fallback_error_parts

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


# --- signal-check-d: residual new shapes ---
# Probe-proven: giant int crashed float conversion, evil subclass
# hooks faked kind/epoch and crashed dict/event faces, split and
# encoded secrets rode label/plan/detail/file_path/path/goal,
# bidi/PUA text rode, space second spellings posed beside the
# bare id, log table unbounded, duplicate ids triple-counted,
# future timestamps and -0.0 rode, shadow vocabulary read as
# garbage. Secret judgement delegates to distill secret_shaped,
# identity shape/edge to principal_names, shadow fold likewise;
# no local copies.

MAX_EPOCH = 4102444800.0  # 2100-01-01
_SCAN_CAP = 100000


def _unsafe_text(text: str) -> bool:
    for ch in text:
        category = _unicodedata.category(ch)
        if category in ("Cc", "Cs", "Zl", "Zp", "Co", "Cn"):
            return True
        if category == "Cf" and ch not in JOINER_CHARS:
            return True
        if 0xFDD0 <= ord(ch) <= 0xFDEF or (ord(ch) & 0xFFFE) == 0xFFFE:
            return True
    return False


_secret = secret_shaped  # sole authority (ci-other-cluster-a18)


def _clean_text(raw: Any, max_len: int) -> Optional[str]:
    """Exact bounded single-line text; secret/invisible reads None.

    Only ordinary space/tab padding trims; shadow-whitespace
    padding is a second spelling, never laundered into the bare
    text."""
    if type(raw) is not str or type(max_len) is not int \
            or len(raw) > max_len + 64:
        return None
    text = raw.strip(" \t")
    if not text or len(text) > max_len:
        return None
    if text != text.strip() or _unsafe_text(text) or _secret(text):
        return None
    return text


def _vocabulary(raw: Any, words: Any) -> Optional[str]:
    """Enum word; a shadow spelling is the true word, garbage None."""
    if type(raw) is not str or len(raw) > 64:
        return None
    text = raw.strip(" \t")
    if text in words:
        return text
    from src.common.principal_names import (
        shadow_fold_text, strip_shadow_glyphs)

    folded = shadow_fold_text(strip_shadow_glyphs(text)).strip()
    return folded if folded in words else None


def _space_id(raw: Any) -> Optional[str]:
    """Space identity; second spellings refused, bare/global_legacy
    and cafe-star names keep."""
    text = _clean_text(raw, MAX_SPACE)
    if text is None:
        return None
    from src.common.principal_names import (
        identity_edge_refused, identity_shape_refused,
        shadow_fold_text)

    squashed = "".join(shadow_fold_text(text).split())
    if squashed.startswith(("human:", "agent:", "role:")):
        return None
    if identity_shape_refused(text) or identity_edge_refused(text):
        return None
    if any(ch in text for ch in ";|<>?#"):
        return None
    return text


def _identity(raw: Any, max_len: int = 128) -> Optional[str]:
    text = _clean_text(raw, max_len)
    if text is None:
        return None
    from src.common.principal_names import (
        identity_edge_refused, identity_shape_refused)

    if identity_shape_refused(text) or identity_edge_refused(text):
        return None
    if any(ch in text for ch in ";|<>?#"):
        return None
    return text


def _row(raw: Any, fields: Any) -> Optional[dict]:
    """Exact-dict row; a shadow spelling of a known field beside
    the exact field refuses the whole row (two identities)."""
    if type(raw) is not dict:
        return None
    from src.common.catalog_value import shadow_known_key

    out = {}
    for key, value in dict.items(raw):
        if type(key) is not str:
            return None
        if key not in fields and shadow_known_key(key, fields):
            return None
        out[key] = value
    return out


def _clean_detail(raw: Any, depth: int = 0) -> Any:
    """Judged detail copy: secret strings/keys dropped, shadow
    duplicate keys first-wins, exact shapes only."""
    if depth > 8:
        return None
    if type(raw) is dict:
        from src.common.catalog_value import squashed_key

        out = {}
        seen = set()
        for key, value in list(dict.items(raw))[:256]:
            if type(key) is not str or _unsafe_text(key) \
                    or _secret(key):
                continue
            squashed = squashed_key(key)
            if squashed in seen:
                continue
            cleaned = _clean_detail(value, depth + 1)
            if cleaned is None and value is not None:
                continue
            seen.add(squashed)
            out[key] = cleaned
        return out
    if type(raw) in (list, tuple):
        out = []
        for item in list(raw)[:256]:
            cleaned = _clean_detail(item, depth + 1)
            if cleaned is None and item is not None:
                continue
            out.append(cleaned)
        return out
    if type(raw) is str:
        return raw if len(raw) <= 4096 and not _unsafe_text(raw) \
            and not _secret(raw) else None
    if type(raw) is bool or raw is None:
        return raw
    if type(raw) in (int, float):
        value = _finite_number(raw)
        return value
    return None


def signum_or_none(raw: Any) -> Optional[int]:
    """真信号号：真 int（非 bool）且在本机信号表内，否则 None。"""
    # ci-orphan-cluster49: the canonical caller passes
    # signal.SIGUSR1, a Signals IntEnum member, which the
    # exact-int judgement refused -- physical pause never
    # installed (CI 52942131630). Accept the enum itself;
    # evil int subclasses still read None.
    if type(raw) is _signal.Signals:
        raw = int.__int__(raw)
    if type(raw) is not int:
        return None
    try:
        valid = {int(sig) for sig in _signal.Signals}
    except Exception:
        valid = set(range(1, 65))
    return raw if raw in valid else None


def reason_text(raw: Any, fallback: str) -> str:
    """真文本原因：单行有界，否则中性 fallback（不回吐垃圾）。"""
    text = _clean_text(raw, MAX_REASON)
    return text if text is not None else fallback


def log_entries(raw: Any) -> list[tuple[str, str]]:
    """日志表判定：只收真文本名/真文本内容的行，垃圾跳过。"""
    if type(raw) is not dict:
        return []
    out: list[tuple[str, str]] = []
    for name, text in list(dict.items(raw))[:_SCAN_CAP]:
        if len(out) >= 1000:
            break
        clean_name = _clean_text(name, 256)
        if clean_name is None or type(text) is not str \
                or len(text) > 2_000_000 or _secret(text):
            continue
        out.append((clean_name, text))
    return out


def event_signal_parts(event: Any) -> Optional[tuple[str, Optional[str], int]]:
    """信号事件三件判定：真文本 type、真文本/None space_id、
    真 int seq；任一垃圾读无信号（None），不骑行进 SSE。"""
    try:
        event_type = getattr(event, "type", None)
        space_raw = getattr(event, "space_id", None)
        seq = getattr(event, "seq", None)
    except Exception:
        return None
    event_type = _identity(event_type, MAX_TYPE)
    if event_type is None:
        return None
    space_id = None
    if space_raw is not None:
        space_id = _space_id(space_raw)
        if space_id is None:
            return None
    if type(seq) is not int or seq < 0 or seq > MAX_SEQ:
        return None
    return event_type, space_id, seq


# --- signal-check-b: radar stored rows + kill-switch shapes ---

SIGNAL_KINDS = ("price", "inventory", "file", "schedule", "task")
VERDICTS = ("opportunity", "risk", "watch", "error")


def bounded_text(raw: Any, max_len: int = 256) -> Optional[str]:
    return _clean_text(raw, max_len)


def _finite_number(raw: Any) -> Optional[float]:
    # Bound before converting: a giant int crashed float()
    # instead of reading invalid; evil subclasses never judge.
    if type(raw) is int:
        if not -9_000_000_000_000_000 <= raw <= 9_000_000_000_000_000:
            return None
        return float(raw) + 0.0
    if type(raw) is not float or not _math.isfinite(raw) \
            or abs(raw) > 9e15:
        return None
    return raw + 0.0  # -0.0 reads 0.0


def epoch_fact(raw: Any) -> Any:
    """Epoch fact for TS judge: finite number, 0.0 absent, else
    neutral "invalid" marker (garbage never rides, TS refuses)."""
    if raw is None or (type(raw) in (int, float) and raw == 0):
        return 0.0
    value = _finite_number(raw)
    if value is None or value < 0 or value > MAX_EPOCH:
        return "invalid"
    return value


def _series_values(raw: Any) -> list:
    if type(raw) not in (list, tuple):
        return []
    out = []
    for item in list(raw)[:500]:
        value = _finite_number(item)
        if value is None:
            return []
        out.append(value)
    return out


def _interval_rows(raw: Any) -> list:
    if type(raw) not in (list, tuple):
        return []
    out = []
    for row in list(raw)[:_SCAN_CAP]:
        if len(out) >= 200:
            break
        if type(row) is not dict:
            continue
        out.append({
            "label": bounded_text(row.get("label"), 80) or "",
            "start": bounded_text(row.get("start"), 64) or "",
            "end": bounded_text(row.get("end"), 64) or "",
            "_start_ts": epoch_fact(row.get("_start_ts")),
            "_end_ts": epoch_fact(row.get("_end_ts")),
        })
    return out


_SIGNAL_FIELDS = (
    "id", "space_id", "kind", "label", "favorable", "values",
    "intervals", "file_path", "fingerprint", "created_at")
_FINDING_FIELDS = (
    "id", "space_id", "signal_id", "kind", "label", "verdict",
    "reason", "plan", "requires_approval", "detail", "at")


def clean_signal(raw: Any) -> Optional[dict]:
    """Stored radar signal row judged; garbage row reads None."""
    row = _row(raw, _SIGNAL_FIELDS)
    if row is None:
        return None
    kind = _vocabulary(row.get("kind"), SIGNAL_KINDS)
    space_id = _space_id(row.get("space_id"))
    if kind is None or space_id is None:
        return None
    return {
        "id": _identity(row.get("id")),
        "space_id": space_id,
        "kind": kind,
        "label": bounded_text(row.get("label"), 80) or "",
        "favorable": _vocabulary(row.get("favorable"), ("up", "down"))
        or "down",
        "values": _series_values(row.get("values")),
        "intervals": _interval_rows(row.get("intervals")),
        "file_path": bounded_text(row.get("file_path"), 1024) or "",
        "fingerprint": _identity(row.get("fingerprint"), 256),
        "created_at": judged_timestamp(row.get("created_at")),
    }


def _clean_rows(raw: Any, cleaner: Any) -> list:
    """Bounded scan collecting judged rows to the cap; garbage
    prefixes never hide true rows, one id counts once."""
    if type(raw) not in (list, tuple):
        return []
    out = []
    seen = set()
    for item in list(raw)[:_SCAN_CAP]:
        if len(out) >= 10000:
            break
        row = cleaner(item)
        if row is None:
            continue
        row_id = row.get("id")
        if row_id is not None:
            if row_id in seen:
                continue
            seen.add(row_id)
        out.append(row)
    return out


def clean_signals(raw: Any) -> list:
    return _clean_rows(raw, clean_signal)


def clean_finding(raw: Any) -> Optional[dict]:
    row = _row(raw, _FINDING_FIELDS)
    if row is None:
        return None
    space_id = _space_id(row.get("space_id"))
    verdict = _vocabulary(row.get("verdict"), VERDICTS)
    if space_id is None or verdict is None:
        return None
    detail = row.get("detail")
    return {
        "id": _identity(row.get("id")),
        "space_id": space_id,
        "signal_id": _identity(row.get("signal_id")),
        "kind": _vocabulary(row.get("kind"), SIGNAL_KINDS),
        "label": bounded_text(row.get("label"), 80) or "",
        "verdict": verdict,
        "reason": bounded_text(row.get("reason"), 512) or "",
        "plan": bounded_text(row.get("plan"), 512) or "",
        "requires_approval": row.get("requires_approval") is True,
        "detail": _clean_detail(detail) if type(detail) is dict
        else {},
        "at": judged_timestamp(row.get("at")),
    }


def clean_findings(raw: Any) -> list:
    return _clean_rows(raw, clean_finding)


def goal_entries(raw: Any) -> list:
    if type(raw) not in (list, tuple):
        return []
    out = []
    for entry in list(raw)[:_SCAN_CAP]:
        if len(out) >= 500:
            break
        row = _row(entry, ("verdict", "goal_id", "space_id"))
        if row is None:
            continue
        verdict = _vocabulary(row.get("verdict"),
                              ("overdue", "stalled")) \
            or bounded_text(row.get("verdict"), 32)
        goal_id = _identity(row.get("goal_id"))
        if verdict is None or goal_id is None:
            continue
        out.append({
            "verdict": verdict,
            "goal_id": goal_id,
            "space_id": _space_id(row.get("space_id"))
            or "global_legacy",
        })
    return out


def path_list(raw: Any) -> list:
    if type(raw) not in (list, tuple):
        return []
    out = []
    seen = set()
    for item in list(raw)[:_SCAN_CAP]:
        if len(out) >= 500:
            break
        path = bounded_text(item, 1024)
        if path is None or path in seen:
            continue
        seen.add(path)
        out.append(path)
    return out


def timeout_ms(raw: Any, default: int = 200) -> int:
    if type(raw) is not int:
        return default
    return min(max(raw, 1), 60000)


def judged_timestamp(raw: Any) -> Optional[float]:
    value = _finite_number(raw)
    if value is None or value <= 0 or value > MAX_EPOCH:
        return None
    return value


# --- signal-check-c: coalesce contract shapes ---
# Residual face: dual signal-coalesce contract envelope/build/
# unwrap/transport/sidecar echoed container reprs (secrets),
# crashed on unhashable method / bare params / non-mapping
# response or sidecar outcome. Delegates failure_value.
