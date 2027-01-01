"""每周扫描排程：复用 ``src.tasks.local_scheduler.LocalScheduler``。

约定严格按排程器自己的接口：``register(job_name, async_handler)`` 注册处理器，
``enqueue(job_name, run_at=..., job_key=...)`` 入队；``job_key`` 在 active 状态内
幂等，因此同一天重复 seed 不会产生第二条。

**单实例独占库**：本模块只注册/入队，不创建第二个运行循环。处理器运行结束后
用同一个 scheduler 实例续排下一周，绝不另起一个 scheduler 去抢同一个库。

真实网络默认关闭（与阶段一一致）；周报要真正联网，需要显式设置
``JARVIS_INTEL_ALLOW_NETWORK=1``，否则本轮会如实记为「未获取」。

排程判定（+7 天次跑、ISO 周 job_key、seed/execute 的 now 源选择、
scheduler 时钟分支、allow_network 显式/环境开关门、报告 stamp 文件名、
无跟踪仓库 skipped 摘要形状）归 TS 唯一权威
``sidecar/src/intel-weekly-judgement.ts``（IPC ``intel.weekly``，
global_legacy 信封，173A），Python 旧判定已删。本模块只做薄适配：
按旧求值序提取 typed facts（探针异常有无、年/周数值事实、真值、
归一化开关值）送 TS 裁定，探针异常按 TS 选定的来源本地重抛；
datetime 探针、排程器、扫描本体、预算、存储与报告渲染计数留
Python 数据面。核心不可用 fail-closed 抛错，绝不本地编造
run_at / job_key / allow_network（宁可链停响亮报错，不双 seed、
不猜网络门）。
"""

from __future__ import annotations

import os
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from src._time import utc_now
from src.dual_engine import intel_weekly_judgement as _contract
from src.intel.github_client import GitHubClient
from src.intel.models import ScanBudget
from src.intel.osv_client import OsvClient
from src.intel.scanner import IntelScanner, IntelScanResult
from src.intel.store import IntelStore
from src.tasks.job_blocking import run_job_blocking

WEEKLY_SCAN_JOB = "jarvis.intel.weekly_scan"
WEEKLY_JOB_KEY_PREFIX = "jarvis.intel.weekly_scan"
DEFAULT_INTERVAL_DAYS = 7
DEFAULT_MAX_REPOS = 20
DEFAULT_MAX_API_CALLS = 150
DEFAULT_MAX_TOKENS = 20000


def _weekly_judge(method, params):
    """One judgement call to the TS sole authority; fail closed."""
    return _contract.judge(method, params)


def _weekly_err(exc):
    return type(exc).__name__ if exc is not None else None


def _value_fact(value, spec):
    """Exact int/bool/float fact; other types keep their
    Python format probe locally (data plane) and only the
    formatted text or the probe error crosses."""
    if type(value) is bool:
        return {"kind": "bool", "value": value}, None
    if type(value) is int:
        if abs(value) > 10**18:
            return {"kind": "int", "value": "0"}, ValueError("int fact too large")
        return {"kind": "int", "value": str(value)}, None
    if type(value) is float:
        if value != value:
            return {"kind": "nan"}, None
        if value == float("inf"):
            return {"kind": "inf"}, None
        if value == float("-inf"):
            return {"kind": "neg_inf"}, None
        return {"kind": "float", "value": value}, None
    try:
        text = format(value, spec)
        if type(text) is not str or len(text) > 64:
            raise ValueError("probed fact too large")
        return {"kind": "probed", "text": text}, None
    except BaseException as exc:  # probe outcome; TS selects
        return None, exc


def _raise_verdict(verdict, sources):
    if type(verdict) is not dict:
        raise RuntimeError("weekly core returned invalid verdict")
    if verdict.get("action") == "raise":
        source = verdict.get("source")
        if set(verdict) != {"action", "source"} or source not in sources:
            raise RuntimeError("weekly core returned invalid verdict")
        raise sources[source]
    if verdict.get("action") == "raise_error":
        from src.common.intel_value import exact_text

        message = exact_text(verdict.get("message"), 256)
        if (set(verdict) != {"action", "error_type", "message"}
                or verdict.get("error_type") != "ValueError"
                or message is None):
            raise RuntimeError("weekly core returned invalid verdict")
        raise ValueError(message)


