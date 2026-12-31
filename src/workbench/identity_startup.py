"""身份回填启动迁移（身份再收敛）。

把上一轮备好但未自动执行的四个 backfill（employee JSON /
技能绑定 / 任务台账 / org subject）与本轮新增三项（team
members / budget / memory 标签）挂到网关启动：

* 顺序：先补 employee_id（后续解析才有稳定 id），再收集
  Bots + employees 身份表，依次回填其余六处；
* 每个 backfill 自带「有变更才整文件/整库备份、幂等、重名
  跳过不猜、旧字段保留不删数据」，回滚函数与备份路径随
  结果返回（启动日志可见）；
* 单步失败只记日志与结果、绝不阻断启动（旧兼容读路径仍在，
  下次启动重试）；缺文件的存储跳过，不建空库；
* ``JARVIS_IDENTITY_BACKFILL=0/off/false`` 可整体关闭
  （运维逃生口，默认开）。
"""

from __future__ import annotations

import logging
import os
import time
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

_ENV_SWITCH = "JARVIS_IDENTITY_BACKFILL"


def _enabled() -> bool:
    from src.common.env_parse import env_flag
    return env_flag(_ENV_SWITCH)


def run_identity_backfills(
    *,
    employee_store: Any = None,
    skill_store: Any = None,
    ledger: Any = None,
    team_store: Any = None,
    budget_path: Optional[str] = None,
    workbench_store: Any = None,
    bots: Any = None,
    employees: Any = None,
) -> Dict[str, Any]:
    """跑全部身份回填，返回每步结果（可 JSON 序列化摘要）。

    注入参数供测试隔离；默认走各存储的真实默认路径。任何一步
    抛错只标 ``error`` 并继续其余步，调用方（lifespan）不因此
    拒绝启动。
    """
    if not _enabled():
        return {"enabled": False, "steps": {}}
    started = time.monotonic()
    steps: Dict[str, Any] = {}

    def _step(name: str, fn) -> None:
        try:
            steps[name] = fn()
        except Exception as exc:  # noqa: BLE001 - 单步失败不阻断启动
            logger.warning(
                "identity backfill step %s failed", name, exc_info=True
            )
            # Type name only: exception text can carry secrets
            # into the startup result/log (identity-check-d).
            steps[name] = {"error": type(exc).__name__}

    # 1. employee JSON：补 employee_id + 二级索引。
    if employee_store is None:
        from src.ai.employee_store import EmployeeStore

        employee_store = EmployeeStore()

    def _employee_step() -> Dict[str, Any]:
        if not os.path.exists(employee_store.path):
            return {"skipped": "missing"}
        return employee_store.backfill_employee_ids()

    _step("employees", _employee_step)

    # 身份表：Bot 权威 + employee 稳定 id（补发后重读）。
    if bots is None:
        try:
            from src.workbench.store import _default_db_path, get_workbench_store

            store = workbench_store
            if store is not None:
                bots = store.list_bot_identities_unscoped()
            elif os.path.exists(_default_db_path()):
                bots = get_workbench_store().list_bot_identities_unscoped()
            else:
                bots = []
        except Exception:  # noqa: BLE001 - Bot 库读不到退回 employee 口径
            logger.warning("identity backfill: bots unavailable", exc_info=True)
            bots = []
    if employees is None:
        try:
            employees = employee_store.list_summaries()
        except Exception:  # noqa: BLE001
            logger.warning(
                "identity backfill: employees unavailable", exc_info=True
            )
            employees = []
    # Bare-string/dict rows character/key-split into fake
    # identities (identity-check-d); judged rows only.
    from src.common.identity_value import identity_rows_or_empty

    bots = identity_rows_or_empty(bots)
    employees = identity_rows_or_empty(employees)

    # 2. 技能绑定 employee_id。
    def _skill_step() -> Dict[str, Any]:
        store = skill_store
        if store is None:
            from src.gateway.skill_bindings import SkillBindingStore

            store = SkillBindingStore()
        if not os.path.exists(store.path):
            return {"skipped": "missing"}
        return store.backfill_employee_ids(bots=bots, employees=employees)

    _step("skill_bindings", _skill_step)

    # 3. 任务台账 assignee_id。
    def _ledger_step() -> Dict[str, Any]:
        store = ledger
        if store is None:
            from src.gateway.task_ledger import TaskLedger, default_ledger_path

            if not os.path.exists(default_ledger_path()):
                return {"skipped": "missing"}
            store = TaskLedger()
        return store.backfill_assignee_ids(bots=bots, employees=employees)

    _step("task_ledger", _ledger_step)

    # 4. org subject_agent_id。
    def _org_step() -> Dict[str, Any]:
        from src.gateway.org import backfill_subject_agent_ids, db_path

        if not os.path.exists(db_path()):
            return {"skipped": "missing"}
        return backfill_subject_agent_ids(bots=bots, employees=employees)

    _step("org", _org_step)

    # 5. team members agent_id。
    def _team_step() -> Dict[str, Any]:
        store = team_store
        if store is None:
            from src.team.store import SquadTaskStore, _default_db_path

            if not os.path.exists(_default_db_path()):
                return {"skipped": "missing"}
            store = SquadTaskStore()
        return store.backfill_agent_ids(bots=bots, employees=employees)

    _step("team_members", _team_step)

    # 6. budget 名键迁 agent_id 键。
    def _budget_step() -> Dict[str, Any]:
        from src.ai.budget import backfill_budget_agent_ids, default_path

        path = budget_path or default_path()
        if not os.path.exists(path):
            return {"skipped": "missing"}
        return backfill_budget_agent_ids(
            bots=bots, employees=employees, path=path
        )

    _step("budget", _budget_step)

    # 7. memory 旧名标签追加 id 标签。
    def _memory_step() -> Dict[str, Any]:
        from src.gateway.account_memory import backfill_employee_tags, db_path

        if not os.path.exists(db_path()):
            return {"skipped": "missing"}
        return backfill_employee_tags(bots=bots, employees=employees)

    _step("memory_tags", _memory_step)

    from src.common.identity_value import backfill_step_changed

    changed = sum(backfill_step_changed(step) for step in steps.values())
    if changed:
        # 只记计数/步数/耗时，不记员工名/id（o-observ）。
        logger.info(
            "identity backfill: %d record(s) converged "
            "steps=%d duration_ms=%d",
            changed, len(steps),
            int((time.monotonic() - started) * 1000))
    return {"enabled": True, "changed": changed, "steps": steps}


