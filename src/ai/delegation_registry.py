"""委派登记唯一面（序6 Orchestrator 收敛，2026-12-19）。

模型适配自 Hermes Agent ``agent/subagents/registry.py``（f475d8c，MIT）：
活子代理登记表（active 表 + 有界 FIFO recent 表保留归属）、spawn 暂停开关、
祖先链深度帽（上游 ``MAX_ANCESTOR_HOPS = 8``）。上游的 steer/stop 控制面与
gateway 权威捕获依赖 Hermes 内部面，未移植；JARVIS 层新增（先移植核心、
再加 Space/审批的不变量层）：

- 每条委派带 ``space_id`` + parent/child agent 归属；父或子所属 Space 与
  委派 Space 不一致（两者皆非空）即跨 Space，fail-closed 拒绝，绝不静默
  改派到别的 Space。空 Space = global_legacy 未绑桶（与 runtime_scope
  口径一致），只登记不跨界。
- 无界互调防护：委派链（chain）经 contextvar 随执行传播，嵌套编排自动
  继承；child 已在链中（含自委派）= 环，拒绝；链长达深度帽拒绝。
- 登记是唯一面：TeamOrchestrator（Orchestrator 唯一权威）每次派活先登记、
  后执行、毕终态；未登记的派活不存在。拒绝发生在 runner 调用之前。
"""

from __future__ import annotations

import contextvars
import threading
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

#: 委派链深度帽（Hermes MAX_ANCESTOR_HOPS 同值）。
MAX_DELEGATION_DEPTH = 8
#: recent 表有界保留（Hermes _RECENT_SUBAGENTS_CAP 同值）。
RECENT_CAP = 200

_chain_var: contextvars.ContextVar[Tuple[str, ...]] = contextvars.ContextVar(
    "jarvis_delegation_chain", default=()
)


class DelegationRejected(Exception):
    """委派被登记面拒绝（跨 Space/环/超深/暂停）：fail-closed，不执行。"""


@dataclass
class DelegationRecord:
    delegation_id: str
    parent_agent_id: str
    child_agent_id: str
    space_id: str
    goal: str = ""
    task_id: str = ""
    chain: Tuple[str, ...] = ()
    status: str = "active"  # active | completed | failed | cancelled
    error: str = ""
    created_at: float = field(default_factory=time.time)
    finished_at: Optional[float] = None

    @property
    def depth(self) -> int:
        # chain 含根与本级 child；深度 = 委派跳数。
        return max(0, len(self.chain) - 1)


def current_chain() -> Tuple[str, ...]:
    """当前执行上下文的委派链（根在前）；嵌套编排据此继承深度与环信息。"""
    return _chain_var.get()


