"""断点续传判定层（技术20，2026-12-23）。

裁定：tus 协议 + @tus/server + tus-js-client（MIT）B 内嵌引入
（REGISTER 架构补强节）；tusd 独立进程 G。本模块先落零新依赖
判定层：上传会话账本（offset 严格递增、总量上限、Space 绑定、
完成时 SHA-256 提交点）。HTTP 传输面归网关（单一负责人排队），
落盘提交点须 SQLite 事务 + 原子改名，由调用方执行；本层不写盘、
不回显他 Space 会话（跨 Space 按不存在拒绝）。

判定唯一权威是 TS 核心 ``upload.resumable``
（sidecar/src/resumable-upload-judgement.ts，双引擎 230 批 A）：
space/总量/文件名创建门、会话/Space 匹配、已完成、offset 精确、
chunk 超总量与未完成完成门、新 offset 算术全归 TS；本模块只按
旧序探针并提取 typed facts（真值/等值布尔、offset/总量/chunk
长度十进制文本），chunk 字节、文件名、会话 id、Space 原文
（信封除外）与异常原文不进 IPC、本地回填。会话存储、id 生成与
SHA-256 留 Python 探针/执行。信封为调用方真 Space；空白/非文本
Space 主张走 global_legacy 信封由 TS 按探针事实裁定。核心不可用
抛错 fail-closed，绝不编造判定。
"""
from __future__ import annotations

from src.common.policy_value import DOT_SEGMENTS

import hashlib
import secrets
from typing import Any


def _judge(envelope: str, params: dict[str, Any]) -> dict[str, Any]:
    from src.common.upload_value import resumable_verdict_or_none
    from src.dual_engine.resumable_upload_judgement import judge

    expected = None
    if params.get("phase") == "append_commit":
        try:
            expected = int(params["offset_text"]) \
                + int(params["chunk_length_text"])
        except (KeyError, TypeError, ValueError):
            expected = -1
    verdict = resumable_verdict_or_none(
        params.get("phase"),
        judge("resumable_upload", envelope, params),
        expected_new_offset=expected)
    if verdict is None:
        raise RuntimeError(
            "resumable upload core returned a malformed verdict")
    return verdict


def _envelope(space_id: Any) -> str:
    from src.dual_engine.resumable_upload_judgement import GLOBAL_SPACE

    if type(space_id) is str and space_id.strip():
        return space_id
    return GLOBAL_SPACE


