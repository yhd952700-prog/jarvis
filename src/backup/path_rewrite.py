"""换机恢复后，把 SQLite JSON 字段里写死的源机绝对路径改到新位置。

工件索引有明确的 ``workspace`` / ``abs_path`` 列，由
:func:`src.artifacts.index.rewrite_workspace_paths` 结构化改写。执行日志
（``journal_events.payload``）和账号记忆迁移标记
（``account_memory_migrations.details``）则把路径放在 JSON 文本里，无法按列
改写，只能解析 JSON、逐字符串替换。

替换规则是**前缀替换**，且要求前缀后面紧跟路径分隔符（或整串相等），避免
把 ``D:\\JarvisData2`` 误当成 ``D:\\JarvisData``。只处理调用方点名的
``(表, 列)``，不碰正文/记忆内容。

路径改写判定唯一权威是 TS 核心
``sidecar/src/path-rewrite-judgement.ts``（双引擎 299A
真移植，判定形态 Paperclip MIT validators，IPC
``backup.path_rewrite``，global_legacy 信封）：old/new
空门、raw 空门、JSON 解析失败不变、递归遍历、前缀同
且边界成立才改写计数、sqlite 列空门、非 str 行跳过、
三探针行尝试门。此前 Python 判定已删，本模块只做旧序
探针适配，typed facts 进 IPC（文本长度、解析成败、节点
种类、前缀等值布尔、边界字符类、探针命中布尔），路径
与 JSON 原文不进 IPC 本地回填；sqlite/文件 IO 与 JSON
编解码留 Python。核心不可用上抛 fail-closed，绝不本地
编造判定。收窄登记：有界 plain str 根与 sqlite TEXT 列
JSON 文本。怪癖保：dict 键永不改写（只改值）、无分隔符
边界的兄弟前缀永不命中、不变结果保留 raw 原文格式、
三探针全不命中的行永不尝试。
"""
from __future__ import annotations

import json
import os
import sqlite3
from typing import Any
from src.common.sqlite_connection import connect_sqlite

__all__ = ["rewrite_json_text", "rewrite_sqlite_json_column"]


