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

判定唯一权威是 TS 核心
``sidecar/src/data-anomaly-judgement.ts``
（双引擎 216A 真移植，判定形态 Paperclip MIT
validators，IPC ``data.anomaly``）：space 门、
rules/series 形状与上限门、now 选择、规则
metric/op 白名单与 threshold/cooldown 数值门、
指标序列数值/有限过滤、阈值与 z-score 触发、
同 Space 同规则冷却去重选取。此前 Python 判定
已删，本模块只做分阶段探针适配保旧序短路：
space、rules 形状、series 形状、stamp、逐规则
dict/metric-op/numbers、逐规则 points 形状/
points-fires、cooldown gate/decide。typed facts
进 IPC（探针结果、op 类别、数值事实），space/
metric 原文不进 IPC，值与错误文案本地回填，
JSON 冷却账本执行留 Python 数据面。信封为调用
方真 Space；无效 Space 主张走 global_legacy
信封由 TS 核心裁定旧错误。核心不可用上抛
fail-closed，绝不本地编造判定。冷路径
（gateway/data_api 异常评估端点）。

怪癖保：NaN cooldown 过非负门且永不抑制；
inf cooldown 抑制其后任意 stamp；NaN stamp
永不抑制；非有限序列点先丢弃再取最新有限点
判定；z-score 须至少三个有限点且总体 std
非零，求和溢出得 NaN z 永不触发，有限偏差
平方超双精度范围照旧抛 OverflowError；bool 序列点
即使是 int 子类也拒绝；探针错误只在旧判定抛
出处按旧序抛。
"""
from __future__ import annotations
from src.common.atomic_write import load_json_file

import json
import math
import threading
import time
from pathlib import Path
from typing import Any

_lock = threading.Lock()
_OP_CLASSES = {">": "gt", ">=": "ge", "<": "lt", "<=": "le",
               "zscore": "zscore"}
MAX_RULES = 100
MAX_POINTS = 10000


class AnomalyError(ValueError):
    """告警规则非法（fail-closed）。"""


def _judge(envelope: str, params: dict[str, Any],
           errors: dict[str, BaseException]) -> dict[str, Any]:
    from src.dual_engine.data_anomaly_judgement import judge

    verdict = judge("evaluate", envelope, params)
    if verdict.get("action") == "raise":
        source = str(verdict.get("source"))
        if source in errors:
            raise errors[source]
        raise TypeError(
            f"data anomaly probe {source} failed "
            "without a captured error")
    return verdict


def _float_fact(value: float) -> str:
    if math.isnan(value):
        return "nan"
    if math.isinf(value):
        return "inf" if value > 0 else "-inf"
    return repr(value)


def _space_gate(space_id: Any) -> tuple[str, Any]:
    """Probe the legacy require_space coercion in
    order; the TS core decides the refusal. An
    invalid claim travels under global_legacy."""
    from src.dual_engine.data_anomaly_judgement import GLOBAL_SPACE

    errors: dict[str, BaseException] = {}
    space: Any = ""
    kind = "blank"
    try:
        space = str(space_id or "").strip()
        kind = "ok" if space else "blank"
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["space_probe"] = exc
    envelope = (str.__str__(space)
                if kind == "ok" and isinstance(space, str)
                else GLOBAL_SPACE)
    verdict = _judge(
        envelope,
        {"phase": "space", "space_kind": kind,
         "error_source": "space_probe" if errors else None},
        errors)
    if verdict.get("action") == "refuse_space":
        raise AnomalyError(
            "必须带 space_id（Space 隔离，fail-closed）")
    return envelope, space


def _store_path(path: Path | None = None) -> Path:
    if path is not None:
        return Path(path)
    from src.common.data_paths import workspace_store_path

    return Path(workspace_store_path(
        "anomaly-alerts.json", env_var="JARVIS_ANOMALY_STORE"))


def _load(path: Path | None = None) -> dict[str, Any]:
    try:
        raw = load_json_file(_store_path(path))
    except Exception:
        return {"last_fired": {}}
    if not isinstance(raw, dict):
        return {"last_fired": {}}
    raw.setdefault("last_fired", {})
    return raw


def _save(state: dict[str, Any], path: Path | None = None) -> None:
    from src.common.atomic_write import save_ledger_state

    save_ledger_state(_store_path, state, path)


def _check_rule(envelope: str, rule: Any) -> tuple[Any, Any, float, float]:
    """Probe one rule in legacy order, staged so
    legacy short-circuits keep their probe sequence;
    the TS core decides every refusal."""
    errors: dict[str, BaseException] = {}
    is_dict = False
    try:
        is_dict = isinstance(rule, dict)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["rule_dict_probe"] = exc
    verdict = _judge(
        envelope,
        {"phase": "rule_dict", "is_dict": is_dict,
         "error_source": "rule_dict_probe" if errors else None},
        errors)
    if verdict.get("action") == "refuse_rule_dict":
        raise AnomalyError("规则须为 dict")

    errors = {}
    metric: Any = ""
    op: Any = ""
    try:
        metric = str(rule.get("metric") or "").strip()
        op = str(rule.get("op") or "").strip()
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["metric_op_probe"] = exc
    verdict = _judge(
        envelope,
        {"phase": "rule_metric_op",
         "metric_empty": not metric,
         "op_class": _OP_CLASSES.get(op, "other")
         if isinstance(op, str) else "other",
         "error_source": "metric_op_probe" if errors else None},
        errors)
    if verdict.get("action") == "refuse_metric_op":
        raise AnomalyError(f"规则 metric/op 非法: {metric!r}/{op!r}")

    errors = {}
    caught = False
    threshold: float | None = None
    cooldown: float | None = None
    try:
        threshold = float(rule["threshold"])
        cooldown = float(rule.get("cooldown_s") or 0)
    except (KeyError, TypeError, ValueError) as exc:
        caught = True
        errors["numbers_probe"] = exc
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["numbers_probe"] = exc
    verdict = _judge(
        envelope,
        {"phase": "rule_numbers", "caught": caught,
         "threshold": (_float_fact(threshold)
                       if threshold is not None else None),
         "cooldown": (_float_fact(cooldown)
                      if cooldown is not None else None),
         "error_source": "numbers_probe" if errors else None},
        errors)
    if verdict.get("action") == "refuse_numbers":
        raise AnomalyError(
            "规则 threshold/cooldown_s 须为数值") from errors["numbers_probe"]
    if verdict.get("action") == "refuse_threshold":
        raise AnomalyError("规则 threshold 须有限、cooldown_s 非负")
    return metric, op, threshold, cooldown


def _points_fires(envelope: str, series: Any, metric: Any,
                  op: Any, threshold: float) -> tuple[bool, Any]:
    """Probe the series points in legacy order; the
    TS core owns filtering and the firing verdict."""
    errors: dict[str, BaseException] = {}
    raw: Any = None
    raw_kind = "none"
    length: int | None = None
    try:
        raw = series.get(metric)
        if raw is None:
            raw_kind = "none"
        elif not isinstance(raw, (list, tuple)):
            raw_kind = "invalid"
        else:
            raw_kind = "seq"
            length = len(raw)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["points_shape_probe"] = exc
    verdict = _judge(
        envelope,
        {"phase": "points_shape", "raw_kind": raw_kind,
         "length": length,
         "error_source": "points_shape_probe" if errors else None},
        errors)
    if verdict.get("action") == "refuse_points":
        raise AnomalyError(f"指标序列非法: {metric}")

    points: list[dict[str, Any]] = []
    errors = {}
    if verdict.get("action") == "iterate":
        try:
            iterator = iter(raw)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["points_probe"] = exc
            iterator = None
        while iterator is not None:
            try:
                value = next(iterator)
            except StopIteration:
                break
            except BaseException as exc:  # noqa: BLE001 - TS selects
                errors["points_probe"] = exc
                break
            try:
                bad = isinstance(value, bool) or not isinstance(
                    value, (int, float))
            except BaseException as exc:  # noqa: BLE001 - TS selects
                errors["points_probe"] = exc
                break
            if bad:
                points.append({"kind": "bad"})
                break
            try:
                first = float(value)
                second = float(value) if math.isfinite(first) else None
            except BaseException as exc:  # noqa: BLE001 - TS selects
                errors["points_probe"] = exc
                break
            points.append({
                "kind": "num",
                "first": _float_fact(first),
                "second": (_float_fact(second)
                           if second is not None else None),
            })
    verdict = _judge(
        envelope,
        {"phase": "points_fires", "points": points,
         "op_class": _OP_CLASSES.get(op, "other")
         if isinstance(op, str) else "other",
         "threshold": _float_fact(threshold),
         "error_source": "points_probe" if errors else None},
        errors)
    if verdict.get("action") == "refuse_point_value":
        raise AnomalyError(f"指标序列含非数值: {metric}")
    if verdict.get("action") == "raise_overflow":
        raise OverflowError(34, "Numerical result out of range")
    value_fact = verdict.get("value")
    value = float(value_fact) if value_fact is not None else None
    return bool(verdict.get("hit")), value


def evaluate(*, space_id: str, rules: list[dict[str, Any]],
             series: dict[str, Any], now: float | None = None,
             path: Path | None = None) -> list[dict[str, Any]]:
    """判定规则并产出告警 payload（不外发）；冷却期内同
    Space 同规则不重复产出，冷却账本按 Space 隔离。"""
    envelope, space = _space_gate(space_id)

    errors: dict[str, BaseException] = {}
    is_list = False
    rules_length: int | None = None
    try:
        is_list = isinstance(rules, list)
        if is_list:
            rules_length = len(rules)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["rules_shape_probe"] = exc
    verdict = _judge(
        envelope,
        {"phase": "rules_shape", "is_list": is_list,
         "length": rules_length,
         "error_source": "rules_shape_probe" if errors else None},
        errors)
    if verdict.get("action") == "refuse_rules":
        raise AnomalyError("rules 须为列表且不超过上限")

    errors = {}
    is_dict = False
    try:
        is_dict = isinstance(series, dict)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["series_shape_probe"] = exc
    verdict = _judge(
        envelope,
        {"phase": "series_shape", "is_dict": is_dict,
         "error_source": "series_shape_probe" if errors else None},
        errors)
    if verdict.get("action") == "refuse_series":
        raise AnomalyError("series 须为 dict")

    errors = {}
    stamp_value: float | None = None
    if now is not None:
        try:
            stamp_value = float(now)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["stamp_probe"] = exc
    verdict = _judge(
        envelope,
        {"phase": "stamp", "now_is_none": now is None,
         "error_source": "stamp_probe" if errors else None},
        errors)
    stamp = time.time() if verdict.get("action") == "use_clock" \
        else stamp_value

    checked: list[tuple[Any, Any, float, float]] = []
    errors = {}
    try:
        rules_iterator = iter(rules)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["rule_next_probe"] = exc
        rules_iterator = None
    while True:
        rule: Any = None
        has_rule = False
        if rules_iterator is not None and not errors:
            try:
                rule = next(rules_iterator)
                has_rule = True
            except StopIteration:
                has_rule = False
            except BaseException as exc:  # noqa: BLE001 - TS selects
                errors["rule_next_probe"] = exc
        verdict = _judge(
            envelope,
            {"phase": "rule_next", "has_rule": has_rule,
             "error_source": "rule_next_probe" if errors else None},
            errors)
        if verdict.get("action") == "end":
            break
        checked.append(_check_rule(envelope, rule))

    fired: list[dict[str, Any]] = []
    with _lock:
        state = _load(path)
        last = state["last_fired"]
        for metric, op, threshold, cooldown in checked:
            hit, value = _points_fires(
                envelope, series, metric, op, threshold)
            if not hit:
                continue
            key = f"{space}\x1f{metric}\x1f{op}\x1f{threshold}"
            errors = {}
            previous: Any = None
            previous_kind = "other"
            try:
                previous = last.get(key)
                if isinstance(previous, (int, float)):
                    previous_kind = "numeric"
            except BaseException as exc:  # noqa: BLE001 - TS selects
                errors["cooldown_probe"] = exc
            verdict = _judge(
                envelope,
                {"phase": "cooldown_gate",
                 "cooldown": _float_fact(cooldown),
                 "previous_kind": previous_kind,
                 "error_source": "cooldown_probe" if errors else None},
                errors)
            if verdict.get("action") == "need_previous":
                errors = {}
                previous_value: float | None = None
                try:
                    previous_value = float(previous)
                except BaseException as exc:  # noqa: BLE001 - TS selects
                    errors["cooldown_probe"] = exc
                verdict = _judge(
                    envelope,
                    {"phase": "cooldown_decide",
                     "stamp": _float_fact(stamp),
                     "previous": (_float_fact(previous_value)
                                  if previous_value is not None else None),
                     "cooldown": _float_fact(cooldown),
                     "error_source": "cooldown_probe"
                     if errors else None},
                    errors)
                if verdict.get("action") == "suppressed":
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