class UploadLedger:
    def __init__(self, *, max_total_bytes: int = 2 * 1024 ** 3) -> None:
        self._max = max_total_bytes
        self._sessions: dict[str, dict] = {}

    def create(self, *, space_id: str, total_bytes: int, filename: str) -> str:
        # Probes staged in legacy order, stopping where
        # the old gates would have raised; TS decides.
        space_truthy = bool(space_id)
        total_is_int: bool | None = None
        total_is_bool: bool | None = None
        total_lt_zero: bool | None = None
        total_gt_max: bool | None = None
        filename_truthy: bool | None = None
        filename_has_slash: bool | None = None
        filename_has_backslash: bool | None = None
        filename_is_dot: bool | None = None
        if space_truthy:
            total_is_int = isinstance(total_bytes, int)
            if total_is_int:
                total_is_bool = isinstance(total_bytes, bool)
                if not total_is_bool:
                    total_lt_zero = bool(total_bytes < 0)
                    if not total_lt_zero:
                        total_gt_max = bool(total_bytes > self._max)
                        if not total_gt_max:
                            filename_truthy = bool(filename) \
                                and type(filename) is str
                            if filename_truthy:
                                filename_has_slash = bool("/" in filename)
                                if not filename_has_slash:
                                    filename_has_backslash = bool(
                                        "\\" in filename)
                                    if not filename_has_backslash:
                                        filename_is_dot = bool(
                                            filename in DOT_SEGMENTS)
        verdict = _judge(_envelope(space_id), {
            "phase": "create",
            "space_truthy": space_truthy,
            "total_is_int": total_is_int,
            "total_is_bool": total_is_bool,
            "total_lt_zero": total_lt_zero,
            "total_gt_max": total_gt_max,
            "filename_truthy": filename_truthy,
            "filename_has_slash": filename_has_slash,
            "filename_has_backslash": filename_has_backslash,
            "filename_is_dot": filename_is_dot})
        action = verdict.get("action")
        if action == "refuse_space":
            raise ValueError("space_id required")
        if action == "refuse_total":
            raise ValueError("total_bytes out of range")
        if action == "refuse_filename":
            raise ValueError("bad filename")
        sid = secrets.token_hex(16)
        self._sessions[sid] = {
            "space_id": space_id, "total": total_bytes, "offset": 0,
            "filename": filename, "hasher": hashlib.sha256(),
            "complete": False,
        }
        return sid

    def _session_facts(self, sid: str, space_id: str):
        sess = self._sessions.get(sid) \
            if type(sid) is str else None
        session_found = sess is not None
        space_mismatch: bool | None = None
        if session_found:
            space_mismatch = bool(sess["space_id"] != space_id)
        return sess, session_found, space_mismatch

    def append(self, sid: str, *, space_id: str, offset: int,
               chunk: bytes) -> int:
        sess, session_found, space_mismatch = self._session_facts(
            sid, space_id)
        already_complete: bool | None = None
        offset_mismatch: bool | None = None
        offset_text: str | None = None
        total_text: str | None = None
        chunk_length_text: str | None = None
        exceeds_total: bool | None = None
        if session_found and not space_mismatch:
            already_complete = bool(sess["complete"])
            if not already_complete:
                offset_mismatch = bool(offset != sess["offset"])
                if not offset_mismatch:
                    offset_text = str(int(sess["offset"]))
                    total_text = str(int(sess["total"]))
                    chunk_length = len(chunk)
                    chunk_length_text = str(chunk_length)
                    exceeds_total = bool(
                        sess["offset"] + chunk_length > sess["total"])
        verdict = _judge(_envelope(space_id), {
            "phase": "append",
            "session_found": session_found,
            "space_mismatch": space_mismatch,
            "already_complete": already_complete,
            "offset_mismatch": offset_mismatch,
            "offset_text": offset_text,
            "total_text": total_text,
            "chunk_length_text": chunk_length_text,
            "exceeds_total": exceeds_total})
        action = verdict.get("action")
        if action == "refuse_not_found":
            raise ValueError("upload session not found")
        if action == "refuse_complete":
            raise ValueError("upload already complete")
        if action == "refuse_offset":
            raise ValueError(
                f"offset mismatch: expected {sess['offset']}, got {offset}")
        if action == "refuse_exceeds":
            raise ValueError("chunk exceeds declared total_bytes")
        commit = _judge(_envelope(space_id), {
            "phase": "append_commit",
            "offset_text": offset_text,
            "chunk_length_text": str(len(chunk))})
        sess["hasher"].update(chunk)
        sess["offset"] = int(commit["new_offset_text"])
        return sess["offset"]

    def complete(self, sid: str, *, space_id: str) -> dict:
        sess, session_found, space_mismatch = self._session_facts(
            sid, space_id)
        offset_mismatch_total: bool | None = None
        if session_found and not space_mismatch:
            offset_mismatch_total = bool(sess["offset"] != sess["total"])
        verdict = _judge(_envelope(space_id), {
            "phase": "complete",
            "session_found": session_found,
            "space_mismatch": space_mismatch,
            "offset_mismatch_total": offset_mismatch_total})
        action = verdict.get("action")
        if action == "refuse_not_found":
            raise ValueError("upload session not found")
        if action == "refuse_incomplete":
            raise ValueError("upload incomplete")
        sess["complete"] = True
        return {"complete": True, "filename": sess["filename"],
                "total_bytes": sess["total"],
                "sha256": sess["hasher"].hexdigest()}
