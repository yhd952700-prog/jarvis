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
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

_ENV_SWITCH = "JARVIS_IDENTITY_BACKFILL"


def _enabled() -> bool:
    raw = str(os.environ.get(_ENV_SWITCH) or "").strip().lower()
    return raw not in ("0", "off", "false", "no")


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
    steps: Dict[str, Any] = {}

    def _step(name: str, fn) -> None:
        try:
            steps[name] = fn()
        except Exception as exc:  # noqa: BLE001 - 单步失败不阻断启动
            logger.warning(
                "identity backfill step %s failed", name, exc_info=True
            )
            steps[name] = {"error": f"{type(exc).__name__}: {exc}"}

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
    bots = list(bots or ())
    employees = list(employees or ())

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
            from src.team.store import TeamStore, _default_db_path

            if not os.path.exists(_default_db_path()):
                return {"skipped": "missing"}
            store = TeamStore()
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

    changed = sum(
        int(step.get("updated") or len(step.get("filled") or ()))
        for step in steps.values()
        if isinstance(step, dict)
    )
    if changed:
        logger.info("identity backfill: %d record(s) converged", changed)
    return {"enabled": True, "changed": changed, "steps": steps}


__all__ = ["run_identity_backfills"]
