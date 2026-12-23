"""断点续传判定层（技术20，2026-12-23）。

裁定：tus 协议 + @tus/server + tus-js-client（MIT）B 内嵌引入
（REGISTER 架构补强节）；tusd 独立进程 G。本模块先落零新依赖
判定层：上传会话账本（offset 严格递增、总量上限、Space 绑定、
完成时 SHA-256 提交点）。HTTP 传输面归网关（单一负责人排队），
落盘提交点须 SQLite 事务 + 原子改名，由调用方执行；本层不写盘、
不回显他 Space 会话（跨 Space 按不存在拒绝）。
"""
from __future__ import annotations

import hashlib
import secrets


class UploadLedger:
    def __init__(self, *, max_total_bytes: int = 2 * 1024 ** 3) -> None:
        self._max = max_total_bytes
        self._sessions: dict[str, dict] = {}

    def create(self, *, space_id: str, total_bytes: int, filename: str) -> str:
        if not space_id:
            raise ValueError("space_id required")
        if not isinstance(total_bytes, int) or isinstance(total_bytes, bool) \
                or total_bytes < 0 or total_bytes > self._max:
            raise ValueError("total_bytes out of range")
        if not filename or "/" in filename or "\\" in filename \
                or filename in (".", ".."):
            raise ValueError("bad filename")
        sid = secrets.token_hex(16)
        self._sessions[sid] = {
            "space_id": space_id, "total": total_bytes, "offset": 0,
            "filename": filename, "hasher": hashlib.sha256(),
            "complete": False,
        }
        return sid

    def _session(self, sid: str, space_id: str) -> dict:
        sess = self._sessions.get(sid)
        if sess is None or sess["space_id"] != space_id:
            raise ValueError("upload session not found")
        return sess

    def append(self, sid: str, *, space_id: str, offset: int,
               chunk: bytes) -> int:
        sess = self._session(sid, space_id)
        if sess["complete"]:
            raise ValueError("upload already complete")
        if offset != sess["offset"]:
            raise ValueError(
                f"offset mismatch: expected {sess['offset']}, got {offset}")
        if sess["offset"] + len(chunk) > sess["total"]:
            raise ValueError("chunk exceeds declared total_bytes")
        sess["hasher"].update(chunk)
        sess["offset"] += len(chunk)
        return sess["offset"]

    def complete(self, sid: str, *, space_id: str) -> dict:
        sess = self._session(sid, space_id)
        if sess["offset"] != sess["total"]:
            raise ValueError("upload incomplete")
        sess["complete"] = True
        return {"complete": True, "filename": sess["filename"],
                "total_bytes": sess["total"],
                "sha256": sess["hasher"].hexdigest()}
