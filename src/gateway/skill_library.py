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

判定唯一权威是 TS 核心 ``skill.library``
（sidecar/src/skill-library-judgement.ts，双引擎 226 批 A）：
展示分类槽位、筛选纳入、分类聚合、版本段比较与目录安装状态
合并全归 TS；本模块只按旧序探针并提取 typed facts（真值/等值
布尔、不透明身份索引与排序 rank、版本段十进制文本），技能名/
说明/作者/分类/能力/路径/id 原文不进 IPC、本地回填。核心不可用
抛错 fail-closed，绝不编造目录判定。resolved_tier（技能沙箱同用）
与严格版本解析（packaging.Version 权威）留 Python 探针。

一键安装不在这里另起通道：目录面安装直接调
``skill_packages.install_from_path``，语义与聊天/HTTP 安装完全一致
（装后未启用、首跑仍走审批）。
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional

from ..common.filter_value import enum_filter
from ..common.query_text import fold_query, fold_text
from .skill_import import SOURCE_TIERS, parse_strict_version, resolve_source_tier
from .skill_runtime import audit_dir, data_root, iter_audit_lines
from .skill_store import SkillStore


def catalog_dir() -> str:
    """本地技能库目录：库里可装的包就放在这里（目录或 .zip）。"""
    override = os.environ.get("JARVIS_SKILL_CATALOG_DIR")
    # catalog-check-d: whitespace/control env is not a directory;
    # fall back to the default instead of scanning a bogus path.
    if override and override.strip() and all(
            ord(c) >= 32 for c in override):
        return override.strip()
    return os.path.join(data_root(), "skill_catalog")


def resolved_tier(record: Dict[str, Any]) -> str:
    """一条记录的最终来源分级（含旧记录无字段时的保守兜底）。"""
    # catalog-check-d: container fields never ride as repr and a
    # non-dict record reads the conservative default tier.
    from ..common.catalog_value import label_or_empty
    if not isinstance(record, dict):
        record = {}
    return resolve_source_tier(
        label_or_empty(record.get("source_tier"), 64),
        record_source=label_or_empty(record.get("source"), 64),
    )


