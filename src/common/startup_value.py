"""启动形状判定唯一权威（startup-check 2026-12-26）。

桌面启动门 / 网关启动 profile / /v1/startup 共用：文本、计数、秒数、
旗标、错误行、插件状态、阶段 extra、公开载荷清洗。垃圾一律读
None/0/False/空，绝不 repr 骑行、假值串读真、容器崩面。
"""
from __future__ import annotations

import math
import re
from typing import Any, Callable
from src.common.policy_value import true_bool

_MAX_TEXT = 500
_MAX_ROWS = 50
_MAX_COUNT = 1_000_000
_SENSITIVE = {
    "approval_id", "token", "access_token", "refresh_token", "password",
    "secret", "api_key", "authorization", "cookie", "key_fp",
    "csrf_token", "jwt", "session", "session_id", "private_key",
    "client_secret", "bearer",
}
_MAX_SCAN = 100_000
_MAX_INT = 1_000_000_000_000
_INVISIBLE = re.compile(
    "[\x00-\x1f\x7f-\x9f\u200b-\u200f\u202a-\u202e\u2060-\u2069"
    "\ufe00-\ufe0f\ufeff\ue000-\uf8ff]")
_RESERVED_STAGE = {"name", "elapsed_ms", "delta_ms"}
_PLUGIN_STATUSES = {
    "idle", "disabled", "pending", "running", "done", "failed",
    "stopped", "unknown",
}


def _squashed(key: Any) -> str:
    """Known-key shadow spelling, delegated to catalog authority."""
    if type(key) is not str:
        return ""
    from src.common.catalog_value import squashed_key
    return squashed_key(key)


_SENSITIVE_SQUASHED = frozenset(
    "".join(ch for ch in name if ch.isalnum()) for name in _SENSITIVE)
_RESERVED_SQUASHED = frozenset(
    "".join(ch for ch in name if ch.isalnum()) for name in _RESERVED_STAGE)


def _sensitive_key(key: Any) -> bool:
    return _squashed(key) in _SENSITIVE_SQUASHED


def clean_text(value: Any, *, max_len: int = _MAX_TEXT) -> str | None:
    # Exact str only: evil subclasses never ride; invisible/bidi/PUA
    # dressing is refused, never stripped into a second identity;
    # plain/split/encoded secret text is refused (distill authority).
    if type(max_len) is not int:
        return None
    if type(value) is not str or _INVISIBLE.search(value):
        return None
    text = value.strip()
    if not text:
        return None
    text = text[:max_len]
    from src.common.distill_value import secret_shaped
    if secret_shaped(text):
        return None
    return text


def text_or(value: Any, fallback: str = "") -> str:
    return clean_text(value) or fallback


def count_or_zero(value: Any) -> int:
    if type(value) is int:
        return min(value, _MAX_COUNT) if value > 0 else 0
    if type(value) is float and math.isfinite(value) \
            and 0 < value <= _MAX_COUNT and value == int(value):
        return int(value)
    if type(value) is float and math.isfinite(value) and value > _MAX_COUNT:
        return _MAX_COUNT
    return 0


def _bounded_number(value: Any, cap: float) -> float | None:
    """Exact finite number bounded before float() (giant int safe)."""
    if type(cap) not in (int, float) \
            or (type(cap) is float and not math.isfinite(cap)):
        return None
    if type(value) is int:
        if value < 0:
            return None
        return float(min(value, int(cap)))
    if type(value) is float and math.isfinite(value) and value >= 0:
        return min(value, cap) + 0.0
    return None


def seconds_or(value: Any, default: float = 0.0) -> float:
    number = _bounded_number(value, 86400.0)
    return default if number is None else number


def millis_or_zero(value: Any) -> float:
    number = _bounded_number(value, 86_400_000.0)
    return 0.0 if number is None else number


flag_true = true_bool  # sole authority (ci-other-cluster-a18)


def clean_errors(value: Any) -> list[dict[str, str]]:
    if type(value) is not list:
        return []
    rows: list[dict[str, str]] = []
    for item in value[:_MAX_SCAN]:
        if len(rows) >= _MAX_ROWS:
            break
        if type(item) is not dict:
            continue
        step = clean_text(item.get("step")) or "未知步骤"
        error = clean_text(item.get("error")) or ""
        rows.append({"step": step, "error": error})
    return rows


def _clean_failures(value: Any, id_key: str) -> list[dict[str, str]]:
    if type(value) is not list:
        return []
    rows: list[dict[str, str]] = []
    for item in value[:_MAX_SCAN]:
        if len(rows) >= _MAX_ROWS:
            break
        if type(item) is not dict:
            continue
        rows.append({
            id_key: clean_text(item.get(id_key)) or "",
            "error": clean_text(item.get("error")) or "",
        })
    return rows


