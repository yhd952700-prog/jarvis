"""清单形状判定唯一权威（manifest-check-b 2026-12-26）。

install_manifest / startup_manifest 共用：相对路径、版本、sha256、
size、必备路径表、files 表、启动线程字段。垃圾一律读 None/False，
调用方决定 raise 还是显性失败，绝不 repr 骑行、裸串逐字拆。
"""
from __future__ import annotations

import re
from typing import Any

_HEX64 = re.compile(r"^[0-9a-f]{64}$")
_MAX_VERSION = 128
_MAX_PATH = 1024
_MAX_FILES = 100_000


def clean_relpath(value: Any) -> str | None:
    """安装树内相对路径：拒绝对/盘符/上跳/./空段/首尾空白/冒号段。"""
    if not isinstance(value, str) or not value or len(value) > _MAX_PATH:
        return None
    if value != value.strip() or "\x00" in value:
        return None
    normalized = value.replace("\\", "/")
    segments = normalized.split("/")
    if any(not seg or seg in (".", "..") or ":" in seg for seg in segments):
        return None
    return normalized


def clean_version(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    version = value.strip()
    if not version or len(version) > _MAX_VERSION or version != value:
        return None
    return version


def clean_sha256(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    sha = value.strip().lower()
    return sha if _HEX64.match(sha) else None


def clean_size(value: Any) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return None
    return value


def clean_required_paths(value: Any) -> list[str] | None:
    """必备路径表：只认非空 list/tuple，裸串不逐字拆，重复拒绝。"""
    if not isinstance(value, (list, tuple)) or not value or len(value) > _MAX_FILES:
        return None
    paths: list[str] = []
    seen: set[str] = set()
    for raw in value:
        path = clean_relpath(raw)
        if path is None or path in seen:
            return None
        seen.add(path)
        paths.append(path)
    return paths


def clean_files(value: Any) -> dict[str, dict[str, Any]] | None:
    """files 数组 -> {path: entry}；空/垃圾/重复一律 None。"""
    if not isinstance(value, list) or not value or len(value) > _MAX_FILES:
        return None
    entries: dict[str, dict[str, Any]] = {}
    for raw in value:
        if not isinstance(raw, dict):
            return None
        path = clean_relpath(raw.get("path"))
        sha = clean_sha256(raw.get("sha256"))
        size = clean_size(raw.get("size"))
        if path is None or sha is None or size is None or path in entries:
            return None
        entries[path] = {"path": path, "sha256": sha, "size": size}
    return entries


def clean_text(value: Any, *, max_len: int = 512) -> str | None:
    if not isinstance(value, str):
        return None
    text = value.strip()
    return text if text and len(text) <= max_len else None


# --- skill permission manifest shapes (manifest-check-c) ---
_HOST_LABEL = re.compile(r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?$")
_DRIVE = re.compile(r"^[a-zA-Z]:")


def clean_hostname(value: Any) -> str | None:
    """主机名：小写标签点分，无端口/下划线/空标签/首尾连字符。"""
    if not isinstance(value, str):
        return None
    host = value.strip().lower()
    if not host or len(host) > 253 or host.endswith("."):
        return None
    labels = host.split(".")
    if any(not _HOST_LABEL.match(label) or len(label) > 63
           for label in labels):
        return None
    return host


def clean_provider(value: Any) -> str | None:
    """账号 provider 名：非空单 token，无空白/控制字符。"""
    if not isinstance(value, str):
        return None
    provider = value.strip()
    if not provider or len(provider) > 80 or \
            any(ch.isspace() or ord(ch) < 32 for ch in provider):
        return None
    return provider


def declared_path_facts(value: Any) -> dict[str, bool] | None:
    """声明路径事实：空白读 None；反斜杠/盘符/UNC 同样算绝对/上跳，
    事实喂 TS 判定核心，原文不进 IPC。"""
    if not isinstance(value, str) or not value.strip():
        return None
    path = value.strip()
    absolute = path.startswith(("/", "\\")) or bool(_DRIVE.match(path))
    segments = re.split(r"[/\\]", path)
    return {"absolute": absolute, "dotdot": ".." in segments}


def clean_declared_rows(value: Any) -> list[str]:
    """存量 declared 行：裸串是一个权限不逐字拆；容器/空白丢弃，
    repr 永不骑行。"""
    if isinstance(value, str):
        rows = [value]
    elif isinstance(value, (list, tuple)):
        rows = list(value)
    else:
        return []
    return [row.strip() for row in rows
            if isinstance(row, str) and row.strip()]


def clean_requires(value: Any) -> tuple[list[str], bool]:
    """requires_approval 读面：裸串是一个；返回 (真文本表, 有垃圾)。"""
    if isinstance(value, str):
        return ([value.strip()] if value.strip() else []), False
    if not isinstance(value, (list, tuple)):
        return [], value is not None
    rows = [row.strip() for row in value
            if isinstance(row, str) and row.strip()]
    return rows, len(rows) != len(value)


# --- skill manifest dual wrapper shapes (skill-manifest-check) ---
# Envelope/method/params/response judgement delegates to quality_value
# (the shared contract-face authority); only the skill-manifest
# refusal/exc labels live here.
def wrapper_space(value: Any, global_space: str) -> str | None:
    from src.common.quality_value import space_or_none
    return space_or_none(value, global_space)


def wrapper_method(value: Any, methods: Any) -> str | None:
    from src.common.quality_value import method_or_none
    return method_or_none(value, methods)


def wrapper_params(value: Any) -> dict | None:
    from src.common.quality_value import params_or_none
    return params_or_none(value)


def wrapper_error_parts(response: Any) -> tuple | None:
    """(name, message, reason) judged; None only for a true ok face.

    Garbage response/error faces read a generic refusal, container
    name/message/reason never repr-ride.
    """
    from collections.abc import Mapping as _Mapping
    from src.common.quality_value import error_parts
    if not isinstance(response, _Mapping) or response.get("ok") is not True:
        parts = error_parts(response)
        if parts is None:
            return ("Error", "skill manifest core refused", None)
    else:
        return None
    name, message, reason, _params = parts
    if name == "Error" and message == "quality core refused":
        message = "skill manifest core refused"
    return name, message, reason


def wrapper_outcome(outcome: Any) -> tuple[bool, Any]:
    from src.common.quality_value import outcome_or_none
    from collections.abc import Mapping as _Mapping
    if not isinstance(outcome, _Mapping) or "outcome" not in outcome:
        return False, None
    return True, outcome_or_none(outcome)


def wrapper_text(value: Any, fallback: str) -> str:
    """Real single-line text or fallback; containers never repr-ride."""
    return clean_text(value, max_len=500) or fallback


def wrapper_exc_label(exc: BaseException) -> str:
    """Exception label for error text: type name only when the
    message is not real text (container args repr-ride otherwise)."""
    message = getattr(exc, "message", None)
    if isinstance(message, str) and message.strip():
        return message.strip()[:500]
    args = getattr(exc, "args", ())
    if len(args) == 1 and isinstance(args[0], str) and args[0].strip():
        return args[0].strip()[:500]
    return type(exc).__name__
