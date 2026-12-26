"""把产物索引变成可回答人问题的只读报表。

CLI（:mod:`src.artifacts.cli`）只做参数解析与排版；报表判定唯一
权威是 TS 双引擎核心 ``sidecar/src/artifact-report.ts``（双引擎
第二十六批 A 真移植，判定形态 Paperclip MIT validators），本模块
只做事实提取与适配：索引/文件系统/journal 读取、身份编码（路径/
目录/执行 id/哈希只送整数 id 与排序 rank，原文不进 IPC）与文案
组装。Python 判定已删；核心不可用上抛 fail-closed，绝不编造
占用数字或建议清单。计算面：

* :func:`usage` —— 当前工作区占用（按目录、最大的 N 个文件）；
* :func:`cleanup_suggestions` —— **只建议，绝不删除**。

两条硬约束：

1. 一律以磁盘现状为准。索引里的 ``size`` 是写入当时的大小，文件后来被改过就
   不再可信；所以磁盘占用和「还在不在」都重新向文件系统取值，并用
   :meth:`ArtifactIndex.verify` 的哈希结果标注「未改 / 已改 / 缺失」。
2. 缺失不是异常。文件被外部删掉时，记录仍然出现在结果里，状态标 ``missing``
   —— 静默返回空列表等于骗人。
"""

from __future__ import annotations

import os
import sqlite3
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .index import ArtifactIndex, ArtifactRecord, _normalize_workspace, _row_to_record

__all__ = [
    "ArtifactReportError",
    "FileState",
    "UsageEntry",
    "UsageSummary",
    "CleanupSuggestion",
    "latest_per_path",
    "state_for",
    "states_for_records",
    "usage",
    "cleanup_suggestions",
    "status_label",
]


# --------------------------------------------------------------------------- #
# 数据结构
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class FileState:
    """一条记录的**当下**状态（文件系统 + 哈希校验）。"""

    record: ArtifactRecord
    status: str          # present_unchanged / present_changed / missing / unverifiable
    exists: bool
    size: Optional[int]  # 磁盘上的当前大小；不存在时为 None

    @property
    def path(self) -> str:
        return self.record.path

    def as_dict(self) -> Dict[str, Any]:
        return {
            "artifact_id": self.record.artifact_id,
            "path": self.record.path,
            "abs_path": self.record.abs_path,
            "version": self.record.version,
            "status": self.status,
            "exists": self.exists,
            "size": self.size,
            "recorded_size": self.record.size,
            "recorded_at": self.record.recorded_at,
            "execution_id": self.record.execution_id,
            "goal_id": self.record.goal_id,
            "task_id": self.record.task_id,
            "task_name": self.record.task_name,
        }


@dataclass(frozen=True)
class UsageEntry:
    directory: str
    files: int
    bytes: int

    def as_dict(self) -> Dict[str, Any]:
        return {"directory": self.directory, "files": self.files, "bytes": self.bytes}


@dataclass(frozen=True)
class UsageSummary:
    workspace: str
    total_files: int
    total_bytes: int
    index_records: int
    missing_records: int
    directories: Tuple[UsageEntry, ...]
    largest: Tuple[FileState, ...]

    def as_dict(self) -> Dict[str, Any]:
        return {
            "workspace": self.workspace,
            "total_files": self.total_files,
            "total_bytes": self.total_bytes,
            "index_records": self.index_records,
            "missing_records": self.missing_records,
            "directories": [entry.as_dict() for entry in self.directories],
            "largest": [state.as_dict() for state in self.largest],
        }


@dataclass(frozen=True)
class CleanupSuggestion:
    """一条**建议**。字段里没有「删除动作」，删除永远由人执行。"""

    kind: str
    title: str
    paths: Tuple[str, ...]
    reclaimable_bytes: int
    action: str
    evidence: Dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> Dict[str, Any]:
        return {
            "kind": self.kind,
            "title": self.title,
            "paths": list(self.paths),
            "reclaimable_bytes": self.reclaimable_bytes,
            "action": self.action,
            "evidence": self.evidence,
        }


class ArtifactReportError(ValueError):
    """产物报表契约非法（fail-closed）。"""


_STATUS_LABELS = {
    "present_unchanged": "在 / 未改",
    "present_changed": "在 / 已改",
    "missing": "缺失",
    "unverifiable": "未知",
}


def status_label(status: str) -> str:
    return _STATUS_LABELS.get(status, status)


