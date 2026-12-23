"""异常告警薄切片（数据组候选入列 2026-12-23）。

审计结论（140cov-B B19）：Prometheus+Alertmanager
Apache-2.0 语义可借、Grafana AGPL-3.0 只许外部形态不
嵌入、Netdata GPL-3.0=F。存量：prometheus-client 指标、
cost_anomaly 成本异常、observability/alerts、alert_push
通知唯一出口。真缺口是业务指标规则判定：本模块借
Alertmanager 的规则+冷却（repeat_interval）语义做阈值/
z-score 判定与同 Space 同规则冷却去重，**只产 payload
不外发**（呈现/发送恒走 alert_push 权威与审批门，本
模块无任何发送路径）。规则为数据非代码，op 白名单
fail-closed，绝不 eval。
"""
from __future__ import annotations

import json
import math
import threading
import time
from pathlib import Path
from typing import Any

_lock = threading.Lock()
_OPS = (">", ">=", "<", "<=", "zscore")
MAX_RULES = 100
MAX_POINTS = 10000


class AnomalyError(ValueError):
    """告警规则非法（fail-closed）。"""


def _require_space(space_id: Any) -> str:
    space = str(space_id or "").strip()
    if not space:
        raise AnomalyError("必须带 space_id（Space 隔离，fail-closed）")
    return space


def _store_path(path: Path | None = None) -> Path:
    if path is not None:
        return Path(path)
    from src.common.data_paths import workspace_store_path

    return Path(workspace_store_path(
        "anomaly-alerts.json", env_var="JARVIS_ANOMALY_STORE"))


def _load(path: Path | None = None) -> dict[str, Any]:
    try:
        raw = json.loads(_store_path(path).read_text(encoding="utf-8"))
    except Exception:
        return {"last_fired": {}}
    if not isinstance(raw, dict):
        return {"last_fired": {}}
    raw.setdefault("last_fired", {})
    return raw


def _save(state: dict[str, Any], path: Path | None = None) -> None:
    from src.common.atomic_write import atomic_write_json

    atomic_write_json(_store_path(path), state)


def _check_rule(rule: Any) -> tuple[str, str, float, float]:
    if not isinstance(rule, dict):
        raise AnomalyError("规则须为 dict")
    metric = str(rule.get("metric") or "").strip()
    op = str(rule.get("op") or "").strip()
    if not metric or op not in _OPS:
        raise AnomalyError(f"规则 metric/op 非法: {metric!r}/{op!r}")
    try:
        threshold = float(rule["threshold"])
        cooldown = float(rule.get("cooldown_s") or 0)
    except (KeyError, TypeError, ValueError) as exc:
        raise AnomalyError("规则 threshold/cooldown_s 须为数值") from exc
    if not math.isfinite(threshold) or cooldown < 0:
        raise AnomalyError("规则 threshold 须有限、cooldown_s 非负")
    return metric, op, threshold, cooldown


def _points(series: dict[str, Any], metric: str) -> list[float]:
    raw = series.get(metric)
    if raw is None:
        return []
    if not isinstance(raw, (list, tuple)) or len(raw) > MAX_POINTS:
        raise AnomalyError(f"指标序列非法: {metric}")
    points = []
    for value in raw:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise AnomalyError(f"指标序列含非数值: {metric}")
        if math.isfinite(float(value)):
            points.append(float(value))
    return points


def _fires(op: str, threshold: float,
           points: list[float]) -> tuple[bool, float | None]:
    if not points:
        return False, None
    latest = points[-1]
    if op == "zscore":
        if len(points) < 3:
            return False, latest
        mean = sum(points) / len(points)
        var = sum((p - mean) ** 2 for p in points) / len(points)
        std = math.sqrt(var)
        if std == 0:
            return False, latest
        return abs(latest - mean) / std > threshold, latest
    hit = {">": latest > threshold, ">=": latest >= threshold,
           "<": latest < threshold, "<=": latest <= threshold}[op]
    return hit, latest


def evaluate(*, space_id: str, rules: list[dict[str, Any]],
             series: dict[str, Any], now: float | None = None,
             path: Path | None = None) -> list[dict[str, Any]]:
    """判定规则并产出告警 payload（不外发）；冷却期内同
    Space 同规则不重复产出，冷却账本按 Space 隔离。"""
    space = _require_space(space_id)
    if not isinstance(rules, list) or len(rules) > MAX_RULES:
        raise AnomalyError("rules 须为列表且不超过上限")
    if not isinstance(series, dict):
        raise AnomalyError("series 须为 dict")
    stamp = time.time() if now is None else float(now)
    checked = [_check_rule(rule) for rule in rules]
    fired: list[dict[str, Any]] = []
    with _lock:
        state = _load(path)
        last = state["last_fired"]
        for metric, op, threshold, cooldown in checked:
            hit, value = _fires(op, threshold, _points(series, metric))
            if not hit:
                continue
            key = f"{space}\x1f{metric}\x1f{op}\x1f{threshold}"
            previous = last.get(key)
            if (cooldown > 0 and isinstance(previous, (int, float))
                    and stamp - float(previous) < cooldown):
                continue
            last[key] = stamp
            fired.append({
                "space_id": space, "metric": metric, "op": op,
                "threshold": threshold, "value": value,
                "fired_at": stamp, "external_send": False,
                "summary": f"指标 {metric} 当前 {value} 触发 "
                           f"{op} {threshold} 告警规则",
            })
        _save(state, path)
    return fired