@dataclass
class ScanContext:
    """一次周报扫描所需的依赖；测试可替换整个上下文。"""

    scanner: IntelScanner
    store: IntelStore
    close: Callable[[], None] = lambda: None


def default_scan_context(budget: ScanBudget, allow_network: bool) -> ScanContext:
    store = IntelStore(os.environ.get("OSI_DB_PATH") or None)
    client = GitHubClient(
        allow_network=allow_network,
        budget=budget,
        token=os.environ.get("GITHUB_TOKEN") or None,
    )
    osv = OsvClient(allow_network=allow_network, budget=budget)
    scanner = IntelScanner(store, client, osv_client=osv)

    def close() -> None:
        osv.close()
        client.close()
        store.close()

    return ScanContext(scanner=scanner, store=store, close=close)


def next_weekly_run(now: datetime) -> datetime:
    from src.common.scheduler_value import datetime_or_none

    judged = datetime_or_none(now)
    if judged is None:
        raise ValueError("now must be a datetime")
    from src.common.intel_value import judged_weekly_days

    days = judged_weekly_days(_weekly_judge("next_run", {}))
    if days is None:
        raise RuntimeError("weekly core returned invalid next_run verdict")
    return judged + timedelta(days=days)


def weekly_job_key(run_at: datetime) -> str:
    """按 ISO 周取幂等键（``2026-W46``）。

    原来按 ``run_at.date()`` 取键：重启后 ``now + 7 天`` 会滑到不同日期，
    同一周能 seed 出两条扫描。ISO 周把"同一周"钉死，重启/重复 seed 都幂等。
    判定（前缀、年/周格式）在 TS 核心；isocalendar/年/周探针留本地，
    按旧求值序提取、异常按 TS 选定来源重抛。
    """
    from src.common.scheduler_value import datetime_or_none

    if datetime_or_none(run_at) is None:
        raise ValueError("run_at must be a datetime")
    iso_exc = year_exc = week_exc = None
    year_fact = week_fact = None
    try:
        iso = run_at.isocalendar()
    except BaseException as exc:  # probe outcome; TS selects
        iso_exc = exc
    if iso_exc is None:
        try:
            year_value = iso.year
        except BaseException as exc:
            year_exc = exc
        if year_exc is None:
            year_fact, year_exc = _value_fact(year_value, "")
        if year_exc is None:
            try:
                week_value = iso.week
            except BaseException as exc:
                week_exc = exc
            if week_exc is None:
                week_fact, week_exc = _value_fact(week_value, "02d")
    verdict = _weekly_judge("job_key", {
        "iso_error": _weekly_err(iso_exc),
        "year_error": _weekly_err(year_exc),
        "week_error": _weekly_err(week_exc),
        "year": year_fact,
        "week": week_fact,
    })
    _raise_verdict(verdict, {
        "iso": iso_exc, "year": year_exc, "week": week_exc})
    from src.common.intel_value import judged_job_key

    job_key = judged_job_key(verdict)
    if job_key is None:
        raise RuntimeError("weekly core returned invalid job_key verdict")
    return job_key


def register_weekly_jobs(scheduler: Any) -> list[str]:
    """按排程器约定注册周报处理器；返回当前已注册的 job 名称。"""
    async def handler(**payload: Any) -> dict[str, Any]:
        # 扫描是阻塞 I/O；放到线程里，避免卡住排程器的心跳和租约刷新。
        return await run_job_blocking(execute_weekly_scan, scheduler, **payload)

    from src.common.scheduler_value import (
        callable_attr_or_none, name_list)

    register = callable_attr_or_none(scheduler, "register")
    registered = callable_attr_or_none(scheduler, "registered_jobs")
    if register is None or registered is None:
        raise ValueError("scheduler must provide register/registered_jobs")
    register(WEEKLY_SCAN_JOB, handler)
    return name_list(registered())


def seed_weekly_jobs(
    scheduler: Any,
    *,
    now: datetime | None = None,
) -> int:
    """预约下一周的一次扫描（不是立刻跑）；同一周重复调用幂等。"""
    from src.common.scheduler_value import (
        callable_attr_or_none, job_id_or_none)

    enqueue = callable_attr_or_none(scheduler, "enqueue")
    if enqueue is None:
        raise ValueError("scheduler must provide enqueue")
    run_at = next_weekly_run(_resolve_now(now, scheduler))
    return job_id_or_none(enqueue(
        WEEKLY_SCAN_JOB,
        run_at=run_at,
        job_key=weekly_job_key(run_at),
        payload={},
    ))


