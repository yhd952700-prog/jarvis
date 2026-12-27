"""机会与风险雷达（V3-V10 前五项之三，Hughes 2026-12-19 令）。

成熟开源真装入、唯一权威收敛，不造第二调度/第二预测/第二异常判定：

* 异常判定：``src.common.descriptive_stats.zscore_outlier_indices``
  （TS 双引擎 descriptive-stats 核心，ada.detect_anomalies 同底座）。
* 趋势预测：``src.common.forecast.forecast_series``（TS 双引擎
  series-forecast 核心最小二乘唯一预测权威）。
* 文件事件：watchfiles（MIT，锁 1.3.0，本线提升为直接声明）
  ``awatch`` 事件驱动 + Go 引擎 ``file.sha256`` 指纹单出口比对
  两次巡检之间的变化；事件只作 hint，指纹才是真相。
* 日程时间：``src.common.iso_time.parse_iso_datetime``
  （python-dateutil 唯一 ISO8601 出口）。
* 任务停滞：既有 ``bot-patrol.ts goal_watch`` 判定（巡检链传入
  verdict），overdue/stalled 转风险发现的过滤判定在 TS 核心。
* ingest 校验判定唯一权威：
  ``sidecar/src/radar-ingest-judgement.ts``（双引擎
  第一百五十六批真移植，Python 判定已删；适配只送
  typed facts，space/label/kind/file_path 原文不进
  IPC，核心不可用 fail-closed 不入账）。
* verdict 判定唯一权威：``sidecar/src/radar-assessment.ts``
  （双引擎第三十三批真移植，Python 判定已删；本模块只做适配：
  账本/指纹/发现构造/方案文案留 Python，label/Space/goal id/
  文件路径不进 IPC，只送整数编码/区间下标+epoch 事实/标志/
  置信数；核心不可用 fail-closed 记 error 发现，不编造）。
* 调度：挂既有 ``jarvis.bot.patrol`` 巡检链（LocalScheduler 唯一
  宿主），本模块不自带调度器。
* 提醒：既有 ``alert_push.emit_patrol_event`` 台账去重；审计走
  ``state_change_audit``。机会/风险先备方案再提醒；涉及花钱/
  对外发送的方案只备不执行，``requires_approval`` 明示，审批
  边界不绕过。

信号单一账本：``radar-signals.json``（atomic_write_json 原子落盘），
每条信号必带 ``space_id``，发现按 Space 隔离计数/列举，跨 Space
不串。fail-closed：非法信号/样本/时间一律拒绝入账或记 error
发现，绝不编造判定。
"""

from __future__ import annotations

import hashlib
import json
import logging
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from src.common.radar_value import (
    ingest_shape_error as _ingest_shape_error,
    judged_pairs as _judged_pairs,
    judged_fingerprint as _judged_fingerprint,
    judged_store_path as _judged_store_path,
    outcome_code as _outcome_code,
    save_shape_error as _save_shape_error,
)
from src.common.signal_value import (
    bounded_text as _bounded_text,
    clean_finding as _clean_finding,
    clean_findings as _clean_findings,
    clean_signal as _clean_signal,
    clean_signals as _clean_signals,
    epoch_fact as _epoch_fact_value,
    goal_entries as _goal_entries,
    judged_timestamp as _judged_timestamp,
    path_list as _path_list,
    timeout_ms as _timeout_ms,
)

logger = logging.getLogger("jarvis.opportunity_radar")

_lock = threading.Lock()

SIGNAL_KINDS = ("price", "inventory", "file", "schedule", "task")
_SERIES_KINDS = ("price", "inventory")
_MAX_SERIES = 500
_MAX_INTERVALS = 200
_MAX_FINDINGS = 500


class RadarError(ValueError):
    """雷达契约非法（fail-closed）。"""


def _store_path(path: Optional[Path] = None) -> Path:
    if path is not None:
        judged = _judged_store_path(path)
        if judged is None:
            raise RadarError("雷达账本路径形状非法")
        return judged
    from src.common.data_paths import workspace_store_path

    return Path(workspace_store_path(
        "radar-signals.json", env_var="JARVIS_RADAR_STORE"))


