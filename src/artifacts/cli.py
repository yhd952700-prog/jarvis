"""``python -m src.artifacts`` —— 产物索引的只读查询入口。

五条子命令：

* ``execution <execution_id>``：这次执行产出了哪些文件；
* ``file <path>``：这个文件是哪几次执行写的；
* ``goal <goal_id>``：这个目标的所有产物；
* ``usage``：当前工作区占用（按目录 + 最大的 N 个）；
* ``cleanup``：清理建议（**只建议，绝不删除**）。

全局参数写在子命令之前：``python -m src.artifacts --db ... usage``。
默认值与执行链保持一致（``default_index_path()`` / ``workspace_root()`` /
``JARVIS_WORKSPACE_ROOT`` 下的 journal），因此日常使用不需要显式传。

判定唯一权威（双引擎 250A）：字节大小 dash 回落、工作区存在门、
by-key 查/输出选择、file/usage/cleanup 输出分支、行字段形状、
main 缺库/开库错误/命令分发/处理结果选择归 TS 核心
``sidecar/src/artifacts-cli-judgement.ts``（IPC ``artifacts.cli``，
global_legacy 信封）；Python 旧判定已删，本模块只按旧序探针
（argparse、索引/报表调用、文件存在、真值/计数）提取 typed
facts，路径/id/行文本/异常原文/展示串不进 IPC、本地回填。
核心不可用 fail-closed，绝不本地猜分支。
"""

from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
from collections.abc import Sequence
from typing import Any, Optional

from src.common.artifact_value import judged_cli_verdict
from src.common.cli_value import argv_or_raise
from src.ai.workspace import resolve_in_workspace, workspace_root
from src.common.byte_format import ByteFormatError, format_byte_size
from src.common.text_table import render_text_table
from src.dual_engine import artifacts_cli_judgement as _contract
from src.dual_engine.computer import SidecarUnavailableError

from .index import ArtifactIndex, default_index_path
from .report import (
    FileState,
    cleanup_suggestions,
    states_for_records,
    status_label,
    usage,
)


def _judge(**params: Any) -> dict[str, Any]:
    # Judged refill (artifact-check): a tampered verdict
    # previously dispatched lookup/handler to arbitrary
    # methods and crashed/echoed on garbage shapes.
    verdict = _contract.judge("cli", _contract.GLOBAL_SPACE, params)
    judged = judged_cli_verdict(verdict, params)
    if judged is None:
        raise SidecarUnavailableError("artifacts_cli verdict invalid")
    return judged


# --------------------------------------------------------------------------- #
# 排版
# --------------------------------------------------------------------------- #
def _fmt_bytes(value: Optional[int]) -> str:
    # 字节大小唯一权威 src.common.byte_format（rich）；坏值回既有 "-"
    # dash/value/raise 选择归 TS 核心；格式化探针按旧序先行。
    is_none = value is None
    outcome = None
    rendered = None
    captured: BaseException | None = None
    if not is_none:
        try:
            rendered = format_byte_size(
                value, decimals=1, integer_bytes=True)
            outcome = "ok"
        except ByteFormatError:
            outcome = "byte_error"
        except BaseException as exc:  # noqa: BLE001 - TS 裁定后原样重抛
            outcome = "other"
            captured = exc
    verdict = _judge(phase="fmt_bytes", is_none=is_none, outcome=outcome)
    if verdict.get("action") == "dash":
        return "-"
    if verdict.get("action") == "raise" and captured is not None:
        raise captured
    return rendered


def _emit_json(payload: dict[str, Any]) -> None:
    print(json.dumps(payload, ensure_ascii=False, indent=2))