def clean_plugins(value: Any) -> dict[str, Any]:
    """插件激活状态清洗：计数只认真数，失败行只留 id+原因文本。"""
    if type(value) is not dict or not value:
        return {}
    status = clean_text(value.get("status")) or ""
    if status not in _PLUGIN_STATUSES:
        status = "unknown" if status else ""
    discover_raw = value.get("discover")
    discover: dict[str, Any] = {}
    if type(discover_raw) is dict:
        failures = []
        raw_failures = discover_raw.get("failures")
        if type(raw_failures) is list:
            for item in raw_failures[:_MAX_SCAN]:
                if len(failures) >= _MAX_ROWS:
                    break
                if type(item) is not dict:
                    continue
                failures.append({
                    "plugin": clean_text(item.get("plugin")) or "未知插件",
                    "stage": clean_text(item.get("stage")) or "",
                    "error": clean_text(item.get("error")) or "",
                })
        discover = {
            "discovered": count_or_zero(discover_raw.get("discovered")),
            "skipped": count_or_zero(discover_raw.get("skipped")),
            "failed": count_or_zero(discover_raw.get("failed")),
            "failures": failures,
        }
    cleaned: dict[str, Any] = {}
    if "status" in value:
        cleaned["status"] = status
    for key in ("total", "activated", "failed", "pending"):
        if key in value:
            cleaned[key] = count_or_zero(value.get(key))
    if "failures" in value:
        cleaned["failures"] = _clean_failures(value.get("failures"),
                                              "plugin_id")
    for key in ("started_at", "finished_at"):
        if key in value:
            cleaned[key] = clean_text(value.get(key))
    if discover:
        # Counts reconcile upward: a tampered small total beside
        # larger judged parts never fabricates a smaller fleet.
        discover["failed"] = max(discover["failed"],
                                 len(discover["failures"]))
        discover["discovered"] = max(
            discover["discovered"],
            discover["skipped"] + discover["failed"])
        cleaned["discover"] = discover
    if "failures" in cleaned:
        cleaned["failed"] = max(cleaned.get("failed", 0),
                                len(cleaned["failures"]))
    parts = sum(cleaned.get(key, 0)
                for key in ("activated", "failed", "pending"))
    if "total" in cleaned:
        cleaned["total"] = max(cleaned["total"], parts)
    return cleaned


def clean_stage_extra(extra: dict[str, Any]) -> dict[str, Any]:
    """阶段 extra 只留标量非敏感键，保留键不可覆盖阶段本体。

    Shadow spellings of sensitive/reserved keys (apiKey, fullwidth
    TOKEN, padded token, fullwidth elapsed_ms) are the same key and
    never ride beside the exact one; garbage entries never consume
    the judged-entry cap; giant ints and secret text are refused.
    """
    if type(extra) is not dict:
        return {}
    cleaned: dict[str, Any] = {}
    seen: set[str] = set()
    for key, value in list(extra.items())[:_MAX_SCAN]:
        if len(cleaned) >= 20:
            break
        if type(key) is not str or _INVISIBLE.search(key) \
                or _squashed(key) in _RESERVED_SQUASHED \
                or _sensitive_key(key):
            continue
        squashed = _squashed(key)
        if squashed and squashed in seen:
            continue
        judged: Any = None
        keep = True
        if type(value) is bool or value is None:
            judged = value
        elif type(value) is int and abs(value) <= _MAX_INT:
            judged = value
        elif type(value) is float and math.isfinite(value):
            judged = value + 0.0
        elif type(value) is str:
            judged = clean_text(value)
            keep = judged is not None
        else:
            keep = False
        if keep:
            cleaned[key] = judged
            if squashed:
                seen.add(squashed)
    return cleaned


