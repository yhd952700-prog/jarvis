"""任务统一残留观察证据的定时产出（删旧门观察窗）。

``residual_report`` 此前生产零调用：五项残留的观察/对账证据无人
定期生成，删旧门（观察零 + 对账零差）永远等不到实盘积累。本模块
只补产出面：由 LocalScheduler 间隔链（唯一周期调度权威，清单见
``local_handlers.local_job_manifest``）每小时调用一次，把只读对账
报告落盘到数据目录，轮转有界。

口径（fail-closed，不假绿）：
* 源路径只解析、绝不实例化 store 建库（observation 只取
  ``ApiUsageStore().db_path``，绝不调 start/record 伪造 present）；
* ``observation_db`` 缺失/表缺失如实标无证据，``total=None``，
  绝不伪造零调用；观察窗起点 ``started_at`` 缺失时即使
  ``total=0`` 也不读成零调用（``zero_call_evidence=False``）；
  ``consistent=True`` 亦不等于零调用，零调用只认
  ``zero_call_evidence``；
* 报告生成/落盘失败：先尝试写 ``status="error"`` 证据
  （``consistent=False`` 标错），再上抛由排程器重试/死信，
  绝不崩网关、绝不静默；
* 轮转只删本目录内自有命名模式的旧证据，保留最近 ``keep`` 份，
  不触碰其他文件。
"""
from __future__ import annotations

import logging
import os
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

TASK_RESIDUAL_JOB = "jarvis.task_residual.poll"
TASK_RESIDUAL_KEY_PREFIX = "jarvis.task_residual.poll"
DEFAULT_TASK_RESIDUAL_SECONDS = 3600.0
MIN_TASK_RESIDUAL_SECONDS = 300.0

REPORT_DIR_ENV = "JARVIS_TASK_RESIDUAL_REPORT_DIR"
#: 每小时一份，保留 7 天观察窗证据（latest.json 另计，恒覆盖）。
DEFAULT_KEEP = 168
_EVIDENCE_RE = re.compile(r"^residual-\d{8}-\d{6}\.json$")


def default_report_dir() -> Path:
    explicit = os.environ.get(REPORT_DIR_ENV, "").strip()
    if explicit:
        return Path(explicit).expanduser()
    from src.common.engines import data_dir

    return data_dir() / "task_residual_reports"


def resolve_source_paths(
        scheduler_db: str | None = None) -> dict[str, str | None]:
    """生产源路径只解析不建库：各 store 的默认路径解析器只算路径，
    不打开连接、不建表。scheduler 用运行中排程器自己的 db_path，
    勿调 ``default_scheduler_db``（会触发旧库迁移解析）。"""
    from src.common.data_paths import workspace_store_path
    from src.company_space.store import _default_db_path as _company_db
    from src.gateway.task_ledger import default_ledger_path
    from src.integrations.task_drafts import _default_db_path as _drafts_db
    from src.observability.api_usage import ApiUsageStore
    from src.spaces.store import _default_db_path as _legacy_db
    from src.tasks.routines import default_routines_db

    return {
        "ledger_db": default_ledger_path(),
        "company_space_db": _company_db(),
        "goals_json": workspace_store_path("jarvis_goals.json"),
        "legacy_spaces_db": _legacy_db(),
        "drafts_db": _drafts_db(),
        "scheduler_db": scheduler_db,
        "routines_db": default_routines_db(),
        # 只取路径：不 start_observation、不 record_*，present 与否
        # 以观察库实盘为准，绝不为报告伪造观察窗。
        "observation_db": ApiUsageStore().db_path,
    }


def _observation_window(report: dict[str, Any]) -> dict[str, Any]:
    obs = (report.get("legacy_space_tasks") or {}).get(
        "read_observation") or {}
    present = bool(obs.get("present"))
    started_at = obs.get("started_at")
    total = obs.get("total")
    return {
        "present": present,
        "started_at": started_at,
        "total": total,
        "by_kind": obs.get("by_kind") or {},
        "error": obs.get("error"),
        # 零调用证据三条件缺一不可：计数器在位、观察窗起点已知、
        # 窗内总调用为零。started_at 缺失的 total=0 只是「没记录」。
        "zero_call_evidence": bool(
            present and started_at and total == 0),
    }


