"""启动形状判定唯一权威（startup-check 2026-12-26）。

桌面启动门 / 网关启动 profile / /v1/startup 共用：文本、计数、秒数、
旗标、错误行、插件状态、阶段 extra、公开载荷清洗。垃圾一律读
None/0/False/空，绝不 repr 骑行、假值串读真、容器崩面。
"""
from __future__ import annotations

import math
import re
from typing import Any, Callable

_MAX_TEXT = 500
_MAX_ROWS = 50
_MAX_COUNT = 1_000_000
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]")
_SENSITIVE = {
    "approval_id", "token", "access_token", "refresh_token", "password",
    "secret", "api_key", "authorization", "cookie", "key_fp",
}
_RESERVED_STAGE = {"name", "elapsed_ms", "delta_ms"}
_PLUGIN_STATUSES = {
    "idle", "disabled", "pending", "running", "done", "failed",
    "stopped", "unknown",
}


def clean_text(value: Any, *, max_len: int = _MAX_TEXT) -> str | None:
    if not isinstance(value, str):
        return None
    text = _CONTROL.sub("", value).strip()
    if not text:
        return None
    return text[:max_len]


def text_or(value: Any, fallback: str = "") -> str:
    return clean_text(value) or fallback


def count_or_zero(value: Any) -> int:
    if isinstance(value, bool):
        return 0
    if isinstance(value, int):
        return min(value, _MAX_COUNT) if value > 0 else 0
    if isinstance(value, float) and math.isfinite(value) \
            and value > 0 and value == int(value):
        return min(int(value), _MAX_COUNT)
    return 0


def seconds_or(value: Any, default: float = 0.0) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    number = float(value)
    if not math.isfinite(number) or number < 0:
        return default
    return min(number, 86400.0)


