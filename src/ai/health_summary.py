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
    s = str(space_id or "").strip()
    if not s:
        raise HealthError("必须带 space_id（个人 Space 隔离，fail-closed）")
    return s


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
    try:
        raw = json.loads(text)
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
    space = _space(space_id)
    if metric not in METRICS:
        raise HealthError(f"未知指标 {metric}，支持 {sorted(METRICS)}")
    unit, _ = METRICS[metric]
    day = str(recorded_at or "")[:10]
    if len(day) != 10:
        raise HealthError("recorded_at 须 ISO 日期")
    key = hashlib.sha256(
        f"{space}|{metric}|{recorded_at}|{value}|{source}".encode()
    ).hexdigest()
    point = {"id": uuid4().hex[:12], "space_id": space,
             "metric": metric, "value": float(value), "unit": unit,
             "recorded_at": str(recorded_at), "source": source,
             "dedupe_key": key}
    with _txn(path):
        state = _load(path)
        if any(p.get("dedupe_key") == key for p in state["points"]):
            return {**point, "duplicate": True}
        state["points"].append(point)
        _save(state, path)
    return dict(point)


def import_csv(*, space_id: str, csv_text: str,
               source: str = "csv-import",
               path: Optional[Path] = None) -> Dict[str, Any]:
    """CSV 列：metric,value,recorded_at。坏行计数不静默吞。"""
    space = _space(space_id)
    added = duplicates = rejected = 0
    for row in csv.DictReader(io.StringIO(csv_text or "")):
        try:
            r = add_point(space_id=space, metric=(row.get("metric") or "").strip(),
                          value=float(row.get("value")),
                          recorded_at=(row.get("recorded_at") or "").strip(),
                          source=source, path=path)
        except Exception:
            rejected += 1
            continue
        if r.get("duplicate"):
            duplicates += 1
        else:
            added += 1
    return {"added": added, "duplicates": duplicates,
            "rejected": rejected, "source": source}


def daily_summary(*, space_id: str, metric: str,
                  path: Optional[Path] = None) -> Dict[str, Any]:
    space = _space(space_id)
    if metric not in METRICS:
        raise HealthError(f"未知指标 {metric}")
    by_day: Dict[str, List[float]] = defaultdict(list)
    for p in _load(path)["points"]:
        if p.get("space_id") == space and p.get("metric") == metric:
            by_day[str(p["recorded_at"])[:10]].append(float(p["value"]))
    days = [{"date": d, "count": len(v), "total": round(sum(v), 3),
             "average": round(sum(v) / len(v), 3)}
            for d, v in sorted(by_day.items())]
    return {"metric": metric, "unit": METRICS[metric][0],
            "days": days, "disclaimer": DISCLAIMER}


def export_fhir(*, space_id: str,
                path: Optional[Path] = None) -> Dict[str, Any]:
    space = _space(space_id)
    entries = []
    for p in _load(path)["points"]:
        if p.get("space_id") != space:
            continue
        _, loinc = METRICS[p["metric"]]
        entries.append({"resourceType": "Observation", "status": "final",
                        "code": {"coding": [{"system": "http://loinc.org",
                                             "code": loinc}]},
                        "effectiveDateTime": p["recorded_at"],
                        "valueQuantity": {"value": p["value"],
                                          "unit": p["unit"]}})
    return {"resourceType": "Bundle", "type": "collection",
            "entry": [{"resource": e} for e in entries],
            "note": "FHIR R4 形状导出，未过官方校验器，不宣称合规。"}


def delete_all(*, space_id: str,
               path: Optional[Path] = None) -> int:
    space = _space(space_id)
    with _txn(path):
        state = _load(path)
        before = len(state["points"])
        state["points"] = [p for p in state["points"]
                           if p.get("space_id") != space]
        _save(state, path)
    return before - len(state["points"])