# --------------------------------------------------------------------------- #
# 内部读取
# --------------------------------------------------------------------------- #
def _all_records(index: ArtifactIndex, workspace: Optional[str] = None) -> List[ArtifactRecord]:
    """读原始观测行（按 workspace / path / version 排序）。

    同一包内直接读索引表：schema 由 :mod:`src.artifacts.index` 独占维护，
    这里只读、不写，且复用它的锁避免与写入交错。
    """
    ws = _normalize_workspace(workspace) if workspace else None
    try:
        rows = index.read_rows(ws)  # 由 ArtifactIndex 自己持锁，避免裸用 _conn
    except sqlite3.DatabaseError:
        return []
    records = [_row_to_record(row) for row in rows]
    return [record for record in records if record is not None]


def _call(method: str, params: Dict[str, Any]) -> Dict[str, Any]:
    from src.dual_engine.artifact_report import (
        GLOBAL_SPACE,
        ArtifactReportRefusalError,
        default_client,
    )

    try:
        return default_client().call(method, GLOBAL_SPACE, params)
    except ArtifactReportRefusalError as exc:
        if exc.reason == "artifact_report_invalid":
            raise ArtifactReportError(str(exc)) from exc
        raise


class _Encoder:
    """事实提取（非判定）：字符串身份编码为整数 id + 字符串排序 rank。

    路径/目录/执行 id/哈希原文不进 IPC；rank 保 Python 字符串排序
    语义，TS 只按 rank 排序。
    """

    def __init__(self, values: Sequence[Optional[str]]) -> None:
        self._ids: Dict[str, int] = {}
        for value in values:
            if value is not None and value not in self._ids:
                self._ids[value] = len(self._ids)
        self._ranks = {
            value: rank for rank, value in enumerate(sorted(self._ids))
        }

    def id(self, value: Optional[str]) -> Optional[int]:
        return None if value is None else self._ids[value]

    def rank(self, value: Optional[str]) -> Optional[int]:
        return None if value is None else self._ranks[value]


def latest_per_path(records: Sequence[ArtifactRecord]) -> List[ArtifactRecord]:
    """每个 ``(workspace, path)`` 只保留 ``version`` 最大的一行。

    判定唯一权威是 TS 核心 ``sidecar/src/artifact-report.ts``；
    本函数只编码事实与适配结果，核心不可用上抛（fail-closed）。
    """
    ws = _Encoder([record.workspace for record in records])
    paths = _Encoder([record.path for record in records])
    result = _call(
        "latest",
        {
            "records": [
                {
                    "ws": ws.id(record.workspace),
                    "path": paths.id(record.path),
                    "version": record.version,
                }
                for record in records
            ]
        },
    )
    return [records[int(index)] for index in result["indices"]]


# ---------------------------------------------------------------------------
# 状态 / 占用
# ---------------------------------------------------------------------------
def state_for(index: ArtifactIndex, record: ArtifactRecord) -> FileState:
    verification = index.verify(record.artifact_id)
    size: Optional[int] = None
    if verification.exists:
        try:
            size = os.path.getsize(record.abs_path)
        except OSError:
            size = None
    return FileState(
        record=record,
        status=verification.status,
        exists=verification.exists,
        size=size,
    )


def states_for_records(
    index: ArtifactIndex, records: Sequence[ArtifactRecord]
) -> List[FileState]:
    return [state_for(index, record) for record in records]


def usage(
    index: ArtifactIndex, workspace: str, *, top: int = 10
) -> UsageSummary:
    """当前工作区的磁盘占用（按目录汇总 + 最大的 N 个文件）。

    ``total_files`` 只数磁盘上真实存在的文件（同一路径多版本算一个）；
    ``index_records`` 是索引里的观测行数，用来提醒「历史版本堆积」。
    聚合判定唯一权威是 TS 核心；本函数只读索引/文件系统事实与适配。
    """
    ws = _normalize_workspace(workspace)
    records = _all_records(index, workspace=ws)
    latest = latest_per_path(records)
    states = states_for_records(index, latest)

    directories = [
        os.path.dirname(state.path) or "(根目录)" for state in states
    ]
    dir_enc = _Encoder(directories)
    path_enc = _Encoder([state.path for state in states])
    result = _call(
        "usage",
        {
            "index_records": len(records),
            "top": top,
            "latest": [
                {
                    "index": position,
                    "dir": dir_enc.id(directory),
                    "dir_rank": dir_enc.rank(directory),
                    "path_rank": path_enc.rank(state.path),
                    "exists": state.exists,
                    "size": state.size,
                }
                for position, (state, directory) in enumerate(
                    zip(states, directories, strict=True)
                )
            ],
        },
    )
    directory_names = {
        dir_enc.id(name): name for name in set(directories)
    }
    return UsageSummary(
        workspace=ws,
        total_files=int(result["total_files"]),
        total_bytes=int(result["total_bytes"]),
        index_records=int(result["index_records"]),
        missing_records=int(result["missing_records"]),
        directories=tuple(
            UsageEntry(
                directory_names[int(entry["dir"])],
                int(entry["files"]),
                int(entry["bytes"]),
            )
            for entry in result["directories"]
        ),
        largest=tuple(
            states[int(position)]
            for position in result["largest_indices"]
        ),
    )