def _resolve_now(now: Any, scheduler: Any) -> datetime:
    """旧 ``now or scheduler_now(scheduler)``：真值探针留本地，
    源选择判定在 TS 核心。"""
    bool_exc = None
    truthy = False
    try:
        truthy = bool(now)
    except BaseException as exc:  # probe outcome; TS selects
        bool_exc = exc
    verdict = _weekly_judge("now_source", {
        "bool_error": _weekly_err(bool_exc),
        "now_truthy": truthy,
    })
    _raise_verdict(verdict, {"bool": bool_exc})
    from src.common.intel_value import judged_action
    from src.common.scheduler_value import datetime_or_none

    action = judged_action(verdict, ("given", "clock"))
    if action is None:
        raise RuntimeError("weekly core returned invalid now_source verdict")
    if action == "given":
        judged = datetime_or_none(now)
        if judged is None:
            raise ValueError("now must be a datetime")
        return judged
    judged = datetime_or_none(scheduler_now(scheduler))
    if judged is None:
        raise ValueError("scheduler clock must return a datetime")
    return judged


def scheduler_now(scheduler: Any) -> datetime:
    getattr_exc = callable_exc = None
    now_fn = None
    try:
        now_fn = getattr(scheduler, "_now", None)
    except AttributeError:
        now_fn = None
    except BaseException as exc:  # probe outcome; TS selects
        getattr_exc = exc
    now_fn_callable = False
    if getattr_exc is None:
        try:
            now_fn_callable = callable(now_fn)
        except BaseException as exc:
            callable_exc = exc
    verdict = _weekly_judge("scheduler_now", {
        "getattr_error": _weekly_err(getattr_exc),
        "callable_error": _weekly_err(callable_exc),
        "now_fn_callable": now_fn_callable,
    })
    _raise_verdict(verdict, {
        "getattr": getattr_exc, "callable": callable_exc})
    from src.common.intel_value import judged_action

    action = judged_action(verdict, ("call", "utc"))
    if action is None:
        raise RuntimeError("weekly core returned invalid scheduler_now verdict")
    if action == "call":
        return now_fn()
    return utc_now()


def _allow_network(explicit: bool | None) -> bool:
    if explicit is not None:
        from src.common.intel_value import judged_action

        if judged_action(_weekly_judge(
                "allow_network", {"explicit_present": True}),
                ("explicit",)) is None:
            raise RuntimeError("weekly core returned invalid allow verdict")
        # Only a real True opens the network; "false"/1/container
        # payload values must never read as permission.
        return explicit is True
    normalized = os.environ.get(
        "JARVIS_INTEL_ALLOW_NETWORK", "").strip().lower()
    from src.common.intel_value import judged_allow_env

    allow = judged_allow_env(_weekly_judge("allow_network", {
        "explicit_present": False,
        "env_normalized": normalized,
    }))
    if allow is None:
        raise RuntimeError("weekly core returned invalid allow verdict")
    return allow


def _report_path(report_dir: Any, timestamp: Any) -> str | None:
    """旧 report_dir 真值分支 + stamp 文件名派生：判定在 TS
    核心；非 exact-str timestamp 的 replace/slice 探针留本地。"""
    bool_exc = stamp_exc = None
    truthy = False
    try:
        truthy = bool(report_dir)
    except BaseException as exc:  # probe outcome; TS selects
        bool_exc = exc
    probed_filename = None
    timestamp_fact = None
    if bool_exc is None and truthy:
        if type(timestamp) is str:
            timestamp_fact = timestamp
        else:
            try:
                stamp = timestamp.replace(
                    ":", "").replace("-", "")[:15]
                probed_filename = f"osi-weekly-{stamp}.md"
            except BaseException as exc:
                stamp_exc = exc
    verdict = _weekly_judge("report_stamp", {
        "bool_error": _weekly_err(bool_exc),
        "report_dir_truthy": truthy,
        "stamp_error": _weekly_err(stamp_exc),
        "probed_filename": probed_filename,
        "timestamp": timestamp_fact,
    })
    _raise_verdict(verdict, {"bool": bool_exc, "stamp": stamp_exc})
    from src.common.intel_value import judged_report_stamp

    judged = judged_report_stamp(verdict)
    if judged is None:
        raise RuntimeError("weekly core returned invalid report_stamp verdict")
    if judged[0] == "none":
        return None
    if type(report_dir) is not str:
        raise RuntimeError("report_dir must be str")
    return os.path.join(report_dir, judged[1])


