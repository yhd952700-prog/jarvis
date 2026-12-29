"""错误码形状判定唯一权威（errorcode-check 2026-12-27）。

根级 error_types（JarvisError/Provider*/classify_error）共用
本判定：message 只认有界文本并脱敏、code 委托
registry_value.error_code_or_none、status 委托
http_status_or_none、provider/backend/config_key 只认有界单行
标签、severity 只认四档、retry_after 只认有限正数、attempts
只认真 int。垃圾 fail-closed 读中性兜底，容器 repr（含
secret）永不进异常文本，异常属性/文本读取本身永不崩。
CodedError（error-check）、ErrorDefinition/registry 本体
（definition-check）已判定面不重做。

errorcode-check-b 2026-12-28 残留新形状：标注/空格 token
文本（my pin is …/teacher account:alice）与 bidi/填充符照骑
message、包裹/leet/命名空间 severity 与 upstream_kind 读
幻影降级/误分类、evil str 子类 strip 崩/伪造、巨 int
retry_after float 溢出崩、classify 短语子串+否定误报
（not a rate limit/connectionless）。判定委托 mascot 标注/
空格 token、retention shadow_word、definition 命名空间尾、
executor intent_mentions，不另立副本。
"""
from __future__ import annotations

import math
from typing import Any, Optional

from src.common.redaction import EMAIL_PLACEHOLDER, REDACTED, redact_text
from src.common.registry_value import (
    _FILLERS, _invisible, error_code_or_none, http_status_or_none,
    registry_name_or_none)

__all__ = [
    "attempts_count", "config_key_or_none", "error_code",
    "error_kind", "error_label", "error_phrase_kind", "exc_phrase_kind",
    "error_severity", "error_status", "error_text",
    "exc_attr", "retry_after_seconds", "safe_exc_text",
]

_MAX_TEXT = 2000
_SEVERITIES = ("low", "medium", "high", "critical")
_KINDS = (
    "rate_limited", "quota_exhausted", "invalid_key", "key_revoked",
    "model_not_found", "incomplete_stream",
)


def _vocab(value: Any, candidates) -> Optional[str]:
    """Shadow/namespace spelling of a known word reads the word.

    Wrapped/leet/namespace spellings (【high】/h1gh/severity:high,
    【rate_limited】/rate_1imited/kind:rate_limited) read phantom
    beside the exact spelling; judgement delegates to the
    retention shadow-word and definition namespace-tail
    authorities (definition-check-b/c parity). Exact str only:
    an evil str subclass strip() crashed or fabricated severity.
    """
    if type(value) is not str or len(value) > 512:
        return None
    text = value.strip()
    if not text:
        return None
    from src.common.definition_value import _namespace_tail
    from src.common.retention_value import shadow_word
    tail = _namespace_tail(text)
    forms = [text] if tail is None else [text, tail]
    shadows = set()
    for form in forms:
        shadows.add(shadow_word(form))
        # 1 is l/i ambiguous (h1gh vs rate_1imited).
        shadows.add(shadow_word(form.replace("1", "i")))
    shadows.discard("")
    for candidate in candidates:
        if text.casefold() == candidate or \
                shadow_word(candidate) in shadows:
            return candidate
    return None


def error_text(value: Any, fallback: str) -> str:
    if type(value) is not str or not value.strip():
        return fallback
    text = value[:_MAX_TEXT]
    if any(_invisible(c, body=True) or c in _FILLERS for c in text):
        return fallback
    redacted = redact_text(text)
    if not redacted.strip():
        return fallback
    # Labelled/space-token text rode the message verbatim
    # (errorcode-check-b) while definition/report faces already
    # dropped it. Judge the redacted copy with redaction
    # placeholders neutralised, so a masked email/secret in a
    # sentence keeps its diagnostic shape and only unmasked
    # labelled PII / second identities fall back.
    judged = redacted.replace(REDACTED, "x") \
        .replace(EMAIL_PLACEHOLDER, "x") \
        .replace("***PRIVATE-KEY-REDACTED***", "x")
    from src.common.mascot_value import (
        _labelled_bad_text, _space_token_identity_refused)
    if _labelled_bad_text(judged) \
            or _space_token_identity_refused(judged):
        return fallback
    return redacted


def error_label(value: Any, fallback: str) -> str:
    judged = registry_name_or_none(value)
    return judged if judged is not None else fallback


def config_key_or_none(value: Any) -> Optional[str]:
    if value is None:
        return None
    return registry_name_or_none(value)


def error_code(value: Any, fallback: str) -> str:
    judged = error_code_or_none(value)
    return judged if judged is not None else fallback


def error_severity(value: Any) -> str:
    judged = _vocab(value, _SEVERITIES)
    return judged if judged is not None else "medium"


def error_kind(value: Any) -> Optional[str]:
    """Canonical upstream_kind, ``unknown`` for other exact text.

    Shadow spellings read the true kind; a present-but-unknown
    kind keeps the generic API-error path, garbage/container/
    evil-subclass kinds read absent (phrase/status path).
    """
    if type(value) is not str or not value.strip() \
            or len(value) > 512:
        return None
    judged = _vocab(value, _KINDS)
    return judged if judged is not None else "unknown"


def error_phrase_kind(text: Any) -> Optional[str]:
    """Classify phrase category only, never the text itself.

    Substring matching read ``connectionless`` as connection
    and ``not a rate limit`` as rate-limited; whole-word
    negation-aware judgement delegates to executor
    intent_mentions. The caller passes bounded redacted text,
    so a labelled secret phrase still classifies while the
    outward message falls back.
    """
    if type(text) is not str or not text:
        return None
    from src.common.executor_value import intent_mentions
    lowered = text.lower()
    if intent_mentions(lowered, ("connection",)):
        return "connection"
    if intent_mentions(lowered, ("rate limit", "too many requests")):
        return "rate_limited"
    if intent_mentions(
            lowered, ("invalid api key", "invalid key", "unauthorized")):
        return "invalid_key"
    if intent_mentions(lowered, ("model not found", "does not exist")):
        return "model_not_found"
    return None


def exc_phrase_kind(exc: Any) -> Optional[str]:
    """Phrase category of an exception; evil __str__ reads None."""
    try:
        text = str(exc)
    except Exception:
        return None
    if type(text) is not str:
        return None
    return error_phrase_kind(redact_text(text[:_MAX_TEXT]))


def error_status(value: Any) -> Optional[int]:
    return http_status_or_none(value)


def retry_after_seconds(value: Any) -> Optional[float]:
    if type(value) is int:
        # Giant ints overflowed float() and crashed construction.
        return value if 0 < value <= 86400 else None
    if type(value) is not float or not math.isfinite(value) \
            or value <= 0 or value > 86400:
        return None
    return value


def attempts_count(value: Any) -> int:
    if type(value) is not int:
        return 1
    return value if 1 <= value <= 1000 else 1


def exc_attr(exc: Any, name: str) -> Any:
    """Read an exception attribute; evil properties read None."""
    try:
        return getattr(exc, name, None)
    except Exception:
        return None


def safe_exc_text(exc: Any) -> str:
    """Bounded redacted exception text; evil __str__ reads empty."""
    try:
        text = str(exc)
    except Exception:
        return ""
    return error_text(text, "")