# --------------------------------------------------------------------------- #
# 回填备份保留策略（n-retention）
# --------------------------------------------------------------------------- #

_ENV_BACKUP_RETENTION = "JARVIS_BACKFILL_BACKUP_RETENTION"
_ENV_BACKUP_RETENTION_DAYS = "JARVIS_BACKFILL_BACKUP_RETENTION_DAYS"
_ENV_BACKUP_RETENTION_MAX_COUNT = (
    "JARVIS_BACKFILL_BACKUP_RETENTION_MAX_COUNT")


def known_backfill_backup_sources() -> list:
    """全部回填备份的源文件默认路径（身份回填 7 处 + 草稿
    shingle 回填 1 处）。逐个懒导入各存储自己的默认路径函数，
    不复制路径口径；单个解析失败只跳过该源（不阻断其余）。"""
    getters = []

    def _employee():
        from src.ai.employee_store import EmployeeStore
        return EmployeeStore._default_store_path()

    def _skill_bindings():
        from src.gateway.skill_bindings import SkillBindingStore
        return SkillBindingStore._default_store_path()

    def _skill_store():
        from src.gateway.skill_store import SkillStore
        return SkillStore._default_store_path()

    def _task_ledger():
        from src.gateway.task_ledger import default_ledger_path
        return default_ledger_path()

    def _org():
        from src.gateway.org import db_path
        return db_path()

    def _team():
        from src.team.store import _default_db_path
        return _default_db_path()

    def _budget():
        from src.ai.budget import default_path
        return default_path()

    def _account_memory():
        from src.gateway.account_memory import db_path
        return db_path()

    getters = [_employee, _skill_bindings, _skill_store,
               _task_ledger, _org, _team, _budget, _account_memory]
    sources = []
    for getter in getters:
        try:
            path = getter()
        except Exception:  # noqa: BLE001 - 单源失败不阻断其余
            logger.warning(
                "backfill backup source resolve failed: %s",
                getter.__name__, exc_info=True)
            continue
        if type(path) is str and path and path not in sources:
            sources.append(path)
    return sources