def _load(path: Optional[Path] = None) -> Dict[str, Any]:
    """读账本：不存在=空账本；损坏/形状非法 fail-closed。

    旧实现吞一切异常回空账本，下一次写入即整份覆盖损坏文件、
    历史静默全丢（2026-12-25 账本锁残留核查）。现在抛
    RadarError 且原文件保留待人工恢复，绝不冒充空账本。
    """
    from src.common.atomic_write import read_text_with_retry

    target = _store_path(path)
    try:
        text = read_text_with_retry(target)
    except FileNotFoundError:
        return {"signals": [], "findings": [], "last_scan_at": None}
    except (OSError, UnicodeDecodeError) as exc:
        raise RadarError(
            f"雷达账本不可读（{type(exc).__name__}），已停止操作，"
            "原文件保留。") from exc
    try:
        raw = json.loads(text)
    except ValueError as exc:
        raise RadarError(
            "雷达账本已损坏（JSON 无法解析），已停止操作，"
            "原文件保留待恢复。") from exc
    if not isinstance(raw, dict):
        raise RadarError("雷达账本已损坏（根节点不是对象），原文件保留。")
    if not isinstance(raw.setdefault("signals", []), list):
        raise RadarError("雷达账本已损坏（signals 形状非法），原文件保留。")
    if not isinstance(raw.setdefault("findings", []), list):
        raise RadarError("雷达账本已损坏（findings 形状非法），原文件保留。")
    raw.setdefault("last_scan_at", None)
    return raw


def _txn(path=None):
    """账本写事务：进程内锁 + 跨进程文件锁，_load/_save 须在内。"""
    from src.common.atomic_write import json_ledger_write_txn

    return json_ledger_write_txn(
        _store_path(path), lock=_lock, description="雷达账本")


def _save(state: Dict[str, Any], path: Optional[Path] = None) -> None:
    shape_error = _save_shape_error(state)
    if shape_error:
        raise RadarError(shape_error)
    from src.common.atomic_write import atomic_write_json

    state["findings"] = list(state.get("findings") or [])[-_MAX_FINDINGS:]
    atomic_write_json(_store_path(path), state)


def _radar_ingest_judge(method, space, params):
    from src.dual_engine import radar_ingest as contract

    return contract.judge(method, space, params)


def _probe(fn, errors, key):
    """Run one fact probe; capture its exception for refill."""
    try:
        return fn(), None
    except BaseException as exc:  # noqa: BLE001 - 按旧序重放
        errors[key] = exc
        return None, key


def _text_fact(value, errors, key):
    text, error = _probe(
        lambda: str(value or "").strip(), errors, key)
    return (text or ""), error


def _match_fact(value, options, errors, key):
    def probe():
        for index, option in enumerate(options):
            if value == option:
                return index
        return -1

    match, error = _probe(probe, errors, key)
    return (-1 if match is None else match), error


def _require_space(space_id: Any) -> str:
    """Space 非空判定唯一权威 TS 核心（dual156 A）。

    本函数只提取转换 outcome 并本地回填 space 原文，
    space 原文不进 IPC（信封走实际 space，空走
    global_legacy 由核心判拒）；核心不可用
    fail-closed 抛错，绝不编造放行。
    """
    errors: dict[str, BaseException] = {}
    space, error = _text_fact(space_id, errors, "space_error")
    verdict = _radar_ingest_judge(
        "require_space", space or "global_legacy",
        {"space_error": error,
         "space_nonempty": bool(space)})
    if verdict.get("error"):
        raise errors[verdict["error"]]
    if verdict.get("code"):
        raise RadarError(
            "信号必须带 space_id（Space 隔离，fail-closed）")
    return space


def _interval_facts(row: Any, errors, prefix):
    """Extract one interval row's typed facts (old order)."""
    from src.common.iso_time import parse_iso_datetime

    fact: dict[str, Any] = {
        "is_dict": isinstance(row, dict),
        "get_error": None, "parse_error": None,
        "parse_valid": False, "compare_error": None,
        "end_after_start": False, "label_error": None,
    }
    local: dict[str, Any] = {}
    if not fact["is_dict"]:
        return fact, local

    def read_row():
        return row.get("start"), row.get("end")

    pair, fact["get_error"] = _probe(
        read_row, errors, f"{prefix}get_error")
    if pair is None:
        return fact, local
    start_raw, end_raw = pair

    def parse_both():
        return (parse_iso_datetime(str(start_raw or "")),
                parse_iso_datetime(str(end_raw or "")))

    try:
        start, end = parse_both()
    except (TypeError, ValueError) as exc:
        errors[f"{prefix}parse_invalid"] = exc
        return fact, local
    except BaseException as exc:  # noqa: BLE001 - 按旧序重放
        errors[f"{prefix}parse_error"] = exc
        fact["parse_error"] = f"{prefix}parse_error"
        return fact, local
    fact["parse_valid"] = True
    after, fact["compare_error"] = _probe(
        lambda: bool(end > start), errors,
        f"{prefix}compare_error")
    fact["end_after_start"] = bool(after)

    def refill_row():
        # naive 日程戳按 UTC（本仓口径）；.timestamp() 直读会按
        # 本机时区把区间整体挪数小时。
        from datetime import timezone as _tz

        def _epoch(moment):
            if moment.tzinfo is None:
                moment = moment.replace(tzinfo=_tz.utc)
            return moment.timestamp()

        return {
            "label": str(row.get("label") or "日程")[:80],
            "start": str(start_raw),
            "end": str(end_raw),
            "_start_ts": _epoch(start),
            "_end_ts": _epoch(end),
        }

    refilled, fact["label_error"] = _probe(
        refill_row, errors, f"{prefix}label_error")
    local.update(refilled or {})
    return fact, local