# --------------------------------------------------------------------------- #
# 参数
# --------------------------------------------------------------------------- #
def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m src.artifacts",
        description="产物索引只读查询：查执行、查文件、查目标、看占用、给清理建议。",
        epilog="全局参数（--db / --workspace / --json）请写在子命令之前。",
    )
    parser.add_argument(
        "--db", default=None, help="索引库路径（默认 default_index_path()）"
    )
    parser.add_argument(
        "--workspace", default=None, help="工作区根（默认 workspace_root()）"
    )
    parser.add_argument(
        "--json", dest="as_json", action="store_true", help="输出 JSON（便于脚本消费）"
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    p_execution = subparsers.add_parser("execution", help="按执行查产物")
    p_execution.add_argument("execution_id", help="执行 ID（即 goal id）")
    p_execution.add_argument(
        "--all-versions",
        action="store_true",
        help="列出同一路径的历史版本（默认只看每条路径最新一次写入）",
    )

    p_file = subparsers.add_parser("file", help="按文件查执行")
    p_file.add_argument("path", help="工作区内相对路径或工作区内绝对路径")
    p_file.add_argument(
        "--history", action="store_true", help="额外列出该文件的全部写入记录"
    )

    p_goal = subparsers.add_parser("goal", help="按目标查全部产物")
    p_goal.add_argument("goal_id", help="目标 ID")
    p_goal.add_argument(
        "--all-versions",
        action="store_true",
        help="列出同一路径的历史版本（默认只看每条路径最新一次写入）",
    )

    p_usage = subparsers.add_parser("usage", help="工作区占用统计")
    p_usage.add_argument(
        "--top", type=int, default=10, help="列出最大的 N 个产物（默认 10）"
    )

    p_cleanup = subparsers.add_parser(
        "cleanup", help="清理建议（只建议，不删除任何文件）"
    )
    p_cleanup.add_argument(
        "--journal", default=None, help="执行 journal 路径（默认自动探测）"
    )
    p_cleanup.add_argument(
        "--min-versions",
        type=int,
        default=3,
        help="同一路径达到多少次写入才提示版本堆积（默认 3）",
    )
    return parser


# --------------------------------------------------------------------------- #
# 默认路径
# --------------------------------------------------------------------------- #
def _default_journal_path() -> str:
    """与 worker / 网关共用同一个解析入口（含旧位置迁移）。"""
    from src.tasks.journal import execution_journal_path

    return execution_journal_path()


def _resolve_workspace(args: argparse.Namespace) -> str:
    """返回真实存在的绝对工作区根；不存在就抛 ``ValueError`` 交给上层提示。"""
    raw = args.workspace or workspace_root()
    real = os.path.realpath(os.path.abspath(raw))
    captured: BaseException | None = None
    is_dir = False
    try:
        is_dir = bool(os.path.isdir(real))
    except BaseException as exc:  # noqa: BLE001 - TS 裁定后原样重抛
        captured = exc
    verdict = _judge(
        phase="resolve_workspace", is_dir=is_dir,
        error_source="is_dir" if captured is not None else None)
    if verdict.get("action") == "raise" and captured is not None:
        raise captured
    if verdict.get("action") == "raise_workspace":
        raise ValueError(
            f"工作区不存在：{real}（用 --workspace 指定一个已存在的目录，"
            "或设置 JARVIS_WORKSPACE_ROOT）"
        )
    return real


# --------------------------------------------------------------------------- #
# 各子命令
# --------------------------------------------------------------------------- #
def _row(kind: str, values: dict[str, Any]) -> list[str]:
    fields = _judge(phase="row_fields", kind=kind).get("fields") or []
    return [values[field] for field in fields]


def _state_row(state: FileState) -> list[str]:
    return _row("state", {
        "path": state.path,
        "version": str(state.record.version),
        "size": _fmt_bytes(state.size),
        "recorded_at": state.record.recorded_at,
        "status": status_label(state.status),
        "task": state.record.task_name or "-",
    })


def _history_row(state: FileState) -> list[str]:
    return _row("history", {
        "path": state.path,
        "version": str(state.record.version),
        "size": _fmt_bytes(state.size),
        "recorded_at": state.record.recorded_at,
        "status": status_label(state.status),
        "execution": state.record.execution_id or "-",
        "task": state.record.task_name or "-",
    })


_BY_KEY_TEXT = {
    "execution_empty": "执行 {key} 没有产物记录。",
    "execution_title": "执行 {key}：{count} 个产物",
    "goal_empty": "目标 {key} 没有产物记录。",
    "goal_title": "目标 {key}：{count} 个产物",
}


def _cmd_by_key(index: ArtifactIndex, args: argparse.Namespace, *,
                kind: str) -> int:
    """execution/goal 判定归 TS 核心；探针按旧序：key、lookup、states。"""
    spec = _judge(phase="by_key_kind", kind=kind)
    command = spec["command"]
    key_attr = spec["key_attr"]
    key = getattr(args, key_attr)
    lookup = _judge(
        phase="by_key_lookup", all_versions=bool(args.all_versions))
    records = getattr(index, spec["lookup"])(
        key, latest_only=lookup["latest_only"]
    )
    states = states_for_records(index, records)
    verdict = _judge(
        phase="by_key_output", as_json=bool(args.as_json),
        count=len(states))
    action = verdict.get("action")
    if action == "json":
        _emit_json(
            {
                "command": command,
                key_attr: key,
                "all_versions": bool(args.all_versions),
                "artifacts": [state.as_dict() for state in states],
            }
        )
        return 0
    if action == "empty":
        print(_BY_KEY_TEXT[spec["empty_id"]].format(key=key))
        return 0
    print(_BY_KEY_TEXT[spec["title_id"]].format(
        key=key, count=len(states)))
    print(
        render_text_table(
            ["路径", "版本", "大小", "写入时间", "状态", "任务"],
            [_state_row(state) for state in states],
        )
    )
    return 0


def _cmd_execution(index: ArtifactIndex, args: argparse.Namespace) -> int:
    return _cmd_by_key(index, args, kind="execution")


def _cmd_goal(index: ArtifactIndex, args: argparse.Namespace) -> int:
    return _cmd_by_key(index, args, kind="goal")


def _cmd_file(index: ArtifactIndex, args: argparse.Namespace) -> int:
    ws = _resolve_workspace(args)
    history = index.history_for_file(args.path, workspace=ws)
    executions = index.executions_for_file(args.path, workspace=ws)
    states = states_for_records(index, history)

    abs_path = resolve_in_workspace(args.path, ws)
    rel = os.path.relpath(abs_path, ws).replace(os.sep, "/")
    exists = os.path.exists(abs_path)
    latest_state = states[0] if states else None
    verdict = _judge(
        phase="file_output", as_json=bool(args.as_json),
        count=len(states), history=None,
        executions_count=len(executions))
    action = verdict.get("action")

    if action == "json":
        _emit_json(
            {
                "command": "file",
                "path": rel,
                "abs_path": abs_path,
                "exists": exists,
                "tracked": bool(states),
                "status": latest_state.status if latest_state else "untracked",
                "executions": executions,
                "history": [state.as_dict() for state in states],
            }
        )
        return 0

    if action == "empty":
        print(
            f"文件 {rel}：索引中没有写入记录；磁盘上"
            f"{'存在' if exists else '不存在'}。"
        )
        return 0

    latest = latest_state
    print(
        f"文件 {rel}：当前{status_label(latest.status)}，"
        f"共 {len(states)} 条写入记录。"
    )
    history_verdict = _judge(
        phase="file_history", history=bool(args.history),
        count=len(states))
    print(
        render_text_table(
            ["路径", "版本", "大小", "写入时间", "状态", "执行", "任务"],
            [_history_row(state)
             for state in states[:history_verdict["history_count"]]],
        )
    )

    if verdict.get("executions_branch"):
        print()
        print("写过这个文件的执行：")
        print(
            render_text_table(
                ["执行", "目标", "首次写入", "最近写入", "最高版本", "任务"],
                [
                    _row("execution", {
                        "execution_id": item["execution_id"] or "-",
                        "goal_id": item["goal_id"] or "-",
                        "first_seen": item["first_seen"] or "-",
                        "last_seen": item["last_seen"] or "-",
                        "max_version": str(item["max_version"]),
                        "task_names": "、".join(item["task_names"]) or "-",
                    })
                    for item in executions
                ],
            )
        )
    else:
        print()
        print("没有可归因的执行（这些记录来自目标历史对账，没有 execution_id）。")
    return 0


def _cmd_usage(index: ArtifactIndex, args: argparse.Namespace) -> int:
    ws = _resolve_workspace(args)
    summary = usage(index, ws, top=args.top)
    verdict = _judge(
        phase="usage_output", as_json=bool(args.as_json),
        directories_count=len(summary.directories),
        largest_count=len(summary.largest))
    action = verdict.get("action")

    if action == "json":
        payload = {"command": "usage", "top": args.top}
        payload.update(summary.as_dict())
        _emit_json(payload)
        return 0

    print(f"工作区：{summary.workspace}")
    print(
        f"磁盘占用：{summary.total_files} 个文件，{_fmt_bytes(summary.total_bytes)}"
    )
    print(
        f"索引观测：{summary.index_records} 条；其中 "
        f"{summary.missing_records} 个路径已不在盘上"
    )

    if action == "no_directories":
        print("索引里还没有落在盘上的产物。")
        return 0

    print()
    print("按目录：")
    print(
        render_text_table(
            ["目录", "文件数", "大小"],
            [
                _row("directory", {
                    "directory": entry.directory,
                    "files": str(entry.files),
                    "bytes": _fmt_bytes(entry.bytes),
                })
                for entry in summary.directories
            ],
        )
    )

    if action == "directories_largest":
        print()
        print(f"最大的 {len(summary.largest)} 个产物：")
        print(
            render_text_table(
                ["路径", "大小", "版本", "写入时间", "状态"],
                [
                    _row("largest", {
                        "path": state.path,
                        "size": _fmt_bytes(state.size),
                        "version": str(state.record.version),
                        "recorded_at": state.record.recorded_at,
                        "status": status_label(state.status),
                    })
                    for state in summary.largest
                ],
            )
        )
    return 0


def _cmd_cleanup(index: ArtifactIndex, args: argparse.Namespace) -> int:
    ws = _resolve_workspace(args)
    journal_path = args.journal or _default_journal_path()
    journal = None
    # 只在 journal 已存在时打开：只读查询不应顺手创建一个空 journal。
    if os.path.exists(journal_path):
        from src.kernels.execution._journal import ExecutionJournal

        journal = ExecutionJournal(journal_path)

    try:
        suggestions = cleanup_suggestions(
            index, ws, journal=journal, min_versions=args.min_versions
        )
    finally:
        if journal is not None:
            journal.close()

    verdict = _judge(
        phase="cleanup_output", as_json=bool(args.as_json),
        count=len(suggestions), journal_present=journal is not None)
    action = verdict.get("action")

    if action == "json":
        _emit_json(
            {
                "command": "cleanup",
                "workspace": ws,
                "journal": journal_path if journal is not None else None,
                "min_versions": args.min_versions,
                "suggestions": [item.as_dict() for item in suggestions],
                "note": "仅建议，CLI 未删除任何文件；删除前请人工确认。",
            }
        )
        return 0

    if action == "empty":
        if verdict.get("journal_note"):
            print("（未找到执行 journal，因此跳过「失败执行留下的产物」判定）")
        print("没有发现可清理项。")
        return 0

    print(f"清理建议（工作区：{ws}）")
    if verdict.get("journal_note"):
        print("（未找到执行 journal，因此跳过「失败执行留下的产物」判定）")
    print()
    for item in suggestions:
        print(f"[{item.kind}] {item.title}")
        print(f"  可回收：{_fmt_bytes(item.reclaimable_bytes)}")
        for path in item.paths:
            print(f"    - {path}")
        print(f"  建议：{item.action}")
        print()
    print("注意：以上仅为建议，CLI 未删除任何文件；删除前请人工确认。")
    return 0


# --------------------------------------------------------------------------- #
# 入口
# --------------------------------------------------------------------------- #
def main(argv: Sequence[str] | None = None) -> int:
    args = _build_parser().parse_args(argv_or_raise(argv))

    db_path = args.db or default_index_path()
    captured: BaseException | None = None
    exists = False
    try:
        exists = bool(os.path.exists(db_path))
    except BaseException as exc:  # noqa: BLE001 - TS 裁定后原样重抛
        captured = exc
    verdict = _judge(
        phase="main_db", exists=exists,
        error_source="exists" if captured is not None else None)
    if verdict.get("action") == "raise" and captured is not None:
        raise captured
    if verdict.get("action") == "missing":
        missing = _judge(
            phase="main_missing", as_json=bool(args.as_json))
        if missing.get("action") == "missing_json":
            _emit_json(
                {
                    "command": args.command,
                    "db": db_path,
                    "exists": False,
                    "note": "索引库不存在；启动贾维斯并执行一次目标后会自动生成。",
                }
            )
        else:
            print(f"索引库不存在：{db_path}")
            print(
                "（启动贾维斯并执行一次目标后会自动生成；也可用 --db 指定其他索引库）"
            )
        return 0

    captured = None
    index = None
    outcome = "ok"
    try:
        index = ArtifactIndex(db_path)
    except sqlite3.DatabaseError as exc:
        outcome = "database_error"
        captured = exc
    except BaseException as exc:  # noqa: BLE001 - TS 裁定后原样重抛
        outcome = "other"
        captured = exc
    verdict = _judge(phase="main_open", outcome=outcome)
    if verdict.get("action") == "return_one":
        print(f"索引库无法打开：{db_path}（{captured}）", file=sys.stderr)
        return 1
    if verdict.get("action") == "raise" and captured is not None:
        raise captured

    try:
        dispatch = _judge(
            phase="main_dispatch",
            eq_execution=args.command == "execution",
            eq_file=args.command == "file",
            eq_goal=args.command == "goal",
            eq_usage=args.command == "usage",
            eq_cleanup=args.command == "cleanup")
        handler = dispatch.get("handler")
        if dispatch.get("action") == "return_two":
            return 2
        handlers = {
            "execution": _cmd_execution,
            "file": _cmd_file,
            "goal": _cmd_goal,
            "usage": _cmd_usage,
            "cleanup": _cmd_cleanup,
        }
        result = None
        captured = None
        try:
            result = handlers[handler](index, args)
        except BaseException as exc:  # noqa: BLE001 - TS 裁定后原样重抛
            captured = exc
        outcome_verdict = _judge(
            phase="main_outcome", has_exc=captured is not None,
            is_value=isinstance(captured, ValueError),
            is_database=isinstance(captured, sqlite3.DatabaseError),
            is_sidecar=isinstance(captured, SidecarUnavailableError))
        if outcome_verdict.get("action") == "return_two":
            print(f"错误：{captured}", file=sys.stderr)
            return 2
        if outcome_verdict.get("action") == "raise" \
                and captured is not None:
            raise captured
        if type(result) is not int:
            raise SidecarUnavailableError(
                "artifacts_cli handler result invalid")
        return result
    finally:
        index.close()


if __name__ == "__main__":
    raise SystemExit(main())