def execute_weekly_scan(
    scheduler: Any,
    *,
    max_repos: int = DEFAULT_MAX_REPOS,
    max_api_calls: int = DEFAULT_MAX_API_CALLS,
    max_tokens: int = DEFAULT_MAX_TOKENS,
    allow_network: bool | None = None,
    context_factory: Callable[[ScanBudget, bool], ScanContext] | None = None,
    report_dir: str | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """执行一次周报扫描、续排下一周，并返回可审计的摘要。"""
    allow = _allow_network(allow_network)
    budget = ScanBudget(
        max_repos=max_repos, max_api_calls=max_api_calls, max_tokens=max_tokens
    )
    context = (context_factory or default_scan_context)(budget, allow)
    run_now = _resolve_now(now, scheduler)
    timestamp = run_now.isoformat()
    summary: dict[str, Any] = {
        "job": WEEKLY_SCAN_JOB,
        "started_at": timestamp,
        "allow_network": allow,
        "max_repos": max_repos,
        "max_api_calls": max_api_calls,
        "max_tokens": max_tokens,
    }

    try:
        from src.common.intel_value import exact_text, judged_summary_branch

        raw_rows = context.store.list_candidates()
        tracked = []
        if type(raw_rows) is list:
            for row in raw_rows[:10000]:
                if type(row) is dict:
                    url = exact_text(row.get("repo_url"), 500)
                    if url:
                        tracked.append(url)
        branch = judged_summary_branch(
            _weekly_judge("summary_branch", {"tracked_count": len(tracked)}),
            tracked_count=len(tracked))
        if branch is None:
            raise RuntimeError("weekly core returned invalid summary verdict")
        if branch["action"] == "skipped":
            summary.update(branch["patch"])
        else:
            report_path = _report_path(report_dir, timestamp)
            result: IntelScanResult = context.scanner.scan(
                tracked,
                budget=budget,
                report_path=report_path,
                generated_at=timestamp,
            )
            proposals = result.proposals
            summary.update(
                {
                    "skipped": None,
                    "repos_requested": len(tracked),
                    "repos_reserved": budget.repos_reserved,
                    "repos_fetched": sum(
                        1 for candidate in result.candidates if candidate.last_status == "fetched"
                    ),
                    "repos_not_fetched": [
                        {
                            "repo_url": candidate.repo_url,
                            "reason": candidate.last_error or "not_fetched",
                        }
                        for candidate in result.candidates
                        if candidate.last_status == "not_fetched"
                    ],
                    "advisories": {
                        "records": len(result.advisories),
                        "no_advisory": sum(
                            1
                            for record in result.advisories
                            if record.fetch_status == "fetched" and not record.advisory_id
                        ),
                        "not_fetched": sum(
                            1 for record in result.advisories if record.fetch_status != "fetched"
                        ),
                    },
                    "changes": len(result.changes),
                    "adoptable_proposals": sum(1 for proposal in proposals if proposal.adoptable),
                    "tokens_used": budget.tokens_used,
                    "api_calls_used": budget.api_calls_used,
                    "report_path": result.report_path,
                    "quota_notes": list(result.quota_notes),
                }
            )
    finally:
        context.close()

    # 只有成功跑完才续排下一周；失败交给排程器自己的退避重试，不重复排期。
    next_run = next_weekly_run(run_now)
    job_id = scheduler.enqueue(
        WEEKLY_SCAN_JOB,
        run_at=next_run,
        job_key=weekly_job_key(next_run),
        payload={},
    )
    from src.common.scheduler_value import job_id_or_none

    summary["next_job_id"] = job_id_or_none(job_id)
    summary["next_run_at"] = next_run.isoformat()
    scheduler.audit_event("intel.weekly_scan", "completed", summary)
    return summary


__all__ = [
    "DEFAULT_INTERVAL_DAYS",
    "ScanContext",
    "WEEKLY_SCAN_JOB",
    "default_scan_context",
    "execute_weekly_scan",
    "next_weekly_run",
    "register_weekly_jobs",
    "seed_weekly_jobs",
    "weekly_job_key",
]
