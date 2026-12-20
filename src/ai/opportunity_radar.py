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
import time
import uuid
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger("jarvis.opportunity_radar")

SIGNAL_KINDS = ("price", "inventory", "file", "schedule", "task")
_SERIES_KINDS = ("price", "inventory")
_MAX_SERIES = 500
_MAX_INTERVALS = 200
_MAX_FINDINGS = 500


class RadarError(ValueError):
    """雷达契约非法（fail-closed）。"""


def _store_path(path: Optional[Path] = None) -> Path:
    if path is not None:
        return Path(path)
    from src.common.data_paths import workspace_store_path

    return Path(workspace_store_path(
        "radar-signals.json", env_var="JARVIS_RADAR_STORE"))


def _load(path: Optional[Path] = None) -> Dict[str, Any]:
    target = _store_path(path)
    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
    except Exception:
        return {"signals": [], "findings": [], "last_scan_at": None}
    if not isinstance(raw, dict):
        return {"signals": [], "findings": [], "last_scan_at": None}
    raw.setdefault("signals", [])
    raw.setdefault("findings", [])
    raw.setdefault("last_scan_at", None)
    return raw


def _save(state: Dict[str, Any], path: Optional[Path] = None) -> None:
    from src.common.atomic_write import atomic_write_json

    state["findings"] = list(state.get("findings") or [])[-_MAX_FINDINGS:]
    atomic_write_json(_store_path(path), state)


def _require_space(space_id: Any) -> str:
    space = str(space_id or "").strip()
    if not space:
        raise RadarError("信号必须带 space_id（Space 隔离，fail-closed）")
    return space


def ingest_signal(
    *,
    space_id: str,
    kind: str,
    label: str,
    values: Optional[List[Any]] = None,
    intervals: Optional[List[Dict[str, Any]]] = None,
    file_path: Optional[str] = None,
    favorable: str = "down",
    path: Optional[Path] = None,
    hasher: Optional[Callable[..., str]] = None,
) -> Dict[str, Any]:
    """登记一条盯守信号进单一账本。非法输入 fail-closed 拒绝。"""
    space = _require_space(space_id)
    kind = str(kind or "").strip()
    if kind not in SIGNAL_KINDS:
        raise RadarError(f"未知信号种类：{kind!r}")
    label = str(label or "").strip()
    if not label:
        raise RadarError("信号必须有 label")
    if favorable not in ("up", "down"):
        raise RadarError("favorable 只能是 up/down")
    signal: Dict[str, Any] = {
        "id": uuid.uuid4().hex[:16],
        "space_id": space,
        "kind": kind,
        "label": label[:80],
        "favorable": favorable,
        "created_at": time.time(),
    }
    if kind in _SERIES_KINDS:
        from src.common.descriptive_stats import zscore_outlier_indices

        series = list(values or [])
        if not series:
            raise RadarError("价格/库存信号必须带 values 序列")
        if len(series) > _MAX_SERIES:
            raise RadarError(f"序列超上限 {_MAX_SERIES}")
        try:
            zscore_outlier_indices(series)  # 校验样本合法（fail-closed）
        except ValueError as exc:
            raise RadarError(f"序列样本非法：{exc}") from exc
        signal["values"] = [float(v) for v in series]
    elif kind == "schedule":
        rows = list(intervals or [])
        if not rows:
            raise RadarError("日程信号必须带 intervals")
        if len(rows) > _MAX_INTERVALS:
            raise RadarError(f"区间超上限 {_MAX_INTERVALS}")
        signal["intervals"] = [_validate_interval(r) for r in rows]
    elif kind == "file":
        target = str(file_path or "").strip()
        if not target:
            raise RadarError("文件信号必须带 file_path")
        signal["file_path"] = target
        signal["fingerprint"] = _fingerprint(target, space, hasher)
    state = _load(path)
    state["signals"].append(signal)
    _save(state, path)
    return signal