def ingest_signal(
    *,
    space_id: str,
    kind: str,
    label: str,
    values: Optional[list[Any]] = None,
    intervals: Optional[List[dict[str, Any]]] = None,
    file_path: Optional[str] = None,
    favorable: str = "down",
    path: Optional[Path] = None,
    hasher: Optional[Callable[..., str]] = None,
) -> dict[str, Any]:
    """登记一条盯守信号进单一账本。非法输入 fail-closed 拒绝。

    校验判定唯一权威是 TS 核心
    ``sidecar/src/radar-ingest-judgement.ts``（IPC
    ``radar.ingest``，dual-engine 156A）；本函数只
    提取 typed facts（转换/等值探针 outcome、长度、
    样本与时间解析 outcome、区间比较探针）并按
    verdict 本地回填 space/label/kind/file_path 与
    区间标签原文——原文不进 IPC。账本存储、uuid/
    时间戳、文件指纹、zscore/ISO 解析成熟委托留
    Python。核心不可用 fail-closed 抛错，绝不
    编造放行、绝不入账。Python 旧判定已删。
    """
    shape_error = _ingest_shape_error(
        space_id=space_id, kind=kind, label=label, values=values,
        intervals=intervals, file_path=file_path,
        favorable=favorable)
    if shape_error:
        raise RadarError(shape_error)
    errors: dict[str, BaseException] = {}
    space, space_error = _text_fact(
        space_id, errors, "space_error")
    kind_text, kind_error = _text_fact(kind, errors, "kind_error")
    kind_match, kind_match_error = _match_fact(
        kind_text, SIGNAL_KINDS, errors, "kind_error")
    if kind_error is None:
        kind_error = kind_match_error
    label_text, label_error = _text_fact(
        label, errors, "label_error")
    favorable_match, favorable_error = _match_fact(
        favorable, ("up", "down"), errors, "favorable_error")
    params: dict[str, Any] = {
        "space_error": space_error,
        "space_nonempty": bool(space),
        "kind_error": kind_error,
        "kind_match": kind_match,
        "label_error": label_error,
        "label_nonempty": bool(label_text),
        "favorable_error": favorable_error,
        "favorable_match": favorable_match,
        "series_list_error": None, "series_length": 0,
        "sample_error": None, "sample_valid": False,
        "float_error": None,
        "intervals_list_error": None, "intervals_length": 0,
        "intervals": [],
        "target_error": None, "target_nonempty": False,
    }
    series: list[Any] = []
    floats: list[float] = []
    interval_locals: List[dict[str, Any]] = []
    target = ""
    if kind_match in (0, 1):
        listed, params["series_list_error"] = _probe(
            lambda: list(values or []), errors,
            "series_list_error")
        series = listed or []
        params["series_length"] = len(series)
        if 1 <= len(series) <= _MAX_SERIES:
            from src.common.descriptive_stats import (
                zscore_outlier_indices,
            )

            try:
                zscore_outlier_indices(series)
            except ValueError as exc:
                errors["sample_invalid"] = exc
            except BaseException as exc:  # noqa: BLE001
                errors["sample_error"] = exc
                params["sample_error"] = "sample_error"
            else:
                params["sample_valid"] = True
                converted, params["float_error"] = _probe(
                    lambda: [float(v) for v in series],
                    errors, "float_error")
                floats = converted or []
    elif kind_match == 3:
        listed, params["intervals_list_error"] = _probe(
            lambda: list(intervals or []), errors,
            "intervals_list_error")
        rows = listed or []
        params["intervals_length"] = len(rows)
        if 1 <= len(rows) <= _MAX_INTERVALS:
            for index, row in enumerate(rows):
                fact, local = _interval_facts(
                    row, errors, f"interval{index}_")
                params["intervals"].append(fact)
                interval_locals.append(local)
    elif kind_match == 2:
        target, params["target_error"] = _text_fact(
            file_path, errors, "target_error")
        params["target_nonempty"] = bool(target)
    verdict = _radar_ingest_judge(
        "validate", space or "global_legacy", params)
    if verdict.get("error"):
        raise errors[verdict["error"]]
    code = verdict.get("code")
    if code:
        index = verdict.get("index") or 0
        messages = {
            "space_empty":
                "信号必须带 space_id（Space 隔离，fail-closed）",
            "unknown_kind": f"未知信号种类：{kind_text!r}",
            "label_empty": "信号必须有 label",
            "bad_favorable": "favorable 只能是 up/down",
            "series_empty": "价格/库存信号必须带 values 序列",
            "series_too_long": f"序列超上限 {_MAX_SERIES}",
            "intervals_empty": "日程信号必须带 intervals",
            "intervals_too_many": f"区间超上限 {_MAX_INTERVALS}",
            "interval_not_dict": "日程区间必须是对象",
            "interval_end_not_after_start":
                "日程区间 end 必须晚于 start",
            "file_path_empty": "文件信号必须带 file_path",
        }
        if code == "sample_invalid":
            exc = errors["sample_invalid"]
            raise RadarError(f"序列样本非法：{exc}") from exc
        if code == "interval_time_invalid":
            exc = errors[f"interval{index}_parse_invalid"]
            raise RadarError(f"日程时间非法：{exc}") from exc
        raise RadarError(messages.get(code, code))
    signal: dict[str, Any] = {
        "id": uuid.uuid4().hex[:16],
        "space_id": space,
        "kind": kind_text,
        "label": label_text[:80],
        "favorable": favorable,
        "created_at": time.time(),
    }
    if kind_match in (0, 1):
        signal["values"] = floats
    elif kind_match == 3:
        signal["intervals"] = [{
            "label": local["label"],
            "start": local["start"],
            "end": local["end"],
            "_start_ts": local["_start_ts"],
            "_end_ts": local["_end_ts"],
        } for local in interval_locals]
    elif kind_match == 2:
        signal["file_path"] = target
        signal["fingerprint"] = _fingerprint(target, space, hasher)
    with _txn(path):
        state = _load(path)
        state["signals"].append(signal)
        _save(state, path)
    return signal