def _write_envelope(report_dir: Path, envelope: dict[str, Any],
                    now: datetime) -> Path:
    from src.common.atomic_write import atomic_write_json

    report_dir.mkdir(parents=True, exist_ok=True)
    dated = report_dir / f"residual-{now:%Y%m%d-%H%M%S}.json"
    atomic_write_json(str(dated), envelope)
    atomic_write_json(str(report_dir / "latest.json"), envelope)
    return dated


def _rotate(report_dir: Path, keep: int) -> int:
    dated = sorted(
        p for p in report_dir.iterdir()
        if p.is_file() and _EVIDENCE_RE.match(p.name))
    pruned = 0
    for stale in dated[:-keep] if keep > 0 else dated:
        stale.unlink()
        pruned += 1
    return pruned


def produce_residual_evidence(
        *, report_dir: Path | str | None = None,
        sources: dict[str, str | None] | None = None,
        scheduler_db: str | None = None,
        now: datetime | None = None,
        keep: int = DEFAULT_KEEP) -> dict[str, Any]:
    """生成一份残留观察证据并落盘，返回摘要。

    报告本身 ``consistent=False``（有报警/无观察证据）不是作业
    失败，照常落盘返回；只有生成/落盘异常才写 error 证据并上抛。
    """
    moment = now or datetime.now(UTC)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    out_dir = Path(report_dir) if report_dir else default_report_dir()
    resolved = sources if sources is not None else resolve_source_paths(
        scheduler_db)
    base = {
        "schema": 1,
        "job": TASK_RESIDUAL_JOB,
        "generated_at": moment.isoformat(),
        "sources": {k: (str(v) if v else None)
                    for k, v in resolved.items()},
    }
    try:
        from src.gateway.task_unify_residual import residual_report

        report = residual_report(log_alarms=True, **resolved)
        window = _observation_window(report)
        envelope = {**base, "status": "ok",
                    "consistent": bool(report.get("consistent")),
                    "observation_window": window, "report": report}
        dated = _write_envelope(out_dir, envelope, moment)
    except Exception as exc:  # noqa: BLE001 - 标错落盘后上抛重试
        envelope = {**base, "status": "error", "consistent": False,
                    "error": f"{type(exc).__name__}: {exc}",
                    "observation_window": {
                        "present": False, "started_at": None,
                        "total": None, "by_kind": {},
                        "error": f"{type(exc).__name__}: {exc}",
                        "zero_call_evidence": False}}
        try:
            _write_envelope(out_dir, envelope, moment)
        except Exception:  # noqa: BLE001 - 原异常优先，不掩盖
            logger.exception(
                "task residual error evidence write failed")
        raise
    pruned = 0
    rotation_error = None
    try:
        pruned = _rotate(out_dir, keep)
    except OSError as exc:
        # 证据已落盘：轮转失败如实标出，不把成功产出打成失败重试
        # （重试只会同名覆盖，轮转问题靠下轮/人工处理）。
        rotation_error = f"{type(exc).__name__}: {exc}"
        logger.warning("task residual rotation failed: %s", exc)
    return {
        "status": "ok",
        "path": str(dated),
        "latest_path": str(out_dir / "latest.json"),
        "consistent": envelope["consistent"],
        "alarm_count": report.get("alarm_count"),
        "observation_present": window["present"],
        "observation_started_at": window["started_at"],
        "observation_total": window["total"],
        "observation_by_kind": window["by_kind"],
        "observation_error": window["error"],
        "zero_call_evidence": window["zero_call_evidence"],
        "pruned": pruned,
        "rotation_error": rotation_error,
    }


__all__ = [
    "TASK_RESIDUAL_JOB",
    "TASK_RESIDUAL_KEY_PREFIX",
    "DEFAULT_TASK_RESIDUAL_SECONDS",
    "MIN_TASK_RESIDUAL_SECONDS",
    "REPORT_DIR_ENV",
    "DEFAULT_KEEP",
    "default_report_dir",
    "resolve_source_paths",
    "produce_residual_evidence",
]