def _validate_interval(row: Any) -> Dict[str, Any]:
    from src.common.iso_time import parse_iso_datetime

    if not isinstance(row, dict):
        raise RadarError("日程区间必须是对象")
    start_raw, end_raw = row.get("start"), row.get("end")
    try:
        start = parse_iso_datetime(str(start_raw or ""))
        end = parse_iso_datetime(str(end_raw or ""))
    except (TypeError, ValueError) as exc:
        raise RadarError(f"日程时间非法：{exc}") from exc
    if end <= start:
        raise RadarError("日程区间 end 必须晚于 start")
    return {
        "label": str(row.get("label") or "日程")[:80],
        "start": str(start_raw),
        "end": str(end_raw),
        "_start_ts": start.timestamp(),
        "_end_ts": end.timestamp(),
    }


def _fingerprint(
    file_path: str, space_id: str,
    hasher: Optional[Callable[..., str]] = None,
) -> Optional[str]:
    target = Path(file_path)
    if not target.is_file():
        return None
    if hasher is None:
        from src.common.file_hash import sha256_file

        hasher = sha256_file
    return hasher(str(target), space_id=space_id)


def _finding(
    signal: Dict[str, Any], verdict: str, reason: str, plan: str,
    *, requires_approval: bool = False, detail: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    digest = hashlib.sha256(json.dumps(
        [signal.get("space_id"), signal.get("id"), verdict, reason],
        ensure_ascii=False).encode("utf-8")).hexdigest()[:16]
    return {
        "id": digest,
        "space_id": signal.get("space_id"),
        "signal_id": signal.get("id"),
        "kind": signal.get("kind"),
        "label": signal.get("label"),
        "verdict": verdict,  # opportunity / risk / watch / error
        "reason": reason,
        "plan": plan,
        "requires_approval": requires_approval,
        "detail": detail or {},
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
    values = list(signal.get("values") or [])
    if len(values) < 3:
        outcome = _assess("series", signal.get("space_id"), {
            "sample_count": len(values), "kind_code": 0,
            "favourable_code": 2, "trend_code": 2,
            "confidence": 0.0, "latest_outlier": False,
        })
        return None if outcome["verdict_code"] < 0 else _series_finding(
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
    if outcome["verdict_code"] < 0:
        return None
    return _series_finding(signal, outcome, detail)


def _series_finding(signal: Dict[str, Any], outcome: Dict[str, Any],
                    detail: Dict[str, Any]) -> Dict[str, Any]:
    label = signal.get("label")
    plan_code = outcome["plan_code"]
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
        signal, _VERDICTS[outcome["verdict_code"]], reason, plan,
        requires_approval=bool(outcome["requires_approval"]),
        detail=detail)


def _epoch_fact(row: Dict[str, Any], key: str) -> Any:
    raw = row.get(key)
    if not raw:
        return 0.0
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        return str(raw)  # TS 核心 fail-closed 拒绝，不编造
    return float(raw)


def assess_schedule(signal: Dict[str, Any]) -> List[Dict[str, Any]]:
    """日程冲突：dateutil 解析在入账面，重叠判定在 TS 核心。"""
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
    for left_index, right_index in outcome["pairs"]:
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
    from watchfiles import awatch

    existing = [p for p in paths if Path(p).exists()]
    if not existing:
        return []
    changes: List[Dict[str, str]] = []
    async for batch in awatch(
            *existing, debounce=50, step=25,
            rust_timeout=max(int(timeout_ms), 1),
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
    file_path = str(signal.get("file_path") or "")
    current = _fingerprint(file_path, str(signal.get("space_id")), hasher)
    baseline = signal.get("fingerprint")
    hinted = bool(event_paths) and any(
        Path(p).resolve() == Path(file_path).resolve()
        for p in (event_paths or []))
    outcome = _assess("file", signal.get("space_id"), {
        "baseline_present": baseline is not None,
        "current_present": current is not None,
        "fingerprint_equal": baseline is not None and current == baseline,
        "hinted": hinted,
    })
    if outcome["verdict_code"] < 0:
        return None
    label = signal.get("label")
    plan_code = outcome["plan_code"]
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
    entries = list(goal_report or [])
    outcome = _assess("goals", None, {
        "entries": [
            {"index": i,
             "verdict_code": {"overdue": 0, "stalled": 1}.get(
                 entry.get("verdict"), 2)}
            for i, entry in enumerate(entries)
        ],
    })
    findings = []
    for converted in outcome["converted"]:
        entry = entries[converted["index"]]
        signal = {
            "id": f"goal:{entry.get('goal_id')}",
            "space_id": entry.get("space_id") or "global_legacy",
            "kind": "task",
            "label": f"目标 {entry.get('goal_id')}",
        }
        findings.append(_finding(
            signal, "risk",
            f"目标{'到期未完成' if converted['verdict_code'] == 0 else '长时间无进展'}",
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
    sid = str(space_id or "").strip()
    if not sid or sid == "global_legacy":
        return None
    try:
        from src.company_space import company_space_store_if_exists

        store = company_space_store_if_exists()
        if store is None:
            return None
        owners = [
            str(m.get("principal_id") or "").strip()
            for m in store.list_members(sid)
            if m.get("role") == "owner" and str(m.get("principal_id") or "").strip()
        ]
    except Exception:  # noqa: BLE001 - 解析失败不猜账号
        logger.warning("radar space owner resolve failed", exc_info=True)
        return None
    return owners[0] if len(owners) == 1 else None


def _notify(finding: Dict[str, Any], notifier: Optional[Callable] = None) -> None:
    if notifier is None:
        from src.tasks.alert_push import emit_patrol_event

        notifier = emit_patrol_event
    title = {
        "opportunity": "机会雷达",
        "risk": "风险雷达",
        "watch": "雷达留意",
    }.get(finding["verdict"], "雷达")
    notifier(
        f"radar:{finding['id']}",
        f"{title}：{finding['label']}",
        f"{finding['reason']}。{finding['plan']}",
        account=_space_owner_account(finding.get("space_id")),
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
    state = _load(path)
    findings: List[Dict[str, Any]] = []
    file_signals = [s for s in state["signals"] if s.get("kind") == "file"]
    event_paths: List[str] = []
    if file_signals:
        try:
            events = await collect_file_changes(
                [str(s.get("file_path")) for s in file_signals],
                timeout_ms=watch_timeout_ms)
            event_paths = [e["path"] for e in events]
        except Exception as exc:  # noqa: BLE001 - 事件面失败指纹兜底
            logger.warning("radar watchfiles collect failed: %s",
                           type(exc).__name__)
    for signal in state["signals"]:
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
                            str(signal.get("file_path")),
                            str(signal.get("space_id")), hasher)
        except Exception as exc:  # noqa: BLE001 - fail-closed 记 error
            findings.append(_finding(
                signal, "error", f"信号判定失败：{type(exc).__name__}",
                "已备方案：先修数据源/判定面，雷达不编造结论。"))
    findings.extend(goal_findings(goal_report or []))
    known = {f.get("id") for f in state["findings"]}
    fresh = [f for f in findings if f["id"] not in known]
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
    state["findings"].extend(fresh)
    state["last_scan_at"] = time.time()
    _save(state, path)
    return {
        "signals": len(state["signals"]),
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
    signals = state["signals"]
    findings = state["findings"]
    if space_id:
        signals = [s for s in signals if s.get("space_id") == space_id]
        findings = [f for f in findings if f.get("space_id") == space_id]
    by_kind: Dict[str, int] = {}
    for signal in signals:
        by_kind[str(signal.get("kind"))] = by_kind.get(
            str(signal.get("kind")), 0) + 1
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
            1 for f in findings if f.get("requires_approval")),
        "last_scan_at": state.get("last_scan_at"),
    }


def list_findings(
    *, space_id: str, limit: int = 50, path: Optional[Path] = None,
) -> List[Dict[str, Any]]:
    """按 Space 列发现（跨 Space 不串；space_id 必填 fail-closed）。"""
    space = _require_space(space_id)
    state = _load(path)
    rows = [f for f in state["findings"] if f.get("space_id") == space]
    return rows[-max(int(limit), 0):] if limit else []


__all__ = [
    "RadarError", "SIGNAL_KINDS", "assess_file", "assess_schedule",
    "assess_series", "collect_file_changes", "goal_findings",
    "ingest_signal", "list_findings", "scan_once", "status",
]
