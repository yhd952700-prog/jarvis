"""错误形状判定唯一权威（error-check 2026-12-27）。

CodedError 三件套、safe_error_message 入参、账号 deny /
structured_error_body 共用本判定：status 只认真 int 100..599
（委托 registry_value.http_status_or_none）、code 只认有界单
token（委托 registry_value.error_code_or_none）、message 只认
有界单行文本、extra 只留有界 JSON 标量/嵌套（委托
log_value.judged_jsonable，secret 键名丢弃）。垃圾一律
fail-closed 读中性兜底（500 / internal_error / 服务内部错误），
容器 repr（含 secret）永不进 detail/HTTP 体，错误路径本身
永不崩。ErrorCodeRegistry（registry-check）、错误消息模板
（template-check）、technical_detail（show-check）已判定面
不重做。
"""
from __future__ import annotations

from typing import Any, Dict, Tuple

from src.common.log_value import judged_jsonable
from src.common.registry_value import error_code_or_none, http_status_or_none

FALLBACK_STATUS = 500
FALLBACK_CODE = "internal_error"
FALLBACK_MESSAGE = "服务内部错误"
_MAX_MESSAGE_CHARS = 2000
_MAX_EXTRA_KEYS = 16
_MAX_EXTRA_STRING = 500

__all__ = [
    "FALLBACK_CODE", "FALLBACK_MESSAGE", "FALLBACK_STATUS",
    "judged_error_detail", "judged_error_extra",
    "judged_error_message", "judged_error_triple",
]


def judged_error_message(value: Any) -> str:
    if not isinstance(value, str) or not value.strip() \
            or len(value) > _MAX_MESSAGE_CHARS \
            or any(ord(c) < 0x20 or ord(c) == 0x7F for c in value):
        return FALLBACK_MESSAGE
    return value


def _extra_value_ok(value: Any) -> bool:
    if isinstance(value, str):
        return len(value) <= _MAX_EXTRA_STRING
    if isinstance(value, list):
        return len(value) <= 64 and all(_extra_value_ok(v) for v in value)
    if isinstance(value, dict):
        return len(value) <= _MAX_EXTRA_KEYS and all(
            _extra_value_ok(v) for v in value.values())
    return True


def judged_error_extra(extra: Any) -> Dict[str, Any]:
    """extra 清洗：非 dict 读空；secret 键/垃圾值/超长串丢弃。"""
    if not isinstance(extra, dict):
        return {}
    cleaned = judged_jsonable(extra)
    if not isinstance(cleaned, dict):
        return {}
    out: Dict[str, Any] = {}
    for key, value in list(cleaned.items())[:_MAX_EXTRA_KEYS]:
        if value is None or value == {} or value == [] \
                or not _extra_value_ok(value):
            continue
        out[key] = value
    return out


def judged_error_triple(status_code: Any, code: Any,
                        message: Any) -> Tuple[int, str, str]:
    status = http_status_or_none(status_code)
    judged_code = error_code_or_none(code)
    return (
        status if status is not None else FALLBACK_STATUS,
        judged_code if judged_code is not None else FALLBACK_CODE,
        judged_error_message(message),
    )


def judged_error_detail(detail: Any) -> Dict[str, Any]:
    """结构化 detail dict 清洗：code/message 判定，余键按 extra。"""
    if not isinstance(detail, dict):
        return {"code": FALLBACK_CODE, "message": FALLBACK_MESSAGE}
    rest = {k: v for k, v in detail.items()
            if k not in ("code", "message", "detail")}
    body: Dict[str, Any] = {
        "code": error_code_or_none(detail.get("code")) or FALLBACK_CODE,
        "message": judged_error_message(detail.get("message")),
    }
    body.update(judged_error_extra(rest))
    return body
