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

from .skill_import import parse_strict_version, resolve_source_tier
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
    left = parse_strict_version(installed or "")
    right = parse_strict_version(available or "")
    if left is None or right is None:
        return None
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
_JSON_ERROR = object()


def usage_stats() -> dict[str, Any]:
    """按技能聚合审计日志，返回用量面。审计目录不存在时返回空聚合。

    聚合判定唯一权威是 TS 核心 ``skill.usage``
    （sidecar/src/skill-usage.ts，双引擎 102 批 A）：计数、
    ok/failed、last_run_at/last_status 条件更新、未知事件
    建桶、空 skill/坏 JSON 行跳过、非 dict 行旧
    AttributeError 序、排序与总计全归 TS；本模块只读审计
    文件、编码 typed facts（行类别/技能不透明索引与排序
    rank/事件类别/status_ok/ts 排序 rank），skill_id/
    skill_name/status 原文不进 IPC、本地回填。核心不可用
    抛 RuntimeError fail-closed，绝不编造用量。
    """
    outcomes: list[Any] = []
    root = audit_dir()
    files: list[str] = []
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
                outcomes.append(json.loads(line))
            except json.JSONDecodeError:
                outcomes.append(_JSON_ERROR)
    return _aggregate_usage_rows(outcomes)


def _aggregate_usage_rows(outcomes: list[Any]) -> dict[str, Any]:
    """编码审计行事实调 TS 核心聚合，本地回填 id/名称/状态。"""
    skill_ids: list[str] = []
    skill_index: dict[str, int] = {}
    row_skill: list[str] = []
    ts_values: list[str] = []
    for row in outcomes:
        if not isinstance(row, dict):
            row_skill.append("")
            continue
        skill_id = str(row.get("skill_id") or "")
        row_skill.append(skill_id)
        if skill_id:
            if skill_id not in skill_index:
                skill_index[skill_id] = len(skill_ids)
                skill_ids.append(skill_id)
            ts_values.append(str(row.get("ts") or ""))
    skill_order = {
        skill_id: rank for rank, skill_id in enumerate(sorted(skill_ids))
    }
    ts_rank = {ts: rank for rank, ts in enumerate(sorted(set(ts_values)))}
    facts: list[dict[str, Any]] = []
    for row, skill_id in zip(outcomes, row_skill, strict=True):
        if row is _JSON_ERROR:
            facts.append({"kind": "skip"})
        elif not isinstance(row, dict):
            facts.append({"kind": "error", "code": "attribute"})
        elif not skill_id:
            facts.append({
                "kind": "row", "skill": -1, "skill_order": -1,
                "event": "other", "status_ok": False, "ts_rank": -1,
            })
        else:
            event = str(row.get("event") or "")
            facts.append({
                "kind": "row",
                "skill": skill_index[skill_id],
                "skill_order": skill_order[skill_id],
                "event": event if event in (
                    "start", "finish", "approval_requested") else "other",
                "status_ok": str(row.get("status") or "") == "ok",
                "ts_rank": ts_rank[str(row.get("ts") or "")],
            })
    from src.dual_engine import skill_usage as _core

    try:
        verdict = _core.default_client().call(
            "aggregate", _core.GLOBAL_SPACE, {"rows": facts})
    except Exception as exc:  # noqa: BLE001 - fail closed, never fabricate
        raise RuntimeError(
            f"skill usage core unavailable: {exc}") from exc
    if not isinstance(verdict, dict):
        raise RuntimeError("skill usage core unavailable: bad verdict")
    error = verdict.get("error")
    if error:
        # Old judgement: a non-dict JSON row raised AttributeError
        # at row.get(...) in sequence.
        bad = outcomes[int(error["row_index"])]
        raise AttributeError(
            f"'{type(bad).__name__}' object has no attribute 'get'")
    skills: list[dict[str, Any]] = []
    for bucket in verdict.get("skills") or []:
        first = outcomes[int(bucket["first_row"])]
        last_run_row = int(bucket["last_run_row"])
        last_status_row = int(bucket["last_status_row"])
        skills.append({
            "skill_id": skill_ids[int(bucket["skill"])],
            "skill_name": first.get("skill_name") or "",
            "runs_started": int(bucket["runs_started"]),
            "runs_finished": int(bucket["runs_finished"]),
            "runs_ok": int(bucket["runs_ok"]),
            "runs_failed": int(bucket["runs_failed"]),
            "approval_requests": int(bucket["approval_requests"]),
            "last_run_at": (
                str(outcomes[last_run_row].get("ts") or "")
                if last_run_row >= 0 else ""),
            "last_status": (
                str(outcomes[last_status_row].get("status") or "")
                if last_status_row >= 0 else ""),
        })
    return {
        "source": "skill_runtime audit jsonl (start/finish/approval_requested)",
        "total_runs_started": int(verdict["total_runs_started"]),
        "total_runs_finished": int(verdict["total_runs_finished"]),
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