def backfill_backup_retention_enabled() -> bool:
    from src.common.env_parse import env_flag
    return env_flag(_ENV_BACKUP_RETENTION)


def backfill_backup_retention_days() -> float:
    from src.workbench.agent_identity import (
        DEFAULT_BACKFILL_BACKUP_RETENTION_DAYS)
    raw = os.environ.get(_ENV_BACKUP_RETENTION_DAYS, "").strip()
    try:
        value = (float(raw) if raw
                 else DEFAULT_BACKFILL_BACKUP_RETENTION_DAYS)
    except ValueError:
        return DEFAULT_BACKFILL_BACKUP_RETENTION_DAYS
    # inf/nan/huge env must not disable retention forever
    # (identity-check-d); garbage reads the factory default.
    import math

    if not math.isfinite(value) or value > 3650.0:
        return DEFAULT_BACKFILL_BACKUP_RETENTION_DAYS
    # 下限 7 天：与 prune 的回滚宽限窗一致，误设 0 不删新备份。
    return max(7.0, value)


def backfill_backup_retention_max_count() -> int:
    from src.workbench.agent_identity import (
        DEFAULT_BACKFILL_BACKUP_MAX_COUNT)
    raw = os.environ.get(_ENV_BACKUP_RETENTION_MAX_COUNT, "").strip()
    try:
        value = (int(raw) if raw
                 else DEFAULT_BACKFILL_BACKUP_MAX_COUNT)
    except ValueError:
        return DEFAULT_BACKFILL_BACKUP_MAX_COUNT
    if value > 1000:
        return DEFAULT_BACKFILL_BACKUP_MAX_COUNT
    # 下限 1：最新一份永不删，份数上限再小也保底一份。
    return max(1, value)


def run_backfill_backup_retention(
        source_paths=None, *, dry_run: bool = False) -> Dict[str, Any]:
    """跑一轮回填备份保留清理（lifespan 回填后调用）。

    备份只由启动回填产生，故挂启动装配入口即可（与 claim
    sweeper 同一 lifespan 装配点，不另起定时器）；最新一份与
    7 天宽限内永不删。env JARVIS_BACKFILL_BACKUP_RETENTION=off
    关闭；_DAYS 默认 90 下限 7；_MAX_COUNT 默认 5 下限 1。
    返回 prune 结果（含 purged 清单供调用方记审计留痕）。
    """
    if not backfill_backup_retention_enabled():
        return {"enabled": False, "scanned": 0, "purged": [],
                "kept": 0, "errors": []}
    started = time.monotonic()
    from src.workbench.agent_identity import prune_backfill_backups

    if source_paths is None:
        sources = known_backfill_backup_sources()
    elif type(source_paths) is str:
        sources = [source_paths]
    else:
        from src.common.identity_value import identity_rows_or_empty

        sources = identity_rows_or_empty(source_paths)
    # Garbage dry_run must never delete for real: only an exact
    # False deletes (identity-check-d).
    dry_run = dry_run is not False
    result = prune_backfill_backups(
        sources,
        retention_days=backfill_backup_retention_days(),
        max_count=backfill_backup_retention_max_count(),
        dry_run=dry_run)
    result["enabled"] = True
    if result["purged"]:
        # 只记计数/理由类别/参数/耗时，不记文件名/路径（o-observ）；
        # 零清理不打。90 天/5 份默认未与 Hughes 确认（见
        # agent_identity 常量注），此处只如实报实际参数。
        reasons: Dict[str, int] = {}
        for row in result["purged"]:
            key = str(row.get("reason") or "unknown")
            reasons[key] = reasons.get(key, 0) + 1
        logger.info(
            "backfill backup retention purged=%d kept=%d "
            "scanned=%d errors=%d reasons=age:%d,count:%d "
            "retention_days=%g max_count=%d duration_ms=%d",
            len(result["purged"]), result.get("kept", 0),
            result.get("scanned", 0), len(result.get("errors") or []),
            reasons.get("age", 0), reasons.get("count", 0),
            result.get("retention_days", 0),
            result.get("max_count", 0),
            int((time.monotonic() - started) * 1000))
    return result


__all__ = ["run_identity_backfills", "run_backfill_backup_retention",
           "known_backfill_backup_sources"]