def _fingerprint(
    file_path: str, space_id: str,
    hasher: Optional[Callable[..., str]] = None,
) -> Optional[str]:
    judged = _judged_store_path(file_path)
    if judged is None or not judged.is_file():
        return None
    if hasher is None:
        from src.common.file_hash import sha256_file

        hasher = sha256_file
    if not callable(hasher):
        return None
    return _judged_fingerprint(
        hasher(str(judged), space_id=_bounded_text(space_id) or ""))


def _finding(
    signal: Dict[str, Any], verdict: str, reason: str, plan: str,
    *, requires_approval: bool = False, detail: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    clean = _clean_signal(signal) or {}
    # goal findings carry kind=task with synthetic id; keep judged parts
    if not clean and isinstance(signal, dict):
        clean = {
            "id": _bounded_text(signal.get("id"), 128),
            "space_id": _bounded_text(signal.get("space_id")),
            "kind": signal.get("kind")
            if signal.get("kind") in SIGNAL_KINDS else None,
            "label": _bounded_text(signal.get("label"), 80) or "",
        }
    verdict_text = verdict if verdict in (
        "opportunity", "risk", "watch", "error") else "error"
    reason_text = _bounded_text(reason, 512) or "信号判定异常"
    plan_text = _bounded_text(plan, 512) or "已备方案：先复核数据源。"
    digest = hashlib.sha256(json.dumps(
        [clean.get("space_id"), clean.get("id"), verdict_text,
         reason_text], ensure_ascii=False).encode("utf-8")
    ).hexdigest()[:16]
    from src.common.log_value import judged_jsonable

    return {
        "id": digest,
        "space_id": clean.get("space_id"),
        "signal_id": clean.get("id"),
        "kind": clean.get("kind"),
        "label": clean.get("label") or "",
        "verdict": verdict_text,
        "reason": reason_text,
        "plan": plan_text,
        "requires_approval": requires_approval is True,
        "detail": judged_jsonable(detail)
        if isinstance(detail, dict) else {},
        "at": time.time(),
    }


def _assess(method: str, space_id: Any, params: Dict[str, Any]) -> Any:
    """TS radar-assessment 核心单出口；不可用 fail-closed 抛错。"""
    from src.dual_engine.radar_assessment import (
        default_client,
        envelope_space_id,
    )

    return default_client().call(
        method, envelope_space_id(space_id), params)


_VERDICTS = {0: "opportunity", 1: "risk", 2: "watch"}


def assess_series(signal: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """价格/库存序列判定：TS 异常 + TS 趋势 + TS radar verdict。"""
    signal = _clean_signal(signal) or {
        "values": [], "space_id": None, "kind": None,
        "label": "", "favorable": "down", "id": None}
    values = list(signal.get("values") or [])
    if len(values) < 3:
        outcome = _assess("series", signal.get("space_id"), {
            "sample_count": len(values), "kind_code": 0,
            "favourable_code": 2, "trend_code": 2,
            "confidence": 0.0, "latest_outlier": False,
        })
        verdict_code = _outcome_code(outcome, "verdict_code", range(-1, 3))
        if verdict_code is None:
            raise RadarError("雷达判定结果形状非法")
        return None if verdict_code < 0 else _series_finding(
            signal, outcome, {})
    from src.common.descriptive_stats import zscore_outlier_indices
    from src.common.forecast import forecast_series

    outliers = zscore_outlier_indices(values, 2.0)
    forecast = forecast_series(values, steps=3)
    detail = {
        "trend": forecast.trend,
        "confidence": forecast.confidence,
        "latest": values[-1],
        "projected": forecast.projected,
        "outlier_indices": outliers,
    }
    outcome = _assess("series", signal.get("space_id"), {
        "sample_count": len(values),
        "kind_code": 1 if signal.get("kind") == "inventory" else 0,
        "favourable_code": {"down": 0, "up": 1}.get(
            signal.get("favorable") or "down", 2),
        "trend_code": {"decreasing": 0, "increasing": 1}.get(
            forecast.trend, 2),
        "confidence": float(forecast.confidence),
        "latest_outlier": bool(
            outliers and outliers[-1] == len(values) - 1),
    })
    verdict_code = _outcome_code(outcome, "verdict_code", range(-1, 3))
    if verdict_code is None:
        raise RadarError("雷达判定结果形状非法")
    if verdict_code < 0:
        return None
    return _series_finding(signal, outcome, detail)


def _series_finding(signal: Dict[str, Any], outcome: Dict[str, Any],
                    detail: Dict[str, Any]) -> Dict[str, Any]:
    label = signal.get("label")
    plan_code = _outcome_code(outcome, "plan_code", range(0, 4))
    verdict_code = _outcome_code(outcome, "verdict_code", range(0, 3))
    if plan_code is None or verdict_code is None:
        raise RadarError("雷达判定结果形状非法")
    if plan_code == 0:
        reason = f"{label} 趋势{detail.get('trend')}且置信{detail.get('confidence')}"
        plan = (
            f"已备方案：{label} 走势对你有利，先核对数量与报价再决定是否行动；"
            "涉及下单/付款须你批准，雷达不代执行。")
    elif plan_code == 1:
        reason = f"{label} 趋势{detail.get('trend')}且置信{detail.get('confidence')}"
        plan = f"已备方案：{label} 库存走低，先盘点在途与安全库存，补货单备好等你批准。"
    elif plan_code == 2:
        reason = f"{label} 趋势{detail.get('trend')}且置信{detail.get('confidence')}"
        plan = f"已备方案：{label} 价格走高，先比价与锁价方案备好，付款前须你批准。"
    else:
        reason = f"{label} 最新值异常偏离"
        plan = f"已备方案：{label} 先复核数据源是否录入错误，再决定是否行动。"
    return _finding(
        signal, _VERDICTS[verdict_code], reason, plan,
        requires_approval=outcome.get("requires_approval") is True,
        detail=detail)


def _epoch_fact(row: Dict[str, Any], key: str) -> Any:
    if not isinstance(row, dict):
        return "invalid"
    return _epoch_fact_value(row.get(key))


def assess_schedule(signal: Dict[str, Any]) -> List[Dict[str, Any]]:
    """日程冲突：dateutil 解析在入账面，重叠判定在 TS 核心。"""
    signal = _clean_signal(signal) or {
        "intervals": [], "space_id": None, "label": "", "id": None,
        "kind": "schedule"}
    rows = list(signal.get("intervals") or [])
    outcome = _assess("schedule", signal.get("space_id"), {
        "intervals": [
            {"index": i,
             "start_ts": _epoch_fact(row, "_start_ts"),
             "end_ts": _epoch_fact(row, "_end_ts")}
            for i, row in enumerate(rows)
        ],
    })
    findings: List[Dict[str, Any]] = []
    for left_index, right_index in _judged_pairs(outcome, len(rows)):
        left, right = rows[left_index], rows[right_index]
        findings.append(_finding(
            signal, "risk",
            f"日程冲突：{left.get('label')} 与 {right.get('label')} 时间重叠",
            "已备方案：先确认哪件优先，改期草稿备好等你确认，雷达不代改日程。",
            detail={"left": left.get("label"),
                    "right": right.get("label")}))
    return findings


async def collect_file_changes(
    paths: List[str], *, timeout_ms: int = 200,
) -> List[Dict[str, str]]:
    """watchfiles awatch 事件驱动收集一次文件变化（有界等待）。

    事件只作 hint；两次巡检之间的变化靠指纹比对兜底。
    """
    existing = [p for p in _path_list(paths) if Path(p).exists()]
    if not existing:
        return []
    from watchfiles import awatch

    changes: List[Dict[str, str]] = []
    async for batch in awatch(
            *existing, debounce=50, step=25,
            rust_timeout=_timeout_ms(timeout_ms),
            yield_on_timeout=True):
        changes = [{"change": change.name, "path": changed_path}
                   for change, changed_path in sorted(
                       batch, key=lambda item: item[1])]
        break
    return changes


def assess_file(
    signal: Dict[str, Any],
    *, hasher: Optional[Callable[..., str]] = None,
    event_paths: Optional[List[str]] = None,
) -> Optional[Dict[str, Any]]:
    """文件变化：Go 指纹比对为真相，watchfiles 事件为 hint，判定在 TS。"""
    signal = _clean_signal(signal) or {
        "file_path": "", "space_id": None, "label": "", "id": None,
        "kind": "file", "fingerprint": None}
    file_path = signal.get("file_path") or ""
    current = _fingerprint(
        file_path, signal.get("space_id") or "", hasher) \
        if file_path else None
    baseline = signal.get("fingerprint")
    hinted = bool(file_path) and any(
        Path(p).resolve() == Path(file_path).resolve()
        for p in _path_list(event_paths))
    outcome = _assess("file", signal.get("space_id"), {
        "baseline_present": baseline is not None,
        "current_present": current is not None,
        "fingerprint_equal": baseline is not None and current == baseline,
        "hinted": hinted,
    })
    verdict_code = _outcome_code(outcome, "verdict_code", range(-1, 3))
    if verdict_code is None:
        raise RadarError("雷达判定结果形状非法")
    if verdict_code < 0:
        return None
    plan_code = _outcome_code(outcome, "plan_code", range(0, 3))
    if plan_code is None:
        raise RadarError("雷达判定结果形状非法")
    label = signal.get("label")
    if plan_code == 0:
        return _finding(
            signal, "risk", f"文件消失：{label}",
            "已备方案：先确认是误删还是已归档，恢复方案备好等你确认。")
    if plan_code == 1:
        return _finding(
            signal, "watch", f"文件已变化：{label}",
            "已备方案：变化已记录，先看差异再决定是否同步/发布，对外发送须你批准。",
            requires_approval=True,
            detail={"event_hint": hinted})
    return _finding(
        signal, "watch", f"文件有事件：{label}",
        "已备方案：指纹未变，先复核是否临时文件写入。")


def goal_findings(goal_report: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """goal_watch verdict 转风险发现（过滤判定在 TS 核心）。"""
    entries = _goal_entries(goal_report)
    outcome = _assess("goals", None, {
        "entries": [
            {"index": i,
             "verdict_code": {"overdue": 0, "stalled": 1}.get(
                 entry.get("verdict"), 2)}
            for i, entry in enumerate(entries)
        ],
    })
    findings = []
    converted_rows = outcome.get("converted") \
        if isinstance(outcome, dict) else []
    for converted in converted_rows \
            if isinstance(converted_rows, (list, tuple)) else []:
        if not isinstance(converted, dict):
            continue
        index = converted.get("index")
        if not (isinstance(index, int)
                and not isinstance(index, bool)
                and 0 <= index < len(entries)):
            continue
        converted_code = _outcome_code(
            converted, "verdict_code", range(0, 2))
        if converted_code is None:
            continue
        entry = entries[index]
        signal = {
            "id": f"goal:{entry.get('goal_id')}",
            "space_id": entry.get("space_id") or "global_legacy",
            "kind": "task",
            "label": f"目标 {entry.get('goal_id')}",
        }
        findings.append(_finding(
            signal, "risk",
            f"目标{'到期未完成' if converted_code == 0 else '长时间无进展'}",
            "已备方案：先看卡点与负责人，催办/改期草稿备好等你确认，雷达不代跑、不绕审批。"))
    return findings


def _audit(action: str, outcome: str, details: Dict[str, Any]) -> None:
    try:
        from src.common.state_audit import state_change_audit

        state_change_audit(action, "opportunity_radar", outcome, details,
                           fallback_principal="opportunity_radar",
                           log_label="radar audit failed", logger=logger)
    except Exception:  # noqa: BLE001 - 审计失败不拖垮雷达
        logger.warning("radar audit failed", exc_info=True)


def _space_owner_account(space_id: Any) -> Optional[str]:
    """finding 所属 Space 的唯一 owner 账号（membership 唯一权威）。

    无公司库/无 owner/多 owner 返回 None，交给通知权威解析唯一
    机主根账号；仍解析不到则 fail-closed 不广播（G1 P0）。
    """
    sid = _bounded_text(space_id) or ""
    if not sid or sid == "global_legacy":
        return None
    try:
        from src.company_space import company_space_store_if_exists

        store = company_space_store_if_exists()
        if store is None:
            return None
        owners = [
            pid for m in store.list_members(sid)
            if isinstance(m, dict) and m.get("role") == "owner"
            and (pid := _bounded_text(m.get("principal_id")))
        ]
    except Exception:  # noqa: BLE001 - 解析失败不猜账号
        logger.warning("radar space owner resolve failed", exc_info=True)
        return None
    return owners[0] if len(owners) == 1 else None


def _notify(finding: Dict[str, Any], notifier: Optional[Callable] = None) -> None:
    if notifier is None:
        from src.tasks.alert_push import emit_patrol_event

        notifier = emit_patrol_event
    clean = _clean_finding(finding) or {
        "verdict": "error", "id": None, "label": "",
        "reason": "信号判定异常", "plan": "已备方案：先复核数据源。",
        "space_id": None}
    title = {
        "opportunity": "机会雷达",
        "risk": "风险雷达",
        "watch": "雷达留意",
    }.get(clean["verdict"], "雷达")
    notifier(
        f"radar:{clean['id'] or 'unknown'}",
        f"{title}：{clean['label']}",
        f"{clean['reason']}。{clean['plan']}",
        account=_space_owner_account(clean.get("space_id")),
    )


async def scan_once(
    *,
    goal_report: Optional[List[Dict[str, Any]]] = None,
    path: Optional[Path] = None,
    notifier: Optional[Callable] = None,
    hasher: Optional[Callable[..., str]] = None,
    watch_timeout_ms: int = 200,
) -> Dict[str, Any]:
    """跑一轮雷达扫描（挂巡检链调用）：判定 → 备方案 → 提醒 → 落账。

    单条信号失败记 error 发现，不拖垮整轮；不代执行任何方案。
    """
    if notifier is not None and not callable(notifier):
        notifier = None
    if hasher is not None and not callable(hasher):
        hasher = None
    state = _load(path)
    findings: List[Dict[str, Any]] = []
    signals = _clean_signals(state["signals"])
    file_signals = [s for s in signals if s.get("kind") == "file"]
    event_paths: List[str] = []
    if file_signals:
        try:
            events = await collect_file_changes(
                [s.get("file_path") or "" for s in file_signals],
                timeout_ms=watch_timeout_ms)
            event_paths = [e["path"] for e in events]
        except Exception as exc:  # noqa: BLE001 - 事件面失败指纹兜底
            logger.warning("radar watchfiles collect failed: %s",
                           type(exc).__name__)
    for signal in signals:
        try:
            kind = signal.get("kind")
            if kind in _SERIES_KINDS:
                found = assess_series(signal)
                if found:
                    findings.append(found)
            elif kind == "schedule":
                findings.extend(assess_schedule(signal))
            elif kind == "file":
                found = assess_file(signal, hasher=hasher,
                                    event_paths=event_paths)
                if found:
                    findings.append(found)
                    if found["verdict"] == "watch":
                        # 指纹推进到新基线，同一变化不重复报
                        signal["fingerprint"] = _fingerprint(
                            signal.get("file_path") or "",
                            signal.get("space_id") or "", hasher)
        except Exception as exc:  # noqa: BLE001 - fail-closed 记 error
            findings.append(_finding(
                signal, "error", f"信号判定失败：{type(exc).__name__}",
                "已备方案：先修数据源/判定面，雷达不编造结论。"))
    try:
        findings.extend(goal_findings(goal_report or []))
    except Exception as exc:  # noqa: BLE001 - 目标面失败不拖垮整轮
        logger.warning("radar goal findings failed: %s",
                       type(exc).__name__)
        findings.append(_finding(
            {"id": "goal:scan", "space_id": "global_legacy",
             "kind": "task", "label": "目标雷达"},
            "error", f"目标判定失败：{type(exc).__name__}",
            "已备方案：先修目标判定面，雷达不编造结论。"))
    # 判定/监听在锁外（慢 IO 不占跨进程写锁）；落账在写事务内
    # 重读最新账本再合并：并发进程新加的信号/发现不被本轮快照
    # 整份覆盖，去重按最新账本重算，指纹推进按信号 id 回填。
    fingerprints = {s.get("id"): s.get("fingerprint")
                    for s in signals
                    if s.get("kind") == "file" and s.get("id")}
    with _txn(path):
        state = _load(path)
        known = {f["id"] for f in _clean_findings(state["findings"])
                 if f.get("id")}
        fresh = [f for f in findings if f["id"] not in known]
        for signal in state["signals"]:
            if isinstance(signal, dict) \
                    and _bounded_text(signal.get("id"), 128) \
                    in fingerprints:
                signal["fingerprint"] = fingerprints[
                    _bounded_text(signal.get("id"), 128)]
        state["findings"].extend(fresh)
        state["last_scan_at"] = time.time()
        _save(state, path)
    for finding in fresh:
        if finding["verdict"] in ("opportunity", "risk", "watch"):
            try:
                _notify(finding, notifier)
            except Exception:  # noqa: BLE001 - 提醒失败不拖垮扫描
                logger.warning("radar notify failed", exc_info=True)
        _audit("radar.finding", finding["verdict"], {
            "finding_id": finding["id"], "kind": finding["kind"],
            "space_id": finding["space_id"],
            "requires_approval": finding["requires_approval"]})
    return {
        "signals": len(_clean_signals(state["signals"])),
        "findings": findings,
        "fresh": len(fresh),
        "opportunities": sum(1 for f in findings
                             if f["verdict"] == "opportunity"),
        "risks": sum(1 for f in findings if f["verdict"] == "risk"),
        "watches": sum(1 for f in findings if f["verdict"] == "watch"),
        "errors": sum(1 for f in findings if f["verdict"] == "error"),
        "last_scan_at": state["last_scan_at"],
    }


def status(
    *, space_id: Optional[str] = None, path: Optional[Path] = None,
) -> Dict[str, Any]:
    """计数-only 状态面（前端单通道消费，不摊信号名单/路径）。"""
    state = _load(path)
    signals = _clean_signals(state["signals"])
    findings = _clean_findings(state["findings"])
    space = _bounded_text(space_id)
    if space_id:
        signals = [s for s in signals if s.get("space_id") == space]
        findings = [f for f in findings if f.get("space_id") == space]
    by_kind: Dict[str, int] = {}
    for signal in signals:
        by_kind[signal["kind"]] = by_kind.get(signal["kind"], 0) + 1
    return {
        "signals": len(signals),
        "signals_by_kind": by_kind,
        "findings": len(findings),
        "opportunities": sum(1 for f in findings
                             if f.get("verdict") == "opportunity"),
        "risks": sum(1 for f in findings if f.get("verdict") == "risk"),
        "watches": sum(1 for f in findings if f.get("verdict") == "watch"),
        "errors": sum(1 for f in findings if f.get("verdict") == "error"),
        "awaiting_approval": sum(
            1 for f in findings if f.get("requires_approval") is True),
        "last_scan_at": _judged_timestamp(state.get("last_scan_at")),
    }


def list_findings(
    *, space_id: str, limit: int = 50, path: Optional[Path] = None,
) -> List[Dict[str, Any]]:
    """按 Space 列发现（跨 Space 不串；space_id 必填 fail-closed）。"""
    space = _require_space(space_id)
    state = _load(path)
    rows = [f for f in _clean_findings(state["findings"])
            if f.get("space_id") == space]
    from src.common.count_value import nonneg_int

    limit = nonneg_int(limit)
    return rows[-limit:] if limit else []


def count_findings(
    *, space_id: str, path: Optional[Path] = None,
) -> int:
    """该 Space 发现总数（与 list_findings 同过滤口径）。"""
    space = _require_space(space_id)
    state = _load(path)
    return sum(1 for f in _clean_findings(state["findings"])
               if f.get("space_id") == space)


__all__ = [
    "RadarError", "SIGNAL_KINDS", "assess_file", "assess_schedule",
    "assess_series", "collect_file_changes", "goal_findings",
    "count_findings", "ingest_signal", "list_findings", "scan_once",
    "status",
]
