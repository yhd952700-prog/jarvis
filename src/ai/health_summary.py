"""个人健康数据汇总一期（九能力审计 2026-12-21，组3裁定）。

真空白面。规范形借 Open mHealth/IEEE 1752.1 字段语义（Apache-2.0，
只借 schema 形不引 Java 工具链）；导出形 FHIR R4 Observation
（未过官方校验器，如实标注不宣称合规）。一期文件导入 CSV +
手工录入，非实时、不假装连手表。默认本地、个人 Space 隔离、
Bot 默认不可读（本模块不提供 Bot 面）；只汇总呈现，不诊断、
不用药建议。导入去重键含来源哈希，删除真删。
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import threading
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4

_lock = threading.Lock()
METRICS = {  # metric -> (unit, LOINC)
    "step_count": ("count", "55423-8"),
    "heart_rate": ("bpm", "8867-4"),
    "sleep_hours": ("h", "93832-4"),
    "body_weight": ("kg", "29463-7"),
}
DISCLAIMER = "仅汇总呈现，非医疗器械，不做诊断或用药建议。"


class HealthError(ValueError):
    pass


def _space(space_id: Any) -> str:
    from src.common.summary_value import summary_space

    space = summary_space(space_id)
    if space is None:
        raise HealthError("必须带 space_id（个人 Space 隔离，fail-closed）")
    return space


def _path(path):
    if path is not None:
        return Path(path)
    from src.common.data_paths import workspace_store_path
    return Path(workspace_store_path(
        "health-points.json", env_var="JARVIS_HEALTH_STORE"))


def _load(path):
    """读账本：不存在=空账本；损坏/形状非法 fail-closed。

    旧实现吞一切异常回空账本，下一次写入即整份覆盖损坏文件、
    历史静默全丢（2026-12-25 账本锁残留核查）。现在抛
    HealthError 且原文件保留待人工恢复，绝不冒充空账本。
    """
    from src.common.atomic_write import read_text_with_retry

    target = _path(path)
    try:
        text = read_text_with_retry(target)
    except FileNotFoundError:
        return {"points": []}
    except (OSError, UnicodeDecodeError) as exc:
        raise HealthError(
            f"健康账本不可读（{type(exc).__name__}），已停止操作，"
            "原文件保留。") from exc

    def _no_duplicate_keys(pairs):
        # Duplicate keys last-won: a second "points" silently
        # replaced the ledger (summary-check-e).
        out = {}
        for key, value in pairs:
            if key in out:
                raise ValueError(f"duplicate key {key!r}")
            out[key] = value
        return out

    try:
        raw = json.loads(text, object_pairs_hook=_no_duplicate_keys)
    except ValueError as exc:
        raise HealthError(
            "健康账本已损坏（JSON 无法解析），已停止操作，"
            "原文件保留待恢复。") from exc
    if not isinstance(raw, dict):
        raise HealthError("健康账本已损坏（根节点不是对象），原文件保留。")
    if not isinstance(raw.setdefault("points", []), list):
        raise HealthError("健康账本已损坏（points 形状非法），原文件保留。")
    return raw


def _txn(path=None):
    """账本写事务：进程内锁 + 跨进程文件锁，_load/_save 须在内。"""
    from src.common.atomic_write import json_ledger_write_txn

    return json_ledger_write_txn(
        _path(path), lock=_lock, description="健康账本")


def _save(state, path):
    from src.common.atomic_write import atomic_write_json
    atomic_write_json(_path(path), state)


def add_point(*, space_id: str, metric: str, value: float,
              recorded_at: str, source: str = "manual",
              path: Optional[Path] = None) -> Dict[str, Any]:
    from src.common.summary_value import (
        summary_metric, summary_number, summary_point,
        summary_recorded_at, summary_source)

    space = _space(space_id)
    metric = summary_metric(metric, METRICS)
    if metric is None:
        raise HealthError(f"未知指标，支持 {sorted(METRICS)}")
    number = summary_number(value)
    if number is None:
        raise HealthError("value 须有限数字")
    recorded = summary_recorded_at(recorded_at)
    if recorded is None:
        raise HealthError("recorded_at 须 ISO 日期")
    label = summary_source(source)
    if label is None:
        raise HealthError("source 须文本标签")
    unit, _ = METRICS[metric]
    key = hashlib.sha256(
        f"{space}|{metric}|{recorded}|{number!r}|{label}".encode()
    ).hexdigest()
    point = {"id": uuid4().hex[:12], "space_id": space,
             "metric": metric, "value": number, "unit": unit,
             "recorded_at": recorded, "source": label,
             "dedupe_key": key}
    with _txn(path):
        state = _load(path)
        for row in state["points"]:
            if not isinstance(row, dict):
                continue
            if row.get("dedupe_key") == key:
                return {**point, "duplicate": True}
            cleaned = summary_point(row, METRICS)
            if cleaned is not None and cleaned == {
                    k: point[k] for k in
                    ("space_id", "metric", "value", "unit",
                     "recorded_at", "source")}:
                return {**point, "duplicate": True}
        state["points"].append(point)
        _save(state, path)
    return dict(point)


def import_csv(*, space_id: str, csv_text: str,
               source: str = "csv-import",
               path: Optional[Path] = None) -> Dict[str, Any]:
    """CSV 列：metric,value,recorded_at。坏行计数不静默吞。"""
    from src.common.summary_value import summary_source

    space = _space(space_id)
    if not isinstance(csv_text, str):
        raise HealthError("csv_text 须文本")
    label = summary_source(source)
    if label is None:
        raise HealthError("source 须文本标签")
    added = duplicates = rejected = 0
    for row in csv.DictReader(io.StringIO(csv_text)):
        try:
            r = add_point(space_id=space, metric=(row.get("metric") or "").strip(),
                          value=float(row.get("value")),
                          recorded_at=(row.get("recorded_at") or "").strip(),
                          source=label, path=path)
        except Exception:
            rejected += 1
            continue
        if r.get("duplicate"):
            duplicates += 1
        else:
            added += 1
    return {"added": added, "duplicates": duplicates,
            "rejected": rejected, "source": label}


def daily_summary(*, space_id: str, metric: str,
                  path: Optional[Path] = None) -> Dict[str, Any]:
    from src.common.summary_value import summary_metric, summary_point

    space = _space(space_id)
    metric = summary_metric(metric, METRICS)
    if metric is None:
        raise HealthError("未知指标")
    by_day: Dict[str, List[float]] = defaultdict(list)
    for row in _load(path)["points"]:
        point = summary_point(row, METRICS)
        if point is not None and point["space_id"] == space \
                and point["metric"] == metric:
            by_day[point["recorded_at"][:10]].append(point["value"])
    days = [{"date": d, "count": len(v), "total": round(sum(v), 3),
             "average": round(sum(v) / len(v), 3)}
            for d, v in sorted(by_day.items())]
    return {"metric": metric, "unit": METRICS[metric][0],
            "days": days, "disclaimer": DISCLAIMER}


def export_fhir(*, space_id: str,
                path: Optional[Path] = None) -> Dict[str, Any]:
    from src.common.summary_value import summary_point

    space = _space(space_id)
    entries = []
    for row in _load(path)["points"]:
        point = summary_point(row, METRICS)
        if point is None or point["space_id"] != space:
            continue
        _, loinc = METRICS[point["metric"]]
        entries.append({"resourceType": "Observation", "status": "final",
                        "code": {"coding": [{"system": "http://loinc.org",
                                             "code": loinc}]},
                        "effectiveDateTime": point["recorded_at"],
                        "valueQuantity": {"value": point["value"],
                                          "unit": point["unit"]}})
    return {"resourceType": "Bundle", "type": "collection",
            "entry": [{"resource": e} for e in entries],
            "note": "FHIR R4 形状导出，未过官方校验器，不宣称合规。"}


def delete_all(*, space_id: str,
               path: Optional[Path] = None) -> int:
    from src.common.summary_value import summary_space

    space = _space(space_id)
    with _txn(path):
        state = _load(path)
        before = len(state["points"])
        state["points"] = [
            p for p in state["points"]
            if not (isinstance(p, dict)
                    and summary_space(p.get("space_id")) == space)]
        _save(state, path)
    return before - len(state["points"])