# ---------------------------------------------------------------------------
# 清理建议
# ---------------------------------------------------------------------------
def _execution_facts(journal: Any, execution_id: str) -> Dict[str, Any]:
    """journal 事件事实提取；读不出时事件为空（核心判 unknown）。

    只认 journal 里明确的结论，不猜：没有 ``execution_completed`` /
    ``execution_cancelled`` 事件核心回 unknown。失败任务名留本地
    组装 evidence，不进 IPC。
    """
    try:
        events = journal.events(execution_id)
    except Exception:  # noqa: BLE001 - 报表不能因 journal 损坏而崩
        return {"events": [], "failed_tasks": []}
    facts: List[Dict[str, Any]] = []
    for event in events:
        payload = event.payload if isinstance(event.payload, dict) else {}
        if event.event_type == "execution_cancelled":
            kind = "cancelled"
        elif event.event_type == "execution_completed":
            kind = "completed"
        else:
            kind = "other"
        failed = payload.get("failed")
        status = payload.get("status")
        if status in ("completed", "success"):
            status_kind = str(status)
        elif isinstance(status, str):
            status_kind = "other"
        else:
            status_kind = "none"
        facts.append(
            {
                "kind": kind,
                "failed_positive": isinstance(failed, int) and failed > 0,
                "status_kind": status_kind,
            }
        )
    try:
        failed_tasks = sorted(journal.failed_task_names(execution_id))
    except Exception:  # noqa: BLE001
        failed_tasks = []
    return {"events": facts, "failed_tasks": failed_tasks}


