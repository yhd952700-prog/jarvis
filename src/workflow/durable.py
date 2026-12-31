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
``workflow_runs.space_id`` 是 run 的 Space 身份业务真相（服务端
盖章写入，客户端不可冒充；旧行/无归属 run 为空 = 无 Space 身份，
如实不用 durable 并在 ``durable_state`` 登记，绝不伪造）。
workflow id = ``jarvis-wf-v1:{space_id}:{run_id}``，engine 分段
id 再加 ``:seg{n}``。空 space、含分隔符/路径字符的 id 一律
fail-closed 拒绝；外部传入的 workflow id 与所声明 space 不符时
拒绝读取/续跑（跨 Space 负测见 tests/workflow/test_durable_dbos.py
与 test_engine_durable.py）。

Engine 节点级接线（2026-12-19 全球扩展第三批分片 A）
====================================================
``WorkflowRuntime`` 在启用且 run 有 Space 身份时，按审批分段把
遍历放进 DBOS workflow（:func:`run_durable_segment`）：每节点每次
attempt 经 :func:`checkpoint` 落 DBOS step 凭据，进程硬杀后
DBOS launch 自动恢复未完成分段，已完成 attempt 凭 checkpoint
跳过不重跑。审批节点 attempt 只返回 waiting 标记（不把
``_AwaitApproval`` 抛进 step），分段正常结束等待决定；决定后
下一分段从审批出边继续。store 仍是业务真相（run/step/approval），
DBOS 只记 attempt 完成凭据，不双写。未启用时 engine 行为与
接线前完全一致；启用但无 Space 身份时如实走非 durable 并登记
``durable_state=no_space/invalid_space``；启用+有 Space 但可选
依赖缺失时 run 如实失败（``durable_unavailable``），不静默降级。

