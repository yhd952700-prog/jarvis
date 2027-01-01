"""成本异常每日扫描作业（CAP-18）：判定/暂停仍归既有唯一权威。

缺口核销：``scan_and_pause`` 此前只有手动 POST 入口，无人值守时
花费突增不会被发现。本模块只补周期触发：每日一跑（低优先级、
slot 派生 job_key 单例链，同 heartbeat 口径），判定走
``src/ai/cost_anomaly.py``（TS 核心唯一判定），暂停走 ops 单账本，
本模块不造第二判定、不造第二暂停状态。先排下一日再扫描，扫描
失败进重试/死信也不断链；核心不可用时 scan_and_pause 如实抛错
（fail-closed，一个也不暂停），不静默吞。

时隙判定（naive/aware UTC 分支、slot floor 除与 int 转换、
job_key 前缀、next_slot +1 与 run_at <= naive_now 顺延、
enqueue/seed 计划、summary 形状与 audit 事件、seed job_id
int 转换）归 TS 唯一权威
``sidecar/src/cost-anomaly-job-judgement.ts``（IPC
``cost.anomaly_job``，global_legacy 信封，174A），Python 旧判定
已删。本模块只做薄适配：按旧求值序提取 typed facts（探针异常
有无、数值事实、真值、计数）送 TS 裁定，探针异常按 TS 选定的
来源本地重抛；datetime 探针、scheduler、usage 行、扫描/暂停
本体与 audit 账本留 Python 数据面，tier/actions/错误原文不进
IPC 本地回填。核心不可用 fail-closed 抛错，绝不本地编造
slot / run_at / job_key（宁可链停响亮报错，不双 seed）。
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Dict

from src.dual_engine import cost_anomaly_job_judgement as _contract
from src.tasks.job_blocking import run_job_blocking
from src.tasks.local_scheduler import LocalScheduler

logger = logging.getLogger(__name__)

COST_ANOMALY_JOB = "jarvis.cost_anomaly.daily"
COST_ANOMALY_KEY_PREFIX = "jarvis.cost_anomaly.daily"
INTERVAL_SECONDS = 24 * 3600.0


def _judge(method, params):
    """One judgement call to the TS sole authority; fail closed."""
    return _contract.judge(method, params)


def _err(exc):
    return type(exc).__name__ if exc is not None else None


def _num_fact(value):
    """Exact int/bool/float fact, else None (probed locally)."""
    if type(value) is bool:
        return {"kind": "bool", "value": value}
    if type(value) is int:
        return {"kind": "int", "value": str(value)}
    if type(value) is float:
        if value != value:
            return {"kind": "nan"}
        if value == float("inf"):
            return {"kind": "inf"}
        if value == float("-inf"):
            return {"kind": "neg_inf"}
        return {"kind": "float", "value": value}
    return None


def _raise_verdict(verdict, sources):
    if verdict.get("action") == "raise":
        raise sources[verdict["source"]]
    if verdict.get("action") == "raise_error":
        raise {
            "ValueError": ValueError,
            "OverflowError": OverflowError,
            "ZeroDivisionError": ZeroDivisionError,
        }[verdict["error_type"]](verdict["message"])


def _slot(now: datetime) -> int:
    tzinfo_exc = None
    tzinfo = None
    try:
        tzinfo = now.tzinfo
    except BaseException as exc:  # probe outcome; TS selects
        tzinfo_exc = exc
    verdict = _judge("aware_branch", {
        "tzinfo_error": _err(tzinfo_exc),
        "tzinfo_none": tzinfo is None,
    })
    _raise_verdict(verdict, {"tzinfo": tzinfo_exc})
    replace_exc = timestamp_exc = None
    aware = now
    if verdict["action"] == "replace":
        try:
            aware = now.replace(tzinfo=timezone.utc)
        except BaseException as exc:
            replace_exc = exc
    timestamp_value = None
    if replace_exc is None:
        try:
            timestamp_value = aware.timestamp()
        except BaseException as exc:
            timestamp_exc = exc
    params: dict[str, Any] = {
        "replace_error": _err(replace_exc),
        "timestamp_error": _err(timestamp_exc),
    }
    sources = {"replace": replace_exc, "timestamp": timestamp_exc}
    if replace_exc is None and timestamp_exc is None:
        fact = _num_fact(timestamp_value)
        if fact is not None:
            params["timestamp"] = fact
        else:
            params["mode"] = "probed"
            floordiv_exc = int_exc = None
            result = None
            try:
                result = timestamp_value // INTERVAL_SECONDS
            except BaseException as exc:
                floordiv_exc = exc
            params["floordiv_error"] = _err(floordiv_exc)
            sources["floordiv"] = floordiv_exc
            if floordiv_exc is None:
                result_fact = _num_fact(result)
                if result_fact is not None:
                    params["result"] = result_fact
                else:
                    try:
                        params["int_value"] = str(int(result))
                    except BaseException as exc:
                        int_exc = exc
                    params["int_error"] = _err(int_exc)
                    sources["int"] = int_exc
    verdict = _judge("slot", params)
    _raise_verdict(verdict, sources)
    return int(verdict["value"])


def _job_key(slot: int) -> str:
    params: dict[str, Any] = {}
    sources: dict[str, Any] = {}
    if type(slot) is int or type(slot) is bool:
        params["slot"] = _num_fact(slot)
    else:
        format_exc = None
        try:
            params["probed_text"] = format(slot, "")
        except BaseException as exc:  # probe outcome; TS selects
            format_exc = exc
        params["format_error"] = _err(format_exc)
        sources["format"] = format_exc
    verdict = _judge("job_key", params)
    _raise_verdict(verdict, sources)
    return verdict["job_key"]


def _run_at(product):
    """Old fromtimestamp(...).replace(tzinfo=None) probes."""
    fromtimestamp_exc = replace_exc = None
    run_at = None
    try:
        aware = datetime.fromtimestamp(product, tz=timezone.utc)
    except BaseException as exc:  # probe outcome; TS selects
        fromtimestamp_exc = exc
    if fromtimestamp_exc is None:
        try:
            run_at = aware.replace(tzinfo=None)
        except BaseException as exc:
            replace_exc = exc
    return run_at, fromtimestamp_exc, replace_exc


def _next_slot(now: datetime) -> tuple[int, datetime]:
    verdict = _judge("next_slot_start", {"slot": str(_slot(now))})
    _raise_verdict(verdict, {})
    slot = verdict["slot"]
    product = verdict["product"]
    naive_now = None
    naive_ready = False
    while True:
        run_at, fromtimestamp_exc, replace_exc = _run_at(product)
        params: dict[str, Any] = {
            "slot": slot,
            "fromtimestamp_error": _err(fromtimestamp_exc),
            "replace_error": _err(replace_exc),
        }
        sources: dict[str, Any] = {
            "fromtimestamp": fromtimestamp_exc,
            "replace": replace_exc,
        }
        if fromtimestamp_exc is None and replace_exc is None:
            if not naive_ready:
                tzinfo_exc = None
                tzinfo = None
                try:
                    tzinfo = now.tzinfo
                except BaseException as exc:
                    tzinfo_exc = exc
                branch = _judge("naive_branch", {
                    "tzinfo_error": _err(tzinfo_exc),
                    "tzinfo_none": tzinfo is None,
                })
                _raise_verdict(branch, {"tzinfo": tzinfo_exc})
                naive_exc = None
                if branch["action"] == "given":
                    naive_now = now
                else:
                    try:
                        naive_now = now.astimezone(
                            timezone.utc).replace(tzinfo=None)
                    except BaseException as exc:
                        naive_exc = exc
                params["naive_error"] = _err(naive_exc)
                sources["naive"] = naive_exc
                naive_ready = True
                if naive_exc is not None:
                    verdict = _judge("next_slot_step", params)
                    _raise_verdict(verdict, sources)
            cmp_exc = bool_exc = None
            le_now = False
            try:
                cmp_result = run_at <= naive_now
            except BaseException as exc:
                cmp_exc = exc
            if cmp_exc is None:
                try:
                    le_now = bool(cmp_result)
                except BaseException as exc:
                    bool_exc = exc
            params["cmp_error"] = _err(cmp_exc)
            params["bool_error"] = _err(bool_exc)
            params["run_at_le_now"] = le_now
            sources["cmp"] = cmp_exc
            sources["bool"] = bool_exc
        verdict = _judge("next_slot_step", params)
        _raise_verdict(verdict, sources)
        if verdict["action"] == "done":
            return int(verdict["slot"]), run_at
        slot = verdict["slot"]
        product = verdict["product"]


def _usage_rows():
    # Full 30-day paged window, not the 200-row ops window:
    # the truncated window starved per-bot series below
    # MIN_DAYS and made spikes undetectable (2026-12-24).
    from src.ai.ops_console import _cost_anomaly_usage_rows
    return _cost_anomaly_usage_rows()


def _scan_and_pause(rows_and_truncated):
    from src.ai.cost_anomaly import scan_and_pause
    rows, truncated = rows_and_truncated
    return scan_and_pause(
        rows, rows_truncated=truncated, actor="cost_anomaly_daily")


def _cost_chain(now):
    """slot + plan + job_key 三次判定批处理（同步，run_job_blocking 用）。"""
    slot, run_at = _next_slot(now)
    plan = _judge("plan", {})
    return slot, run_at, plan, _job_key(slot)


async def cost_anomaly_daily(
    scheduler: LocalScheduler, **_: Any
) -> Dict[str, Any]:
    """跑一次成本异常扫描并自续排下一日（先排后跑，不断链）。"""
    slot, run_at, plan, job_key = await run_job_blocking(
        _cost_chain, scheduler.now())
    await scheduler.enqueue_async(
        plan["job"],
        run_at=run_at,
        job_key=job_key,
        payload={},
        priority=plan["priority"],
    )
    try:
        report = await run_job_blocking(
            lambda: _scan_and_pause(_usage_rows()))
    except Exception as exc:  # noqa: BLE001 - 失败进死信，不能静默
        logger.exception("成本异常每日扫描失败：%s", exc)
        scheduler.audit_event(
            plan["error_event"],
            plan["error_status"],
            {"error": str(exc), "scheduler_owner": scheduler.owner},
        )
        raise
    params: dict[str, Any] = {}
    sources: dict[str, Any] = {}
    tier = actions = None
    next_run_at = None

    def probe(name, fn):
        try:
            return fn(), True
        except BaseException as exc:  # probe outcome; TS selects
            params[f"{name}_error"] = _err(exc)
            sources[name] = exc
            return None, False

    tier, ok = probe("tier_get", lambda: report.get("tier", ""))
    anomalies = None
    if ok:
        anomalies, ok = probe(
            "anomalies_get", lambda: report.get("anomalies"))
    if ok:
        truthy, ok = probe(
            "anomalies_bool", lambda: bool(anomalies))
        if ok:
            params["anomalies_truthy"] = truthy
            if truthy:
                length, ok = probe(
                    "anomalies_len", lambda: len(anomalies))
                if ok:
                    params["anomalies_len"] = length
    if ok:
        actions, ok = probe(
            "actions_get", lambda: report.get("actions"))
    if ok:
        truthy, ok = probe("actions_bool", lambda: bool(actions))
        if ok:
            params["actions_truthy"] = truthy
    if ok:
        next_run_at, ok = probe(
            "isoformat", lambda: run_at.isoformat())
    verdict = await run_job_blocking(_judge, "summary", params)
    _raise_verdict(verdict, sources)
    summary = {
        "tier": tier,
        "anomalies": verdict["anomalies"],
        "actions": actions if verdict["actions_source"] == "given"
        else [],
        "next_run_at": next_run_at,
    }
    scheduler.audit_event(
        verdict["audit_event"],
        verdict["audit_status"],
        {**summary, "scheduler_owner": scheduler.owner},
    )
    return summary


def seed_cost_anomaly(scheduler: LocalScheduler) -> int:
    """播种单例链：收敛存量重复链，首跑排下一 slot（避启动突发）。"""
    slot, run_at = _next_slot(scheduler.now())
    plan = _judge("plan", {})
    result = scheduler.converge_singleton_job(
        plan["job"],
        seed_job_key=_job_key(slot),
        seed_run_at=run_at,
        seed_payload={},
        priority=plan["priority"],
    )
    params: dict[str, Any] = {}
    sources: dict[str, Any] = {}
    subscript_exc = None
    job_id = None
    try:
        job_id = result["job_id"]
    except BaseException as exc:  # probe outcome; TS selects
        subscript_exc = exc
    params["subscript_error"] = _err(subscript_exc)
    sources["subscript"] = subscript_exc
    if subscript_exc is None:
        fact = _num_fact(job_id)
        if fact is not None:
            params["job_id"] = fact
        else:
            params["mode"] = "probed"
            int_exc = None
            try:
                params["int_value"] = str(int(job_id))
            except BaseException as exc:
                int_exc = exc
            params["int_error"] = _err(int_exc)
            sources["int"] = int_exc
    verdict = _judge("seed_result", params)
    _raise_verdict(verdict, sources)
    return int(verdict["value"])


def _make_cost_anomaly_handler(scheduler: LocalScheduler):
    async def handler(**payload: Any) -> Dict[str, Any]:
        return await cost_anomaly_daily(scheduler, **payload)
    return handler