def _judge(params: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.skill_value import library_verdict_or_none
    from src.dual_engine.skill_library_judgement import (
        GLOBAL_SPACE,
        SkillLibraryContractError,
        judge,
    )

    # skill-check-b: verdict backfill was unjudged
    # (include=["false"] included, category count 999 and
    # cmp=999 faked, garbage slot read general). Only the
    # exact TS shape consistent with the staged facts
    # passes; garbage fails closed.
    verdict = library_verdict_or_none(
        judge("skill_library", GLOBAL_SPACE, params), params)
    if verdict is None:
        raise SkillLibraryContractError(
            "skill library core refused: malformed verdict")
    return verdict


def _display_probe(record: Dict[str, Any]) -> Dict[str, Any]:
    """旧序探针：分类文本，非空即停；否则能力表与首能力。"""
    category_text = str(record.get("category") or "").strip()
    if category_text:
        return {
            "category_text": category_text,
            "category_nonempty": True,
            "caps_present": None,
            "cap_text": None,
        }
    caps = record.get("capabilities") or []
    if caps:
        return {
            "category_text": category_text,
            "category_nonempty": False,
            "caps_present": True,
            "cap_text": str(caps[0]),
        }
    return {
        "category_text": category_text,
        "category_nonempty": False,
        "caps_present": False,
        "cap_text": None,
    }


def _display_text(probe: Dict[str, Any]) -> str:
    """探针槽位文本本地回填（判定在 TS，此处只供等值/干草堆探针）。"""
    if probe["category_nonempty"]:
        return probe["category_text"]
    if probe["caps_present"]:
        return probe["cap_text"]
    return "general"


def _segment_facts(installed: Any, available: Any):
    """严格版本解析探针（packaging 权威）-> 段十进制文本事实。"""
    left = parse_strict_version(installed or "")
    right = parse_strict_version(available or "")
    return (
        [str(part) for part in left.release] if left is not None else None,
        [str(part) for part in right.release] if right is not None else None,
    )


def display_category(record: Dict[str, Any]) -> str:
    """展示分类：记录分类优先，其次第一个能力名，最后 general。"""
    probe = _display_probe(record)
    verdict = _judge({
        "phase": "display_category",
        "category_nonempty": probe["category_nonempty"],
        "caps_present": probe["caps_present"],
    })
    slot = verdict["slot"]
    if slot == "category":
        return probe["category_text"]
    if slot == "capability":
        return probe["cap_text"]
    return "general"


def filter_records(
    records: List[Dict[str, Any]],
    *,
    q: str = "",
    category: str = "",
    source_tier: str = "",
) -> List[Dict[str, Any]]:
    """技能库筛选：关键词（名/说明/作者/能力/分类）+ 分类 + 来源分级。"""
    needle = fold_query(q)
    want_cat = fold_query(category)
    # enum-check: unknown source_tier used to read as a silent
    # empty list; judgement via filter_value.enum_filter.
    # Empty/whitespace = no filter.  Category stays open vocab.
    want_tier = enum_filter(source_tier, SOURCE_TIERS) or ""
    kept_records: List[Dict[str, Any]] = []
    rows: List[Dict[str, Any]] = []
    for record in records:
        row: Dict[str, Any] = {
            "tier_match": None,
            "category_nonempty": None,
            "caps_present": None,
            "category_eq": None,
            "cap_eq": None,
            "general_eq": None,
            "needle_match": None,
        }
        keep = True
        if want_tier:
            row["tier_match"] = resolved_tier(record) == want_tier
            keep = row["tier_match"]
        if keep and want_cat:
            probe = _display_probe(record)
            row["category_nonempty"] = probe["category_nonempty"]
            row["caps_present"] = probe["caps_present"]
            if probe["category_nonempty"]:
                row["category_eq"] = (
                    fold_text(probe["category_text"]) == want_cat)
                keep = row["category_eq"]
            elif probe["caps_present"]:
                row["cap_eq"] = fold_text(probe["cap_text"]) == want_cat
                keep = row["cap_eq"]
            else:
                row["general_eq"] = fold_text("general") == want_cat
                keep = row["general_eq"]
        if keep and needle:
            haystack = " ".join(
                [
                    str(record.get("name") or ""),
                    str(record.get("description") or ""),
                    str(record.get("author") or ""),
                    _display_text(_display_probe(record)),
                    " ".join(str(c) for c in (record.get("capabilities") or [])),
                ]
            )
            row["needle_match"] = needle in fold_text(haystack)
        kept_records.append(record)
        rows.append(row)
    verdict = _judge({
        "phase": "filter",
        "want_tier": bool(want_tier),
        "want_cat": bool(want_cat),
        "needle": bool(needle),
        "rows": rows,
    })
    return [
        record
        for record, include in zip(kept_records, verdict["include"], strict=True)
        if include
    ]


def list_categories(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """分类面：每个分类下有多少技能（按展示分类聚合）。"""
    texts: List[str] = []
    identity: Dict[str, int] = {}

    def ident(text: str) -> int:
        if text not in identity:
            identity[text] = len(texts)
            texts.append(text)
        return identity[text]

    general_id = ident("general")
    rows: List[Dict[str, Any]] = []
    for record in records:
        # 旧序：counts.get 的展示探针先行，赋值键探针随后。
        first = _display_probe(record)
        second = _display_probe(record)
        facts = []
        for probe in (first, second):
            facts.append({
                "category_nonempty": probe["category_nonempty"],
                "caps_present": probe["caps_present"],
                "category_id": ident(probe["category_text"]),
                "cap_id": (
                    ident(probe["cap_text"])
                    if probe["cap_text"] is not None else -1
                ),
                "general_id": general_id,
            })
        rows.append({"first": facts[0], "second": facts[1]})
    ranks = [0] * len(texts)
    for rank, index in enumerate(
            sorted(range(len(texts)), key=texts.__getitem__)):
        ranks[index] = rank
    verdict = _judge({
        "phase": "categories",
        "rows": rows,
        "ranks": ranks,
    })
    return [
        {"category": texts[item["id"]], "count": item["count"]}
        for item in verdict["categories"]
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
            if not isinstance(summary, dict):
                raise TypeError("inspect summary is not a dict")
            # Shape judgement via src.common.catalog_value
            # (catalog-check 20261226): list fields never ride as
            # repr, "false" never reads as has_scripts, a bare
            # entrypoints string is not an entrypoint list.
            from src.common.catalog_value import (
                capabilities_or_none,
                enabled_or_false,
                label_or_empty,
            )

            raw_entrypoints = summary.get("entrypoints")
            entrypoints = capabilities_or_none(
                raw_entrypoints
                if isinstance(raw_entrypoints, (list, tuple)) else None)
            row.update(
                {
                    "name": label_or_empty(summary.get("name")),
                    "version": label_or_empty(summary.get("version"), 64),
                    "author": label_or_empty(summary.get("author")),
                    "description": label_or_empty(
                        summary.get("description"), 2000),
                    "source_tier": label_or_empty(
                        summary.get("source_tier"), 64) or "third_party",
                    "category": label_or_empty(summary.get("category")),
                    "has_scripts": enabled_or_false(
                        summary.get("has_scripts")),
                    "entrypoints": entrypoints or [],
                    "error": "",
                }
            )
        except Exception as exc:  # noqa: BLE001 - 坏包也要在目录里露面
            row.update(
                {
                    "name": name,
                    "version": "",
                    "error": type(exc).__name__,  # catalog-check-d: no exc text ride
                }
            )
        entries.append(row)
    return entries


def compare_versions(installed: str, available: str) -> Optional[int]:
    """-1/0/1 比较；任一版本缺失或不可解析返回 None（不猜）。"""
    left, right = _segment_facts(installed, available)
    verdict = _judge({
        "phase": "compare_versions",
        "left": left,
        "right": right,
    })
    return verdict["cmp"]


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
    if not isinstance(records, (list, tuple)):
        records = []
    identity: Dict[str, int] = {}

    def ident(text: str) -> int:
        if text not in identity:
            identity[text] = len(identity)
        return identity[text]

    # Shape judgement via src.common.catalog_value (catalog-check
    # 20261226): non-dict / nameless records never match a catalog
    # entry (an empty name must not read as installed), duplicate
    # names first record wins.
    from src.common.catalog_value import label_or_empty

    record_rows: List[Dict[str, Any]] = []
    record_name_ids: List[int] = []
    by_name: Dict[str, Dict[str, Any]] = {}
    for record in records:
        if not isinstance(record, dict):
            continue
        name_key = label_or_empty(record.get("name")).casefold()
        if not name_key or name_key in by_name:
            continue
        record_name_ids.append(ident(name_key))
        by_name[name_key] = record
        record_rows.append(record)
    rows: List[Dict[str, Any]] = []
    copies: List[Dict[str, Any]] = []
    refills: List[Dict[str, Any]] = []
    for entry in scan_catalog():
        row = dict(entry)
        name_key = label_or_empty(entry.get("name")).casefold()
        installed = by_name.get(name_key) if name_key else None
        refill: Dict[str, Any] = {}
        left = right = None
        if installed is not None:
            refill["skill_id"] = label_or_empty(
                installed.get("id")) or None
            refill["installed_version"] = label_or_empty(
                installed.get("version"), 64)
            left, right = _segment_facts(
                refill["installed_version"],
                entry.get("version") or "",
            )
        copies.append(row)
        refills.append(refill)
        rows.append({
            "name_id": ident(name_key),
            "left": left,
            "right": right,
        })
    verdict = _judge({
        "phase": "catalog",
        "record_name_ids": record_name_ids,
        "rows": rows,
    })
    out: List[Dict[str, Any]] = []
    for row, refill, plan in zip(copies, refills, verdict["rows"], strict=True):
        if plan["record_index"] < 0:
            row["installed"] = False
            row["installed_version"] = ""
            row["update_status"] = plan["update_status"]
        else:
            row["installed"] = True
            row["skill_id"] = refill["skill_id"]
            row["installed_version"] = refill["installed_version"]
            row["update_status"] = plan["update_status"]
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
            name for name in os.listdir(root)
            if name.startswith("audit-") and name.endswith(".jsonl")
        )
    for name in files:
        path = os.path.join(root, name)
        try:
            with open(path, "r", encoding="utf-8") as handle:
                # 流式逐行（超长行读作坏 JSON 行）：整份 readlines()
                # 与 outcomes 双份驻留，历史越久内存翻倍越狠。
                for line in iter_audit_lines(handle):
                    if line is None:
                        outcomes.append(_JSON_ERROR)
                        continue
                    try:
                        outcomes.append(json.loads(line))
                    except json.JSONDecodeError:
                        outcomes.append(_JSON_ERROR)
        except OSError:
            continue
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
