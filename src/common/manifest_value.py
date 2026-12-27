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