def _judge(params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.path_rewrite_judgement import (
        GLOBAL_SPACE,
        judge,
    )

    from src.common.backup_value import (
        path_rewrite_verdict_or_none)

    verdict = path_rewrite_verdict_or_none(
        judge("path_rewrite", GLOBAL_SPACE, params),
        params.get("phase"))
    if verdict is None:
        raise ValueError(
            "path rewrite core refused: malformed verdict")
    return verdict


def _prefix_same_probe(value: str, old: str) -> bool:
    # Old-order probe: exact prefix equality, else the
    # slash-normalized case-insensitive equality (JSON
    # may carry forward slashes; Windows paths are
    # case-insensitive). Only the boolean crosses IPC.
    if len(value) < len(old):
        return False
    if value[: len(old)] == old:
        return True
    left = value[: len(old)].replace("\\", "/").lower()
    right = old.replace("\\", "/").lower()
    return left == right


def _boundary_probe(value: str, old: str) -> bool:
    # Old-order probe: equal length, or the next
    # character is a path separator.
    if len(value) == len(old):
        return True
    if len(value) < len(old):
        return False
    return value[len(old)] in ("\\", "/")


def _tree_facts(value: Any, old: str) -> list:
    if isinstance(value, str):
        return [
            "s",
            _prefix_same_probe(value, old),
            _boundary_probe(value, old),
        ]
    if isinstance(value, list):
        return ["l", [_tree_facts(item, old) for item in value]]
    if isinstance(value, dict):
        return ["d", [_tree_facts(item, old)
                      for item in value.values()]]
    return ["o"]


def _apply_tree(value: Any, tree: Any, old: str, new: str) -> Any:
    if isinstance(value, str):
        return new + value[len(old):] if tree else value
    if isinstance(value, list):
        return [
            _apply_tree(item, child, old, new)
            for item, child in zip(value, tree, strict=True)
        ]
    if isinstance(value, dict):
        return {
            key: _apply_tree(item, child, old, new)
            for (key, item), child in zip(value.items(), tree, strict=True)
        }
    return value


def rewrite_json_text(raw: str, old_root: str, new_root: str) -> tuple[str, int]:
    """把 JSON 文本里落在 ``old_root`` 下的字符串改到 ``new_root``。"""
    old = str(old_root or "").rstrip("\\/")
    new = str(new_root or "").rstrip("\\/")
    parsed: Any = None
    parse_ok = False
    parse_error_kind = "none"
    parse_error: Exception | None = None
    try:
        parsed = json.loads(raw)
        parse_ok = True
    except ValueError:
        parse_error_kind = "value"
    except TypeError as exc:
        parse_error_kind = "type"
        parse_error = exc
    verdict = _judge({
        "phase": "rewrite_text",
        "old_len": len(old),
        "new_len": len(new),
        "raw_len": len(raw) if raw else 0,
        "parse_ok": parse_ok,
        "parse_error_kind": parse_error_kind,
        "tree": _tree_facts(parsed, old) if parse_ok else None,
    })
    if verdict.get("action") == "raise":
        raise parse_error  # type: ignore[misc]
    if verdict.get("action") != "rewrite":
        return raw, 0
    from src.common.backup_value import judged_rewrite_tree

    if judged_rewrite_tree(parsed, verdict.get("tree")) \
            != verdict.get("count"):
        raise ValueError(
            "path rewrite core refused: malformed verdict")
    rewritten = _apply_tree(parsed, verdict.get("tree"), old, new)
    return (
        json.dumps(rewritten, ensure_ascii=False),
        int(verdict.get("count") or 0),
    )


def rewrite_sqlite_json_column(
    db_path: str,
    table: str,
    column: str,
    old_root: str,
    new_root: str,
) -> int:
    """改写指定表/列里的 JSON 文本；返回被替换的字符串个数。"""
    if not os.path.isfile(db_path):
        return 0
    old = str(old_root or "").rstrip("\\/")
    new = str(new_root or "").rstrip("\\/")
    gate = _judge({
        "phase": "column_gate",
        "old_len": len(old),
        "new_len": len(new),
    })
    if not gate.get("proceed"):
        return 0
    connection = connect_sqlite(db_path, timeout=10)
    changed = 0
    try:
        try:
            rows = connection.execute(
                f'SELECT rowid, "{column}" FROM "{table}"'
            ).fetchall()
        except sqlite3.DatabaseError:
            return 0
        # JSON 文本里的反斜杠是转义的（``D:\\cache``）；快速过滤要把
        # 单反斜杠、双反斜杠、正斜杠三种写法都认出来。探针命中
        # 布尔进 IPC，原文不进。
        probes = (old, old.replace("\\", "\\\\"), old.replace("\\", "/"))
        rows_gate = _judge({
            "phase": "rows_gate",
            "is_str": [isinstance(raw, str) for _rowid, raw in rows],
            "probe_hits": [
                [probe in raw for probe in probes]
                if isinstance(raw, str) else [False, False, False]
                for _rowid, raw in rows
            ],
        })
        attempt = rows_gate.get("attempt") or []
        if len(attempt) != len(rows):
            raise ValueError(
                "path rewrite core refused: malformed verdict")
        for (rowid, raw), should_attempt in zip(rows, attempt, strict=True):
            if not should_attempt:
                continue
            rewritten, count = rewrite_json_text(raw, old, new)
            if not count:
                continue
            connection.execute(
                f'UPDATE "{table}" SET "{column}" = ? WHERE rowid = ?',
                (rewritten, rowid),
            )
            changed += count
        connection.commit()
        # DELETE journal（charter decision 2）：更新直接落进主库文件，没有
        # -wal 帧可漏，新机只拷主库即最新，无需 checkpoint。
    finally:
        connection.close()
    return changed