工作页契约点（前端只经 HTTP 出口消费此契约）
==============================================
工作页运行/恢复状态只读 :func:`recovery_status` 返回的 dict：
``{space_id, run_id, workflow_id, durable_enabled, state}``，
``state`` ∈ disabled / unavailable / not_started / pending /
completed / failed / cancelled / unknown（engine 级
``WorkflowRuntime.recovery_status`` 另有 ``no_space``：run 无
Space 身份、未用 durable；归属账号不是 Space 不冒充）。分段
运行的 state 取最新分段状态，另带 ``segment``。HTTP 唯一出口
``GET /v1/workflow/runs/{run_id}/recovery-status``（可见范围与
运行详情同口径、Space 服务端盖章、客户端声明只作一致性校验
不符 404）；工作页任务 island 经此消费，不直读 DBOS system db。
"""

from __future__ import annotations

import contextvars
import os
import re
import threading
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
    from src.common.env_parse import truthy_in
    from src.common.policy_value import TRUTHY_WORDS

    return truthy_in(os.environ.get(ENV_SWITCH, ""),
                     TRUTHY_WORDS)


def _validate_id(value: str, field: str) -> str:
    if not isinstance(value, str) or not _ID_PATTERN.match(value):
        raise DurableSpaceError(
            f"{field} 缺失或非法（须 1-128 位字母数字/._-，不含分隔符）"
        )
    return value


def workflow_id_for(space_id: str, run_id: str) -> str:
    """Space 绑定的 durable workflow id；空/非法身份 fail-closed。"""
    return f"{_WORKFLOW_PREFIX}:{_validate_id(space_id, 'space_id')}:{_validate_id(run_id, 'run_id')}"


def _parse_workflow_id(workflow_id: str) -> Optional[Dict[str, Any]]:
    if not isinstance(workflow_id, str):
        return None
    parts = workflow_id.split(":")
    if len(parts) not in (3, 4) or parts[0] != _WORKFLOW_PREFIX:
        return None
    if not _ID_PATTERN.match(parts[1]) or not _ID_PATTERN.match(parts[2]):
        return None
    segment: Optional[int] = None
    if len(parts) == 4:
        match = re.fullmatch(r"seg(\d+)", parts[3])
        if not match:
            return None
        if len(match.group(1)) > 7:
            return None
        segment = int(match.group(1))
        if segment > 1000000:
            return None
    return {"space_id": parts[1], "run_id": parts[2], "segment": segment}


def assert_workflow_belongs(workflow_id: str, space_id: str) -> str:
    """外部传入 workflow id 必须属于所声明 Space，否则拒绝（跨界负测）。

    接受 run 级 id 与分段 id（``...:seg{n}``），归属判定同一口径。
    """
    space = _validate_id(space_id, "space_id")
    parsed = _parse_workflow_id(workflow_id)
    if parsed is None or parsed["space_id"] != space:
        raise DurableSpaceError(
            "workflow id 不属于所声明 Space，拒绝跨 Space 读取/续跑"
        )
    return workflow_id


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
    if durable_runner_launched():
        raise DurableUnavailableError(
            "engine durable runner 已启动；具名步骤面与分段面共用同一 "
            "DBOS 实例，拒绝 destroy 在途分段（先 shutdown_durable_runner）"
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
    engine 分段运行取最新分段状态（``segment`` 字段），具名步骤面
    （run 级 id）无分段时取 run 级状态；两者都无即 not_started。
    """
    derived = workflow_id_for(space_id, run_id)
    resolved = assert_workflow_belongs(workflow_id, space_id) if workflow_id else derived
    parsed = _parse_workflow_id(resolved)
    if parsed is None or parsed["run_id"] != run_id:
        raise DurableSpaceError(
            f"workflow id 与 (space_id, run_id) 不一致，拒绝：{resolved!r} != {derived!r}"
        )
    base: Dict[str, Any] = {
        "space_id": space_id,
        "run_id": run_id,
        "workflow_id": derived,
        "durable_enabled": is_enabled(),
        "segment": None,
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

    def _state_of(candidate: str) -> Optional[str]:
        try:
            status = client.retrieve_workflow(candidate).get_status()
        except Exception:  # noqa: BLE001 - 查不到即不存在，不编状态
            return None
        raw = str(getattr(status, "status", "") or "")
        return _STATUS_MAP.get(raw, "unknown")

    try:
        if parsed["segment"] is not None:
            state = _state_of(resolved)
            return {
                **base,
                "segment": parsed["segment"],
                "state": state or "not_started",
            }
        latest_segment: Optional[int] = None
        latest_state: Optional[str] = None
        for segment in range(_MAX_SEGMENT_PROBE):
            state = _state_of(segment_workflow_id(space_id, run_id, segment))
            if state is None:
                break
            latest_segment, latest_state = segment, state
        if latest_state is not None:
            return {**base, "segment": latest_segment, "state": latest_state}
        state = _state_of(derived)
        return {**base, "state": state or "not_started"}
    finally:
        try:
            client.destroy()
        except Exception:  # noqa: BLE001
            pass


# ── Engine 分段 runner ───────────────────────────────────────
#
# 一个进程一个 DBOS 实例：gateway 内多个 workflow 线程并发跑分段，
# launch/destroy 不能按 run 来（destroy 会杀掉他人在途分段）。
# 分段 body 由 engine 提供；进程重启恢复时 body 不在注册表，
# 经 ensure_launched 时登记的 body_factory 按 workflow 参数
# (space_id, run_id, segment, start_node_id) 重建——参数本身由
# DBOS 记录，是恢复的唯一入口，不另存第二份遍历状态。

_SEGMENT_WORKFLOW_NAME = "jarvis_engine_segment"
_MAX_SEGMENT_PROBE = 512


def is_valid_id(value: str) -> bool:
    return isinstance(value, str) and bool(_ID_PATTERN.match(value))


def segment_workflow_id(space_id: str, run_id: str, segment: int) -> str:
    from src.common.workflow_value import workflow_segment_strict_or_none

    judged = workflow_segment_strict_or_none(segment)
    if judged is None:
        raise DurableSpaceError("segment 须为有界非负整数")
    return f"{workflow_id_for(space_id, run_id)}:seg{judged}"


class _SegmentContext:
    """一次分段执行内的 attempt 注册表（checkpoint key -> 执行函数）。

    DBOS step 只带 key 进 checkpoint，执行函数经 contextvar 在
    本进程内分发；恢复重放时 engine body 重新逐 key 注册，
    已完成 step 直接返回记录结果、不再调用执行函数。并行分支
    线程须 copy_context 传播（engine 已处理）。
    """

    def __init__(self) -> None:
        self.attempts: Dict[str, Callable[[], Dict[str, Any]]] = {}
        self.lock = threading.Lock()


_current_segment: contextvars.ContextVar[Optional[_SegmentContext]] = (
    contextvars.ContextVar("jarvis_durable_segment", default=None)
)


def checkpoint(key: str, execute: Callable[[], Dict[str, Any]]) -> Dict[str, Any]:
    """在 durable 分段内以 DBOS step 语义执行一次 attempt。

    ``key`` 在分段内必须唯一（engine 用 node#visit#attempt）。
    已完成 key 在恢复重放时返回记录结果，``execute`` 不重跑。
    分段外调用直接抛错，不假装已 checkpoint。
    """
    ctx = _current_segment.get()
    if ctx is None:
        raise DurableUnavailableError("checkpoint 只能在 durable 分段内调用")
    with ctx.lock:
        ctx.attempts[str(key)] = execute
    return _runner.step(str(key))


def durable_sleep(seconds: float) -> None:
    """分段内退避睡眠：DBOS durable sleep，恢复重放不重复等待。"""
    if _current_segment.get() is None:
        raise DurableUnavailableError("durable_sleep 只能在 durable 分段内调用")
    _runner.sleep(float(seconds))


#: 分段 body：(checkpoint, durable_sleep) -> 结局字符串。
#: 失败结局由 body 抛异常表达（DBOS 记 ERROR，get_result 重抛）。
SegmentBody = Callable[..., str]
#: 恢复重建：(space_id, run_id, segment, start_node_id) -> body。
SegmentBodyFactory = Callable[[str, str, int, str], SegmentBody]


class _SegmentRunner:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._db_dir: Optional[str] = None
        self._body_factory: Optional[SegmentBodyFactory] = None
        self._bodies: Dict[str, SegmentBody] = {}
        self._active = 0
        self._dbos: Any = None
        self._step_fn: Any = None
        self._workflow_fn: Any = None
        self._set_workflow_id: Any = None

    @property
    def launched(self) -> bool:
        return self._dbos is not None

    def ensure_launched(
        self, *, db_dir: str, body_factory: SegmentBodyFactory
    ) -> None:
        if not is_enabled():
            raise DurableUnavailableError(
                f"DBOS 持久续跑未启用；显式设置 {ENV_SWITCH}=1 才运行（fail-closed）。"
            )
        with self._lock:
            if self._dbos is not None and self._db_dir == db_dir:
                self._body_factory = body_factory
                return
            if self._dbos is not None:
                if self._active:
                    raise DurableUnavailableError(
                        "DBOS durable 已在另一 db_dir 启动且有在途分段，拒绝切换"
                    )
                self._destroy_locked()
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

            @DBOS.step(name="jarvis_engine_attempt")
            def _attempt(key: str) -> Dict[str, Any]:
                ctx = _current_segment.get()
                if ctx is None:
                    raise DurableUnavailableError("attempt step 缺分段上下文")
                with ctx.lock:
                    execute = ctx.attempts.get(key)
                if execute is None:
                    raise DurableUnavailableError(
                        f"attempt {key!r} 未注册执行函数（恢复重建失败）"
                    )
                return execute()

            @DBOS.workflow(name=_SEGMENT_WORKFLOW_NAME)
            def _segment(
                space_id: str, run_id: str, segment: int, start_node_id: str
            ) -> str:
                workflow_id = segment_workflow_id(space_id, run_id, segment)
                with self._lock:
                    body = self._bodies.get(workflow_id)
                    factory = self._body_factory
                if body is None:
                    if factory is None:
                        raise DurableUnavailableError(
                            "durable 分段恢复缺 body_factory，无法重建遍历"
                        )
                    body = factory(space_id, run_id, int(segment), start_node_id)
                token = _current_segment.set(_SegmentContext())
                try:
                    return body(checkpoint, durable_sleep)
                finally:
                    _current_segment.reset(token)

            self._dbos = DBOS
            self._step_fn = _attempt
            self._workflow_fn = _segment
            self._set_workflow_id = SetWorkflowID
            self._db_dir = db_dir
            self._body_factory = body_factory
            # launch 即恢复：同 application_version/executor 的
            # PENDING 分段自动重放续跑（硬杀恢复实测见测试）。
            DBOS.launch()

    def step(self, key: str) -> Dict[str, Any]:
        if self._step_fn is None:
            raise DurableUnavailableError("DBOS durable runner 未启动")
        return self._step_fn(key)

    def sleep(self, seconds: float) -> None:
        if self._dbos is None:
            raise DurableUnavailableError("DBOS durable runner 未启动")
        self._dbos.sleep(seconds)

    def run_segment(
        self,
        *,
        space_id: str,
        run_id: str,
        segment: int,
        start_node_id: str,
        db_dir: str,
        body_factory: SegmentBodyFactory,
        body: Optional[SegmentBody] = None,
    ) -> str:
        """启动（或重驱）一个分段并等其结局。

        同一分段 id 重复调用幂等：已完成分段返回记录结局、
        已失败分段重抛记录异常、执行中分段等同一执行，不重复
        执行任何已完成 attempt。body 抛的异常原样上抛。
        """
        workflow_id = segment_workflow_id(space_id, run_id, segment)
        self.ensure_launched(db_dir=db_dir, body_factory=body_factory)
        with self._lock:
            if body is not None:
                self._bodies[workflow_id] = body
            self._active += 1
        try:
            with self._set_workflow_id(workflow_id):
                handle = self._dbos.start_workflow(
                    self._workflow_fn, space_id, run_id, int(segment), start_node_id
                )
            return str(handle.get_result())
        finally:
            with self._lock:
                self._active -= 1
                self._bodies.pop(workflow_id, None)

    def cancel_segment(
        self, *, space_id: str, run_id: str, segment: int, db_dir: str
    ) -> bool:
        """best-effort 取消在途分段；未启动/已终态返回 False。"""
        workflow_id = segment_workflow_id(space_id, run_id, segment)
        with self._lock:
            if self._dbos is None or self._db_dir != db_dir:
                return False
            dbos = self._dbos
        try:
            dbos.cancel_workflow(workflow_id)
            return True
        except Exception:  # noqa: BLE001 - 取消是增强，store 已是真相
            return False

    def _destroy_locked(self) -> None:
        dbos, self._dbos = self._dbos, None
        self._step_fn = None
        self._workflow_fn = None
        self._set_workflow_id = None
        self._db_dir = None
        if isinstance(self._bodies, dict):
            self._bodies.clear()
        from src.common.halt_value import callable_attr_or_none

        destroy = callable_attr_or_none(dbos, "destroy")
        if destroy is not None:
            destroy()

    def shutdown(self) -> None:
        from src.common.halt_value import active_count_or_none

        with self._lock:
            active = active_count_or_none(self._active)
            if active is None or active > 0:
                raise DurableUnavailableError("有在途 durable 分段，拒绝 shutdown")
            self._destroy_locked()


_runner = _SegmentRunner()


def run_durable_segment(**kwargs: Any) -> str:
    return _runner.run_segment(**kwargs)


def ensure_durable_launched(*, db_dir: str, body_factory: SegmentBodyFactory) -> None:
    """启动 runner 并触发 DBOS 对 PENDING 分段的自动恢复。"""
    _runner.ensure_launched(db_dir=db_dir, body_factory=body_factory)


def cancel_durable_segment(**kwargs: Any) -> bool:
    return _runner.cancel_segment(**kwargs)


def shutdown_durable_runner() -> None:
    """关停进程内 runner（测试隔离/进程退出）；在途分段时拒绝。"""
    _runner.shutdown()


def durable_runner_launched() -> bool:
    return _runner.launched