def cleanup_suggestions(
    index: ArtifactIndex,
    workspace: str,
    *,
    journal: Any = None,
    min_versions: int = 3,
) -> List[CleanupSuggestion]:
    """生成可清理建议。

    **不删除任何东西**。四类：

    * ``failed_execution``：执行最终失败/取消，但产物还在盘上（需 journal 才能判定）；
    * ``version_pileup``：同一路径写入观测堆积，磁盘只有最新一份（裁索引，不释放磁盘）；
    * ``duplicate_content``：不同路径内容完全相同，是**唯一**能真正回收磁盘的一类；
    * ``stale_record``：记录指向的文件已不在盘上（裁索引，不释放磁盘）。

    分类判定唯一权威是 TS 核心 ``sidecar/src/artifact-report.ts``；
    本函数只读索引/文件系统/journal 事实、编码进 IPC 并组装文案，
    核心不可用上抛（fail-closed），绝不编造建议清单。
    """
    ws = _normalize_workspace(workspace)
    records = _all_records(index, workspace=ws)
    latest = latest_per_path(records)
    record_index = {
        record.artifact_id: position
        for position, record in enumerate(records)
    }
    states = states_for_records(index, latest)

    path_enc = _Encoder([record.path for record in records])
    exec_enc = _Encoder([record.execution_id for record in records])
    hash_enc = _Encoder([record.content_sha256 for record in records])

    executions: List[Dict[str, Any]] = []
    failed_tasks_by_execution: Dict[str, List[str]] = {}
    if journal is not None:
        seen: List[str] = []
        for state in states:
            execution_id = state.record.execution_id
            if execution_id and state.exists and execution_id not in seen:
                seen.append(execution_id)
        for execution_id in seen:
            facts = _execution_facts(journal, execution_id)
            failed_tasks_by_execution[execution_id] = facts["failed_tasks"]
            executions.append(
                {
                    "execution": exec_enc.id(execution_id),
                    "events": facts["events"],
                }
            )

    result = _call(
        "cleanup",
        {
            "min_versions": min_versions,
            "journal": journal is not None,
            "records": [
                {
                    "path": path_enc.id(record.path),
                    "path_rank": path_enc.rank(record.path),
                    "version": record.version,
                    "execution": exec_enc.id(record.execution_id),
                    "execution_rank": exec_enc.rank(record.execution_id),
                    "hash": hash_enc.id(record.content_sha256),
                    "hash_rank": hash_enc.rank(record.content_sha256),
                }
                for record in records
            ],
            "latest": [
                {
                    "index": record_index[state.record.artifact_id],
                    "path": path_enc.id(state.path),
                    "path_rank": path_enc.rank(state.path),
                    "version": state.record.version,
                    "execution": exec_enc.id(state.record.execution_id),
                    "exists": state.exists,
                    "size": state.size,
                    "status": state.status,
                }
                for state in states
            ],
            "executions": executions,
        },
    )

    state_by_record = {
        record_index[state.record.artifact_id]: state for state in states
    }
    suggestions: List[CleanupSuggestion] = []
    for item in result["suggestions"]:
        kind = str(item["kind"])
        indices = [int(position) for position in item["record_indices"]]
        reclaimable = int(item["reclaimable_bytes"])
        if kind == "failed_execution":
            kept = [state_by_record[position] for position in indices]
            outcome = str(item["outcome"])
            label = "失败" if outcome == "failed" else "已取消"
            execution_id = kept[0].record.execution_id
            failed = failed_tasks_by_execution.get(
                str(execution_id), []
            )
            suggestions.append(
                CleanupSuggestion(
                    kind=kind,
                    title=f"{label}执行留下的产物",
                    paths=tuple(state.path for state in kept),
                    reclaimable_bytes=reclaimable,
                    action=(
                        "人工确认后删除这些文件（它们属于一次没有成功收尾的执行）；"
                        "删除前请确认没有别的产物依赖它们"
                    ),
                    evidence={
                        "execution_id": execution_id,
                        "goal_id": kept[0].record.goal_id,
                        "outcome": outcome,
                        "failed_tasks": failed,
                        "files": int(item["files"]),
                    },
                )
            )
        elif kind == "version_pileup":
            path = records[indices[0]].path
            versions = int(item["versions"])
            suggestions.append(
                CleanupSuggestion(
                    kind=kind,
                    title="同一路径的历史版本堆积",
                    paths=(path,),
                    reclaimable_bytes=reclaimable,
                    action=(
                        f"索引里有 {versions} 条写入观测；磁盘只保留最新一份，"
                        "裁剪旧观测不会释放磁盘空间（旧内容已被覆盖）"
                    ),
                    evidence={
                        "versions": versions,
                        "latest_version": int(item["latest_version"]),
                        "latest_status": item["latest_status"],
                        "latest_size": item["latest_size"],
                    },
                )
            )
        elif kind == "duplicate_content":
            group = [state_by_record[position] for position in indices]
            keep = state_by_record[int(item["keep_index"])]
            suggestions.append(
                CleanupSuggestion(
                    kind=kind,
                    title="不同路径内容完全相同",
                    paths=tuple(state.path for state in group),
                    reclaimable_bytes=reclaimable,
                    action=(
                        f"确认这些文件用途相同后，保留 {keep.path}，"
                        f"删除其余 {len(group) - 1} 份可回收磁盘"
                    ),
                    evidence={
                        "sha256": keep.record.content_sha256,
                        "files": int(item["files"]),
                        "size_each": item["size_each"],
                        "keep": keep.path,
                    },
                )
            )
        elif kind == "stale_record":
            stale = [state_by_record[position] for position in indices]
            suggestions.append(
                CleanupSuggestion(
                    kind=kind,
                    title="索引记录指向的文件已不存在",
                    paths=tuple(state.path for state in stale),
                    reclaimable_bytes=reclaimable,
                    action=(
                        "这些文件已被外部删除；索引行可以裁剪，磁盘无可回收"
                        "（裁剪前请确认不是被移动到别处）"
                    ),
                    evidence={
                        "records": int(item["records"]),
                        "statuses": list(item["statuses"]),
                    },
                )
            )
        else:  # 核心只回四类；未知类 fail-closed 不编造文案
            raise ArtifactReportError(f"未知清理建议类：{kind}")
    return suggestions