def sanitize_payload(value: Any, redact: Callable[[str], str],
                     _seen: set[int] | None = None,
                     _depth: int = 0) -> Any:
    """公开启动载荷清洗：脱敏文本、剔敏感键、循环/深嵌套截断。

    Shadow sensitive keys never ride; sensitive/garbage entries
    never consume the judged-entry cap; giant ints, secret text
    and evil subclasses are refused; -0.0 reads canonical 0.0.
    """
    if type(value) is str:
        if _INVISIBLE.search(value):
            return ""
        from src.common.distill_value import secret_shaped
        if secret_shaped(value):
            return ""
        try:
            redacted = redact(value)
        except Exception:
            return ""
        return redacted if type(redacted) is str else ""
    if type(value) is bool or value is None:
        return value
    if type(value) is int:
        return value if abs(value) <= _MAX_INT else None
    if type(value) is float:
        return value + 0.0 if math.isfinite(value) else None
    if _depth > 8:
        return None
    seen = _seen if _seen is not None else set()
    if type(value) in (list, tuple):
        if id(value) in seen:
            return []
        seen.add(id(value))
        try:
            return [sanitize_payload(item, redact, seen, _depth + 1)
                    for item in list(value)[:200]]
        finally:
            seen.discard(id(value))
    if type(value) is dict:
        if id(value) in seen:
            return {}
        seen.add(id(value))
        try:
            result: dict[str, Any] = {}
            seen_keys: set[str] = set()
            for key, item in list(value.items())[:_MAX_SCAN]:
                if len(result) >= 200:
                    break
                if type(key) is not str or _INVISIBLE.search(key):
                    continue
                squashed = _squashed(key)
                if squashed in _SENSITIVE_SQUASHED:
                    if squashed == "keyfp" and "key_fp" not in result:
                        result["key_fp"] = "<已省略>"
                    continue
                if squashed and squashed in seen_keys:
                    continue
                if squashed == "host" and key != "host":
                    continue  # shadow host never poses beside exact
                cleaned_item = sanitize_payload(item, redact, seen,
                                                _depth + 1)
                if squashed == "host" and cleaned_item not in (
                        "127.0.0.1", "::1", "localhost", "0.0.0.0"):
                    cleaned_item = "<本机地址>"
                result[key] = cleaned_item
                if squashed:
                    seen_keys.add(squashed)
            return result
        finally:
            seen.discard(id(value))
    return None


# --- startup-check 20261227 残留面：生命周期 + 启动清扫 ---
_MAX_EPOCH = 4_102_444_800.0  # 2100-01-01
_MAX_AGE_LIMIT = 10 * 365 * 24 * 3600.0


def judged_epoch(value: Any) -> float | None:
    """真有限 epoch [0, 2100]；垃圾/NaN/inf/串/bool 读 None。"""
    if type(value) is int:
        return float(value) if 0 <= value <= int(_MAX_EPOCH) else None
    if type(value) is not float or not math.isfinite(value) \
            or value < 0 or value > _MAX_EPOCH:
        return None
    return value + 0.0


def judged_age_limit(value: Any, default: float) -> float:
    """保留期判定：有限非负真数（显式 0 保留），垃圾回落默认。

    NaN/负数此前让 cutoff 读未来/NaN，新目录（含取证沙箱密钥）
    被当过期删掉；垃圾一律回落默认保留期，宁可不删。
    """
    number = _bounded_number(value, _MAX_AGE_LIMIT)
    return default if number is None else number


def judged_directory(value: Any) -> str | None:
    """目录只认真文本路径；容器/数字/bool 读 None（不崩、不扫）。

    Control/newline/bidi/PUA dressing and padded spellings are
    refused, never stripped into a second directory identity.
    """
    text: Any = value
    if type(text) is not str:
        fspath = getattr(value, "__fspath__", None)
        if not callable(fspath):
            return None
        try:
            text = fspath()
        except Exception:
            return None
    if type(text) is not str or not text or len(text) > 4096 \
            or _INVISIBLE.search(text) or text != text.strip() \
            or text[0] in "\u00a0\u3000" or text[-1] in "\u00a0\u3000":
        return None
    from src.common.distill_value import secret_shaped
    if secret_shaped(text):
        return None
    return text


def judged_candidate_limit(value: Any, default: int = 64) -> int:
    """单次候选上限：真 int 钳 [1, 64]，垃圾回落默认。"""
    if type(value) is not int:
        return default
    return max(1, min(value, 64))


def clean_status_payload(value: Any) -> dict[str, Any]:
    """健康/就绪载荷清洗：非 dict 读 unknown，敏感键剔除。"""
    if type(value) is not dict:
        return {"status": "unknown"}
    cleaned = sanitize_payload(value, lambda text: clean_text(text) or "")
    if type(cleaned) is not dict or not cleaned:
        return {"status": "unknown"}
    status = clean_text(cleaned.get("status"))
    cleaned["status"] = status or "unknown"
    return cleaned


def status_callable_or_none(owner: Any, name: str):
    """垃圾 owner/非 callable 方法读 None，绝不假 started。"""
    if owner is None or type(owner) in (dict, list, tuple, set, str, bytes, int, float, bool):
        return None
    try:
        method = getattr(owner, name, None)
    except Exception:
        return None
    return method if callable(method) else None
