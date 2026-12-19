"""DBOS 持久续跑增强面 —— workflow 的唯一 durable checkpoint 层。

权威关系（2026-12-19 全球扩展第二批分片 B 转正）
================================================
* Workflow 唯一权威仍是 ``src/workflow/engine.py`` + ``store.py``
  （定义、运行、步骤、审批的业务真相）；任务台账唯一权威仍是
  ``src/gateway/task_ledger.py``。本模块不定义第二套工作流、不建
  第二套状态机、不写业务表。
* DBOS（MIT，dbos-inc/dbos-transact-py）只补 engine 缺的那一件事：
  进程被硬杀后，已完成步骤不重跑、未完成步骤续跑。它的 system
  database 是 checkpoint 存储，不是业务真相；与 store 不双写同一
  事实（store 记业务状态，DBOS 记步骤完成凭据）。
* 手写重复已删：``src/resilience/dbos_pilot.py`` 试点壳与零生产引用
  的 ``src/workflow/checkpoint.py``（LangGraph CheckpointManager）
  随本模块转正删除，持久 checkpoint 只剩这一面。

边界（明示，不冒充）
====================
* **Conductor 是 DBOS 专有件，不在 MIT 面内**：多节点接管、托管
  控制台（console.dbos.dev）本模块永不配置（不传 conductor_key /
  conductor_url），单机续跑不依赖它。
* **SQLite system database**：上游明示 SQLite 形态为 development /
  testing、生产推荐 PostgreSQL。JARVIS 是本地单机形态，无常驻
  服务器，接受此边界；多机/云形态立项时再评估 Postgres 后端，
  不宣称 SQLite 形态为多节点生产级。
* **可选 extra**：``pip install -e ".[dbos]"``，钉死实测版
  ``dbos==3.9.0``（2026-12-19 杀进程重启续跑实测）。dbos 硬拉
  ``psycopg[binary]``（LGPL-3.0-only，动态链接义务登记于
  oss-registry.yaml）；SQLite 模式不需要 Postgres 服务。不进
  运行期依赖：默认安装不背这套传递依赖，未装时本模块 import
  仍可用、调用抛 :class:`DurableUnavailableError`，不静默降级。
* **开关**：``JARVIS_DBOS_DURABLE=1``（或 true/yes/on）才启用；
  未启用时 :func:`run_durable_steps` 抛错、:func:`recovery_status`
  如实报 ``disabled``，绝不假装已持久化。

Space 隔离（Space 后加，最终负测）
==================================
``workflow_runs`` 表尚无 ``space_id`` 列，故 durable 身份由调用方
显式带 ``space_id``：workflow id = ``jarvis-wf-v1:{space_id}:{run_id}``。
空 space、含分隔符/路径字符的 id 一律 fail-closed 拒绝；外部传入
的 workflow id 与所声明 space 不符时拒绝读取/续跑（跨 Space 负测
见 tests/workflow/test_durable_dbos.py）。

工作页契约点（前端只经既有契约，本批不改前端）
==============================================
工作页运行/恢复状态只读 :func:`recovery_status` 返回的 dict：
``{space_id, run_id, workflow_id, durable_enabled, state}``，
``state`` ∈ disabled / unavailable / not_started / pending /
completed / failed / cancelled / unknown。前端 islands 在途面
接入时消费此契约，不直读 DBOS system db。
"""

from __future__ import annotations

import os
import re
from typing import Any, Callable, Dict, Optional, Sequence

ENV_SWITCH = "JARVIS_DBOS_DURABLE"
APPLICATION_VERSION = "jarvis-workflow-v1"
_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
_WORKFLOW_PREFIX = "jarvis-wf-v1"

#: DBOS workflow_status.status → 工作页契约 state（未知值如实 unknown）。
_STATUS_MAP = {
    "PENDING": "pending",
    "ENQUEUED": "pending",
    "DELAYED": "pending",
    "SUCCESS": "completed",
    "ERROR": "failed",
    "MAX_RECOVERY_ATTEMPTS_EXCEEDED": "failed",
    "CANCELLED": "cancelled",
}


class DurableUnavailableError(RuntimeError):
    """DBOS 未启用或可选依赖未安装——如实抛错，不静默降级。"""


class DurableSpaceError(ValueError):
    """Space 身份缺失/非法/跨界——fail-closed。"""


def is_enabled() -> bool:
    return os.environ.get(ENV_SWITCH, "").strip().lower() in {"1", "true", "yes", "on"}


def _validate_id(value: str, field: str) -> str:
    text = str(value or "")
    if not _ID_PATTERN.match(text):
        raise DurableSpaceError(
            f"{field} 缺失或非法（须 1-128 位字母数字/._-，不含分隔符）：{value!r}"
        )
    return text


def workflow_id_for(space_id: str, run_id: str) -> str:
    """Space 绑定的 durable workflow id；空/非法身份 fail-closed。"""
    return f"{_WORKFLOW_PREFIX}:{_validate_id(space_id, 'space_id')}:{_validate_id(run_id, 'run_id')}"


