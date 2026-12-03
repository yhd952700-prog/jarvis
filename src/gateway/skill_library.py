"""技能库数据面（S3-3：机主自用技能库，不是公开市场）。

在既有 V7 技能包体系上补四件数据面的事，全部只读或走既有安装通道：

1. **分类 / 搜索**：记录上的 ``category`` + ``source_tier`` 两个字段
   （``skill_import`` 解析、``skill_store`` 落盘）在这里收敛成展示口径，
   并提供纯函数筛选，HTTP 列表与目录面共用一份语义。
2. **本地目录（catalog）**：机主把技能包（目录或 .zip）放进本地目录
   ``<data>/skill_catalog/``（可用 ``JARVIS_SKILL_CATALOG_DIR`` 覆盖），
   这里扫描并用既有 ``inspect_path`` 预览解析——目录就是「库里有什么」，
   不连任何远程市场，不虚构远程版本。
3. **更新提醒**：已装版本 vs 本地目录里同名包的版本，目录版本更高才
   标 ``update_available``；版本无法比较时如实标 ``unknown``，不猜。
4. **用量统计**：数据源是运行时审计日志（``skill_runtime`` 的
   audit-*.jsonl：start / finish / approval_requested 事件），按技能聚合
   运行次数、成功/失败、最近运行与待审批数。不另建计数器，审计缺失
   就返回空聚合，不编造数字。

一键安装不在这里另起通道：目录面安装直接调
``skill_packages.install_from_path``，语义与聊天/HTTP 安装完全一致
（装后未启用、首跑仍走审批）。
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional

from .skill_import import parse_version_parts, resolve_source_tier
from .skill_runtime import audit_dir, data_root
from .skill_store import SkillStore


def catalog_dir() -> str:
    """本地技能库目录：库里可装的包就放在这里（目录或 .zip）。"""
    override = os.environ.get("JARVIS_SKILL_CATALOG_DIR")
    if override:
        return override
    return os.path.join(data_root(), "skill_catalog")


def resolved_tier(record: Dict[str, Any]) -> str:
    """一条记录的最终来源分级（含旧记录无字段时的保守兜底）。"""
    return resolve_source_tier(
        str(record.get("source_tier") or ""),
        record_source=str(record.get("source") or ""),
    )


def display_category(record: Dict[str, Any]) -> str:
    """展示分类：记录分类优先，其次第一个能力名，最后 general。"""
    category = str(record.get("category") or "").strip()
    if category:
        return category
    caps = record.get("capabilities") or []
    if caps:
        return str(caps[0])
    return "general"


def filter_records(
    records: List[Dict[str, Any]],
    *,
    q: str = "",
    category: str = "",
    source_tier: str = "",
) -> List[Dict[str, Any]]:
    """技能库筛选：关键词（名/说明/作者/能力/分类）+ 分类 + 来源分级。"""
    needle = (q or "").strip().casefold()
    want_cat = (category or "").strip().casefold()
    want_tier = (source_tier or "").strip().lower()
    out: List[Dict[str, Any]] = []
    for record in records:
        if want_tier and resolved_tier(record) != want_tier:
            continue
        if want_cat and display_category(record).casefold() != want_cat:
            continue
        if needle:
            haystack = " ".join(
                [
                    str(record.get("name") or ""),
                    str(record.get("description") or ""),
                    str(record.get("author") or ""),
                    display_category(record),
                    " ".join(str(c) for c in (record.get("capabilities") or [])),
                ]
            ).casefold()
            if needle not in haystack:
                continue
        out.append(record)
    return out


def list_categories(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """分类面：每个分类下有多少技能（按展示分类聚合）。"""
    counts: Dict[str, int] = {}
    for record in records:
        counts[display_category(record)] = counts.get(display_category(record), 0) + 1
    return [
        {"category": name, "count": counts[name]} for name in sorted(counts)
    ]


# ---------------------------------------------------------------------- #
# 本地目录扫描与更新提醒
# ---------------------------------------------------------------------- #
def scan_catalog() -> List[Dict[str, Any]]:
    """扫描本地目录，返回可装包清单（解析失败的条目如实带 error，不丢弃）。"""
    from .skill_packages import inspect_path  # 延迟导入避免环

    root = catalog_dir()
    entries: List[Dict[str, Any]] = []
    if not os.path.isdir(root):
        return entries
    for name in sorted(os.listdir(root)):
        path = os.path.join(root, name)
        if os.path.isdir(path):
            kind = "directory"
        elif name.lower().endswith(".zip"):
            kind = "zip"
        else:
            continue
        row: Dict[str, Any] = {"path": path, "kind": kind}
        try:
            summary = inspect_path(path)
            row.update(
                {
                    "name": summary.get("name") or "",
                    "version": summary.get("version") or "",
                    "author": summary.get("author") or "",
                    "description": summary.get("description") or "",
                    "source_tier": summary.get("source_tier") or "third_party",
                    "category": summary.get("category") or "",
                    "has_scripts": bool(summary.get("has_scripts")),
                    "entrypoints": summary.get("entrypoints") or [],
                    "error": "",
                }
            )
        except Exception as exc:  # noqa: BLE001 - 坏包也要在目录里露面
            row.update(
                {
                    "name": name,
                    "version": "",
                    "error": f"{type(exc).__name__}: {exc}",
                }
            )
        entries.append(row)
    return entries


def compare_versions(installed: str, available: str) -> Optional[int]:
    """-1/0/1 比较；任一版本缺失或不可解析返回 None（不猜）。"""
    left = parse_version_parts(installed or "")
    right = parse_version_parts(available or "")
    if left is None or right is None:
        return None
    width = max(len(left), len(right))
    left += (0,) * (width - len(left))
    right += (0,) * (width - len(right))
    return (left > right) - (left < right)


def catalog_with_install_state(
    records: Optional[List[Dict[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    """目录条目 + 安装状态合并：这是「更新提醒」的数据面。

    ``update_status``: ``not_installed`` / ``current``（版本一致或目录
    版本更旧）/ ``update_available``（目录版本更高）/ ``unknown``
    （版本缺失或不可比较，如实标注，不当作有更新）。
    """
    if records is None:
        records = SkillStore().list_records()
    by_name = {
        str(r.get("name") or "").casefold(): r for r in records
    }
    out: List[Dict[str, Any]] = []
    for entry in scan_catalog():
        row = dict(entry)
        installed = by_name.get(str(entry.get("name") or "").casefold())
        if installed is None:
            row["installed"] = False
            row["installed_version"] = ""
            row["update_status"] = "not_installed"
        else:
            row["installed"] = True
            row["skill_id"] = installed.get("id")
            row["installed_version"] = str(installed.get("version") or "")
            cmp = compare_versions(row["installed_version"], entry.get("version") or "")
            if cmp is None:
                row["update_status"] = "unknown"
            elif cmp < 0:
                row["update_status"] = "update_available"
            else:
                row["update_status"] = "current"
        out.append(row)
    return out


# ---------------------------------------------------------------------- #
# 用量统计（数据源：运行时审计日志）
# ---------------------------------------------------------------------- #
def usage_stats() -> Dict[str, Any]:
    """按技能聚合审计日志，返回用量面。审计目录不存在时返回空聚合。"""
    per_skill: Dict[str, Dict[str, Any]] = {}
    root = audit_dir()
    files: List[str] = []
    if os.path.isdir(root):
        files = sorted(
            name for name in os.listdir(root) if name.startswith("audit-")
        )
    for name in files:
        path = os.path.join(root, name)
        try:
            with open(path, "r", encoding="utf-8") as handle:
                lines = handle.readlines()
        except OSError:
            continue
        for line in lines:
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            skill_id = str(row.get("skill_id") or "")
            if not skill_id:
                continue
            bucket = per_skill.setdefault(
                skill_id,
                {
                    "skill_id": skill_id,
                    "skill_name": row.get("skill_name") or "",
                    "runs_started": 0,
                    "runs_finished": 0,
                    "runs_ok": 0,
                    "runs_failed": 0,
                    "approval_requests": 0,
                    "last_run_at": "",
                    "last_status": "",
                },
            )
            event = str(row.get("event") or "")
            ts = str(row.get("ts") or "")
            if event == "start":
                bucket["runs_started"] += 1
                if ts >= bucket["last_run_at"]:
                    bucket["last_run_at"] = ts
            elif event == "finish":
                bucket["runs_finished"] += 1
                status = str(row.get("status") or "")
                if status == "ok":
                    bucket["runs_ok"] += 1
                else:
                    bucket["runs_failed"] += 1
                if ts >= bucket["last_run_at"]:
                    bucket["last_run_at"] = ts
                    bucket["last_status"] = status
            elif event == "approval_requested":
                bucket["approval_requests"] += 1
    skills = sorted(
        per_skill.values(), key=lambda b: (-b["runs_started"], b["skill_id"])
    )
    return {
        "source": "skill_runtime audit jsonl (start/finish/approval_requested)",
        "total_runs_started": sum(b["runs_started"] for b in skills),
        "total_runs_finished": sum(b["runs_finished"] for b in skills),
        "skills": skills,
    }


__all__ = [
    "catalog_dir",
    "catalog_with_install_state",
    "compare_versions",
    "display_category",
    "filter_records",
    "list_categories",
    "resolved_tier",
    "scan_catalog",
    "usage_stats",
]
