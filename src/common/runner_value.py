"""Runner shape judgement sole authority
(runner-check 20261227,续批 d).

首批判定 envelope/build/unwrap/client/sidecar/judge
的容器/secret 键/垃圾信封形状。续批 d 残留实证：
params 只删 secret 命名键，无辜键下 secret 形值、
bidi 文本、未知额外键照进 IPC，phase/error_source
secret 形照骑，巨 int value 串无界进 TS BigInt；
space secret/bidi 照收；verdict 只查映射，evil dict
钩子、浅拷贝别名、secret 额外键、巨 action 照回，
且 verdict 不与 staged facts 对账——篡改 verdict 可
把不可用读 proceed、失败读成功、clamp 值编造、
raise source secret 回吐，调用方照单全收。unwrap
evil dict get 钩子造 ok，error message secret 形
原样进拒绝，sidecar 异常 message secret 骑行。
现 params 只留已知 typed-fact 键且 exact 类型、
secret/unsafe 拒绝，verdict exact 有界且与 staged
facts 逐项对账，error parts secret 中性化。
判定仍归本模块唯一权威，secret 形委托
``session_value.secret_shaped_text``，TS 核心仍是
判定权威（本模块只对账回填，不重做判定）。
桌面 _runner（shutdown-check）、沙箱执行未重做。
"""
from __future__ import annotations

from src.common.policy_value import UNSAFE_TEXT_CATEGORIES
from src.common.policy_value import KIND_VALUE_KEYS

import re
import unicodedata
from typing import Any, Dict, Optional

__all__ = [
    "judged_runner_method",
    "judged_runner_params",
    "judged_runner_space",
    "runner_error_parts",
    "runner_verdict_or_none",
]

_PHASES = frozenset({
    "timeout_first", "timeout_second", "availability",
    "outcome", "result_form"})
_SOURCES = frozenset({
    "int_probe", "max_probe", "availability_probe",
    "outcome_probe", "result_probe"})
_BOOL_FACTS = frozenset({
    "local", "available", "reason_truthy", "success",
    "error_truthy", "rejected", "raw_truthy"})
_INT_FACT_RE = re.compile(r"-?(0|[1-9][0-9]{0,4095})\Z")
_TOKEN_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.\-]{0,127}\Z")


def _safe_text(value: Any, limit: int = 256) -> Optional[str]:
    if type(value) is not str or not value \
            or len(value) > limit:
        return None
    if any(unicodedata.category(c) in
           UNSAFE_TEXT_CATEGORIES for c in value):
        return None
    from src.common.session_value import secret_shaped_text

    if secret_shaped_text(value):
        return None
    return value


def judged_runner_space(value: Any) -> Optional[str]:
    """Bounded single-token envelope Space; garbage reads None."""
    text = _safe_text(value.strip() if type(value) is str
                      and len(value) <= 320 else value)
    if text is None or any(c.isspace() for c in text):
        return None
    return text


def judged_runner_method(value: Any, methods: Any) -> Optional[str]:
    if type(value) is not str or _safe_text(value, 128) is None:
        return None
    if type(methods) not in (frozenset, set, tuple, list):
        return None
    from src.common.policy_value import exact_str_member
    return value if exact_str_member(value, methods) else None


def judged_runner_params(value: Any) -> Optional[Dict[str, Any]]:
    """Known typed-fact params only, exact types; else None.

    ``None`` reads empty (existing contract). Unknown keys
    drop (secret-named included); a known fact carrying a
    secret/unsafe/garbage shape fails closed whole."""
    if value is None:
        return {}
    if not isinstance(value, dict):
        return None
    try:
        items = list(dict.items(value))
    except Exception:
        return None
    if len(items) > 64:
        return None
    out: Dict[str, Any] = {}
    for key, item in items:
        if type(key) is not str:
            return None
        if key == "phase":
            # Existing contract keeps a bounded safe token
            # (build_request is generic); judge reconciles
            # the real phases, TS refuses unknown neutrally.
            if _safe_text(item, 128) is None \
                    or not _TOKEN_RE.match(item):
                return None
            out[key] = item
        elif key in _BOOL_FACTS:
            if type(item) is not bool:
                return None
            out[key] = item
        elif key == "error_source":
            if type(item) is not str or item not in _SOURCES:
                return None
            out[key] = item
        elif key == "parse_outcome":
            if item not in ("parsed", "fallback"):
                return None
            out[key] = item
        elif key == "value":
            if type(item) is not dict \
                    or set(dict.keys(item)) != KIND_VALUE_KEYS \
                    or dict.get(item, "kind") != "int" \
                    or type(dict.get(item, "value")) is not str \
                    or not _INT_FACT_RE.match(
                        dict.get(item, "value")):
                return None
            out[key] = {"kind": "int",
                        "value": dict.get(item, "value")}
        elif key in ("space_id", "code_runner_space_id"):
            space = judged_runner_space(item)
            if space is None:
                return None
            out[key] = space
        # Unknown keys drop: no extra material crosses IPC.
    return out


def runner_error_parts(error: Any) -> Dict[str, Any]:
    """Judged error parts; secret/unsafe reads neutral."""
    from src.common.failure_value import failure_error_parts

    parts = failure_error_parts(error)
    name = _safe_text(parts.get("name"), 128)
    message = _safe_text(parts.get("message"), 512)
    reason = _safe_text(parts.get("reason"), 128) \
        if parts.get("reason") else None
    return {
        "name": name or "Error",
        "message": message or "code runner core refused",
        "reason": reason,
        "params": judged_runner_params(parts.get("params"))
        or {},
    }


def _expected_verdict(params: Dict[str, Any]
                      ) -> Optional[Dict[str, Any]]:
    phase = params.get("phase")
    if phase not in _PHASES:
        return None
    source = params.get("error_source")
    if source is not None:
        return {"action": "raise", "source": source}
    if phase in ("timeout_first", "timeout_second"):
        if params.get("local") is True:
            return {"action": "local"}
        fact = params.get("value")
        if type(fact) is not dict:
            return None
        number = int(fact["value"])
        return {"action": "clamped",
                "value": str(number if number > 1 else 1)}
    if phase == "availability":
        if params.get("available") is True:
            return {"action": "proceed"}
        return {"action": "unavailable_reason"
                if params.get("reason_truthy") is True
                else "unavailable_default"}
    if phase == "outcome":
        if params.get("success") is True:
            return {"action": "proceed"}
        return {
            "action": "rejected"
            if params.get("rejected") is True else "failed",
            "msg_form": "error"
            if params.get("error_truthy") is True
            else "status_value"}
    # result_form
    if params.get("raw_truthy") is not True:
        return {"action": "raw"}
    return {"action": "parsed"
            if params.get("parse_outcome") == "parsed"
            else "fallback_raw"}


def runner_verdict_or_none(
        value: Any,
        params: Any = None) -> Optional[Dict[str, Any]]:
    """Exact bounded verdict reconciled with staged facts.

    Without params only the exact bounded shape is judged
    (legacy callers); judge() always passes its facts, so
    a fabricated action/value/source reads None."""
    if type(value) is not dict or len(value) > 8:
        return None
    out: Dict[str, Any] = {}
    for key, item in dict.items(value):
        if type(key) is not str or _safe_text(key, 64) is None:
            return None
        if type(item) is str:
            if _safe_text(item, 8192) is None:
                return None
            out[key] = item
        elif type(item) is bool or item is None:
            out[key] = item
        else:
            return None
    if params is not None:
        judged = judged_runner_params(params)
        if judged is None:
            return None
        expected = _expected_verdict(judged)
        if expected is None or out != expected:
            return None
    return out