def assert_workflow_belongs(workflow_id: str, space_id: str) -> str:
    """外部传入 workflow id 必须属于所声明 Space，否则拒绝（跨界负测）。"""
    space = _validate_id(space_id, "space_id")
    parts = str(workflow_id or "").split(":")
    if len(parts) != 3 or parts[0] != _WORKFLOW_PREFIX or parts[1] != space:
        raise DurableSpaceError(
            f"workflow id 不属于 Space {space!r}，拒绝跨 Space 读取/续跑：{workflow_id!r}"
        )
    _validate_id(parts[2], "run_id")
    return str(workflow_id)


def _system_db_url(db_dir: str) -> str:
    return f"sqlite:///{os.path.join(db_dir, 'dbos_system.db')}"


def _import_dbos():
    try:
        from dbos import DBOS, DBOSConfig, SetWorkflowID
    except ImportError as exc:
        raise DurableUnavailableError(
            'DBOS 持久续跑需要可选依赖：pip install -e ".[dbos]"'
        ) from exc
    return DBOS, DBOSConfig, SetWorkflowID


def run_durable_steps(
    *,
    space_id: str,
    run_id: str,
    step_names: Sequence[str],
    execute_step: Callable[[str], str],
    db_dir: str,
) -> Dict[str, Any]:
    """以 DBOS checkpoint 语义执行一串具名步骤（engine 节点序列的增强面）。

    幂等/不重复执行：步名在一次运行内必须唯一（重复步名直接拒绝，
    不给重复执行留入口）；同一 ``(space_id, run_id)`` 重启时 DBOS
    按 workflow id + application_version 恢复，已完成步骤凭
    checkpoint 跳过、只续跑未完成步骤。``execute_step`` 必须在
    重启进程中以同一实现重新提供（与 engine 节点执行同理）。
    """
    workflow_id = workflow_id_for(space_id, run_id)
    names = [str(name) for name in step_names]
    if not names:
        raise ValueError("step_names 不能为空")
    if len(set(names)) != len(names):
        raise ValueError(f"step_names 重复（幂等步名必须唯一）：{names!r}")
    for name in names:
        _validate_id(name, "step_name")
    if not is_enabled():
        raise DurableUnavailableError(
            f"DBOS 持久续跑未启用；显式设置 {ENV_SWITCH}=1 才运行（fail-closed）。"
        )
    DBOS, DBOSConfig, SetWorkflowID = _import_dbos()

    os.makedirs(db_dir, exist_ok=True)
    # 不传 conductor_key/conductor_url：Conductor 专有件永不接入。
    config = DBOSConfig(
        name="jarvis_workflow_durable",
        system_database_url=_system_db_url(db_dir),
        application_version=APPLICATION_VERSION,
        executor_id="jarvis-workflow",
    )
    DBOS(config=config)

    @DBOS.step()
    def _step(name: str) -> str:
        return execute_step(name)

    @DBOS.workflow()
    def _workflow() -> str:
        for name in names:
            _step(name)
        return "workflow-complete"

    DBOS.launch()
    try:
        with SetWorkflowID(workflow_id):
            handle = DBOS.start_workflow(_workflow)
        return {
            "space_id": space_id,
            "run_id": run_id,
            "workflow_id": handle.workflow_id,
            "result": handle.get_result(),
            "state": "completed",
        }
    finally:
        DBOS.destroy()


def recovery_status(
    *,
    space_id: str,
    run_id: str,
    db_dir: str,
    workflow_id: Optional[str] = None,
) -> Dict[str, Any]:
    """工作页运行/恢复状态契约（只读，不启动恢复、不写任何状态）。

    ``workflow_id`` 外部传入时先验 Space 归属，跨界直接抛
    :class:`DurableSpaceError`；未传则由 ``(space_id, run_id)`` 派生。
    """
    derived = workflow_id_for(space_id, run_id)
    resolved = assert_workflow_belongs(workflow_id, space_id) if workflow_id else derived
    if resolved != derived:
        raise DurableSpaceError(
            f"workflow id 与 (space_id, run_id) 不一致，拒绝：{resolved!r} != {derived!r}"
        )
    base: Dict[str, Any] = {
        "space_id": space_id,
        "run_id": run_id,
        "workflow_id": resolved,
        "durable_enabled": is_enabled(),
    }
    if not is_enabled():
        return {**base, "state": "disabled"}
    if not os.path.exists(os.path.join(db_dir, "dbos_system.db")):
        return {**base, "state": "not_started"}
    try:
        from dbos import DBOSClient
    except ImportError:
        return {**base, "state": "unavailable"}
    client = DBOSClient(system_database_url=_system_db_url(db_dir))
    try:
        handle = client.retrieve_workflow(resolved)
        status = handle.get_status()
    except Exception:  # noqa: BLE001 - 查不到即如实 not_started/unknown，不编状态
        return {**base, "state": "not_started"}
    finally:
        try:
            client.destroy()
        except Exception:  # noqa: BLE001
            pass
    raw = str(getattr(status, "status", "") or "")
    return {**base, "state": _STATUS_MAP.get(raw, "unknown")}