class DelegationRegistry:
    """活委派登记表：active + 有界 recent，线程安全。"""

    def __init__(self, *, recent_cap: int = RECENT_CAP,
                 max_depth: int = MAX_DELEGATION_DEPTH) -> None:
        self._lock = threading.Lock()
        self._active: Dict[str, DelegationRecord] = {}
        self._recent: Dict[str, DelegationRecord] = {}
        self._recent_cap = max(1, int(recent_cap))
        self._max_depth = max(1, int(max_depth))
        self._spawn_paused = False

    # -- spawn 暂停（Hermes set_spawn_paused 模型：只拦新派，活的不动） ------
    def set_spawn_paused(self, paused: bool) -> bool:
        with self._lock:
            self._spawn_paused = bool(paused)
            return self._spawn_paused

    def is_spawn_paused(self) -> bool:
        with self._lock:
            return self._spawn_paused

    # -- 登记（执行前唯一入口，拒绝即不执行） --------------------------------
    def register(
        self,
        *,
        parent_agent_id: str,
        child_agent_id: str,
        space_id: str = "",
        parent_space_id: Optional[str] = None,
        child_space_id: Optional[str] = None,
        goal: str = "",
        task_id: str = "",
        chain: Optional[Sequence[str]] = None,
    ) -> DelegationRecord:
        parent = str(parent_agent_id or "").strip()
        child = str(child_agent_id or "").strip()
        space = str(space_id or "").strip()
        if not parent or not child:
            raise DelegationRejected("委派登记缺 parent/child agent 归属，拒绝派活。")
        parent_space = str(parent_space_id or "").strip()
        child_space = str(child_space_id or "").strip()
        # 父/子归属不一致即跨 Space，与委派 Space 是否自报无关：
        # 自报空 Space 不得绕过父子不一致（第八批 Space 负测扩面）。
        if parent_space and child_space and parent_space != child_space:
            raise DelegationRejected(
                f"跨 Space 委派被拒绝：父 agent 属 Space {parent_space}，"
                f"子 agent 属 Space {child_space}。跨 Space 派活默认禁止，"
                "不静默改派。"
            )
        for label, owner in (("父", parent_space), ("子", child_space)):
            if space and owner and owner != space:
                raise DelegationRejected(
                    f"跨 Space 委派被拒绝：{label} agent 属 Space {owner}，"
                    f"委派 Space 为 {space}。跨 Space 派活默认禁止，不静默改派。"
                )
        # 委派 Space 省略时由父/子归属推导登记，不落 global_legacy
        # 桶掩盖真实归属；两者皆空才是未绑桶。
        space = space or parent_space or child_space
        base_chain = tuple(chain) if chain is not None else current_chain()
        if child == parent or child in base_chain:
            raise DelegationRejected(
                f"委派环被拒绝：{child} 已在委派链 {' -> '.join(base_chain + (parent,))} 中，"
                "不许互调成环。"
            )
        full_chain = base_chain + (parent, child)
        if len(full_chain) - 1 > self._max_depth:
            raise DelegationRejected(
                f"委派深度超帽被拒绝：链长 {len(full_chain) - 1} > 上限 {self._max_depth}，"
                "不许无界嵌套派活。"
            )
        with self._lock:
            if self._spawn_paused:
                raise DelegationRejected("委派暂停中（spawn paused）：新派活被拒绝，活的继续。")
            record = DelegationRecord(
                delegation_id=f"dlg_{uuid.uuid4().hex[:12]}",
                parent_agent_id=parent,
                child_agent_id=child,
                space_id=space,
                goal=str(goal or "")[:500],
                task_id=str(task_id or ""),
                chain=full_chain,
            )
            self._active[record.delegation_id] = record
            return record

    def finish(self, delegation_id: str, *, status: str = "completed",
               error: str = "") -> Optional[DelegationRecord]:
        with self._lock:
            record = self._active.pop(delegation_id, None)
            if record is None:
                return self._recent.get(delegation_id)
            record.status = status
            record.error = str(error or "")[:500]
            record.finished_at = time.time()
            self._recent[delegation_id] = record
            while len(self._recent) > self._recent_cap:
                self._recent.pop(next(iter(self._recent)))
            return record

    # -- 查询 ----------------------------------------------------------------
    def list_active(self, *, space_id: Optional[str] = None) -> List[DelegationRecord]:
        with self._lock:
            rows = list(self._active.values())
        if space_id is not None:
            rows = [r for r in rows if r.space_id == space_id]
        return rows

    def list_recent(self, *, space_id: Optional[str] = None) -> List[DelegationRecord]:
        with self._lock:
            rows = list(self._recent.values())
        if space_id is not None:
            rows = [r for r in rows if r.space_id == space_id]
        return rows

    def attribution(self, delegation_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            record = self._active.get(delegation_id) or self._recent.get(delegation_id)
        if record is None:
            return None
        return {
            "delegation_id": record.delegation_id,
            "parent_agent_id": record.parent_agent_id,
            "child_agent_id": record.child_agent_id,
            "space_id": record.space_id,
            "goal": record.goal,
            "task_id": record.task_id,
            "depth": record.depth,
            "status": record.status,
        }


#: 进程级唯一登记面。测试/隔离场景可注入独立实例。
REGISTRY = DelegationRegistry()


def run_with_chain(chain: Sequence[str], fn, *args, **kwargs):
    """在委派链上下文中执行 fn（嵌套派活据此做环/深度检测）。"""
    token = _chain_var.set(tuple(chain))
    try:
        return fn(*args, **kwargs)
    finally:
        _chain_var.reset(token)