def millis_or_zero(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0.0
    number = float(value)
    if not math.isfinite(number) or number < 0:
        return 0.0
    return min(number, 86_400_000.0)


def flag_true(value: Any) -> bool:
    return value is True


def clean_errors(value: Any) -> list[dict[str, str]]:
    if not isinstance(value, list):
        return []
    rows: list[dict[str, str]] = []
    for item in value[:_MAX_ROWS]:
        if not isinstance(item, dict):
            continue
        step = clean_text(item.get("step")) or "未知步骤"
        error = clean_text(item.get("error")) or ""
        rows.append({"step": step, "error": error})
    return rows


def _clean_failures(value: Any, id_key: str) -> list[dict[str, str]]:
    if not isinstance(value, list):
        return []
    rows: list[dict[str, str]] = []
    for item in value[:_MAX_ROWS]:
        if not isinstance(item, dict):
            continue
        rows.append({
            id_key: clean_text(item.get(id_key)) or "",
            "error": clean_text(item.get("error")) or "",
        })
    return rows


def clean_plugins(value: Any) -> dict[str, Any]:
    """插件激活状态清洗：计数只认真数，失败行只留 id+原因文本。"""
    if not isinstance(value, dict) or not value:
        return {}
    status = clean_text(value.get("status")) or ""
    if status not in _PLUGIN_STATUSES:
        status = "unknown" if status else ""
    discover_raw = value.get("discover")
    discover: dict[str, Any] = {}
    if isinstance(discover_raw, dict):
        failures = []
        raw_failures = discover_raw.get("failures")
        if isinstance(raw_failures, list):
            for item in raw_failures[:_MAX_ROWS]:
                if not isinstance(item, dict):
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
        cleaned["discover"] = discover
    return cleaned


def clean_stage_extra(extra: dict[str, Any]) -> dict[str, Any]:
    """阶段 extra 只留标量非敏感键，保留键不可覆盖阶段本体。"""
    cleaned: dict[str, Any] = {}
    for key, value in list(extra.items())[:20]:
        if not isinstance(key, str) or key in _RESERVED_STAGE \
                or key.lower() in _SENSITIVE:
            continue
        if isinstance(value, bool) or value is None:
            cleaned[key] = value
        elif isinstance(value, int):
            cleaned[key] = value
        elif isinstance(value, float) and math.isfinite(value):
            cleaned[key] = value
        elif isinstance(value, str):
            text = clean_text(value)
            if text is not None:
                cleaned[key] = text
    return cleaned


def sanitize_payload(value: Any, redact: Callable[[str], str],
                     _seen: set[int] | None = None,
                     _depth: int = 0) -> Any:
    """公开启动载荷清洗：脱敏文本、剔敏感键、循环/深嵌套截断。"""
    if isinstance(value, str):
        return redact(value)
    if isinstance(value, bool) or value is None \
            or isinstance(value, int):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if _depth > 8:
        return None
    seen = _seen if _seen is not None else set()
    if isinstance(value, (list, tuple)):
        if id(value) in seen:
            return []
        seen.add(id(value))
        try:
            return [sanitize_payload(item, redact, seen, _depth + 1)
                    for item in list(value)[:200]]
        finally:
            seen.discard(id(value))
    if isinstance(value, dict):
        if id(value) in seen:
            return {}
        seen.add(id(value))
        try:
            result: dict[str, Any] = {}
            for key, item in list(value.items())[:200]:
                if not isinstance(key, str) or key.lower() in _SENSITIVE:
                    if key == "key_fp":
                        result[key] = "<已省略>"
                    continue
                result[key] = sanitize_payload(item, redact, seen,
                                               _depth + 1)
            host = result.get("host")
            if host is not None and host not in (
                    "127.0.0.1", "::1", "localhost", "0.0.0.0"):
                result["host"] = "<本机地址>"
            return result
        finally:
            seen.discard(id(value))
    return None


# --- startup-check 20261227 残留面：生命周期 + 启动清扫 ---
_MAX_EPOCH = 4_102_444_800.0  # 2100-01-01
_MAX_AGE_LIMIT = 10 * 365 * 24 * 3600.0


def judged_epoch(value: Any) -> float | None:
    """真有限 epoch [0, 2100]；垃圾/NaN/inf/串/bool 读 None。"""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if not math.isfinite(number) or number < 0 or number > _MAX_EPOCH:
        return None
    return number


def judged_age_limit(value: Any, default: float) -> float:
    """保留期判定：有限非负真数（显式 0 保留），垃圾回落默认。

    NaN/负数此前让 cutoff 读未来/NaN，新目录（含取证沙箱密钥）
    被当过期删掉；垃圾一律回落默认保留期，宁可不删。
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    number = float(value)
    if not math.isfinite(number) or number < 0:
        return default
    return min(number, _MAX_AGE_LIMIT)


def judged_directory(value: Any) -> str | None:
    """目录只认真文本路径；容器/数字/bool 读 None（不崩、不扫）。"""
    if isinstance(value, str):
        return clean_text(value, max_len=4096)
    # os.PathLike 真路径对象
    fspath = getattr(value, "__fspath__", None)
    if callable(fspath):
        try:
            resolved = fspath()
        except Exception:
            return None
        if isinstance(resolved, str):
            return clean_text(resolved, max_len=4096)
    return None


def judged_candidate_limit(value: Any, default: int = 64) -> int:
    """单次候选上限：真 int 钳 [1, 64]，垃圾回落默认。"""
    if isinstance(value, bool) or not isinstance(value, int):
        return default
    return max(1, min(value, 64))


def clean_status_payload(value: Any) -> dict[str, Any]:
    """健康/就绪载荷清洗：非 dict 读 unknown，敏感键剔除。"""
    if not isinstance(value, dict):
        return {"status": "unknown"}
    cleaned = sanitize_payload(value, lambda text: clean_text(text) or "")
    if not isinstance(cleaned, dict) or not cleaned:
        return {"status": "unknown"}
    status = clean_text(cleaned.get("status"))
    cleaned["status"] = status or "unknown"
    return cleaned


def status_callable_or_none(owner: Any, name: str):
    """垃圾 owner/非 callable 方法读 None，绝不假 started。"""
    if owner is None or isinstance(
            owner, (dict, list, tuple, set, str, bytes, int, float, bool)):
        return None
    method = getattr(owner, name, None)
    return method if callable(method) else None
