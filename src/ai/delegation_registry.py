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

判定唯一权威（双引擎第八十一批 A）：派活准入判定（缺归属/父子 Space
不一致/声明 Space 不一致父先于子/Space 推导声明→父→子→未绑桶/环/深度帽/
暂停最后）在 TS 核 sidecar/src/delegation-registry.ts（IPC
delegation.registry），本模块只采集 typed facts（在位布尔、Space 相等
布尔、环布尔、链长、深度帽、暂停标志）并适配回旧记录/异常形态，active/
recent 表、锁、链 contextvar、id、goal/task 文本、时间戳与错误文案渲染
留 Python。Python 旧判定已删；核心不可用 fail-closed 抛
DelegationRejected，绝不编造放行。agent id、Space id、goal、task id、
凭证不进 IPC。准入判定在登记锁内完成（暂停标志与入表原子，暂停在准入
中途落地仍拒绝，与旧判定同口径）。
"""

from __future__ import annotations

import contextvars
import threading
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.common.chain_value import judged_paused
from src.common.spawn_value import judged_spawn_flag
from src.common.delegate_value import (
    delegate_verdict_or_none, judged_chain, judged_delegate_id,
    judged_delegate_text, judged_principal, judged_status,
    judged_timestamp,
)
from src.common.limit_value import clamped_limit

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

    def __post_init__(self) -> None:
        # 直构同判定（delegate-check）：容器 id/裸串链/垃圾状态/
        # NaN 时间绝不照存；缺归属显性拒绝。
        self.delegation_id = judged_delegate_id(self.delegation_id)
        self.parent_agent_id = judged_delegate_id(self.parent_agent_id)
        self.child_agent_id = judged_delegate_id(self.child_agent_id)
        if not (self.delegation_id and self.parent_agent_id
                and self.child_agent_id):
            raise ValueError("委派记录缺 delegation/parent/child 归属")
        self.space_id = judged_delegate_id(self.space_id)
        self.goal = judged_delegate_text(self.goal, 500)
        self.task_id = judged_delegate_id(self.task_id)
        self.chain = judged_chain(self.chain)
        status = judged_status(self.status)
        if status is None:
            raise ValueError("委派记录状态不合法")
        self.status = status
        self.error = judged_delegate_text(self.error, 500)
        created = judged_timestamp(self.created_at)
        if created is None:
            raise ValueError("委派记录 created_at 不合法")
        self.created_at = created
        if self.finished_at is not None:
            finished = judged_timestamp(self.finished_at)
            if finished is None or finished < created:
                raise ValueError("委派记录 finished_at 不合法")
            self.finished_at = finished

    @property
    def depth(self) -> int:
        # chain 含根与本级 child；深度 = 委派跳数。
        return max(0, len(self.chain) - 1)


def current_chain() -> Tuple[str, ...]:
    """当前执行上下文的委派链（根在前）；嵌套编排据此继承深度与环信息。"""
    return _chain_var.get()


def _register_verdict(facts: dict[str, Any]) -> dict[str, Any]:
    """问 TS 核要准入判定；核心不可用 fail-closed 拒绝派活。

    判定是纯函数（facts 快照、无状态），transport 瞬时失败
    （one-shot Node 冷启逼近 10s 超时、CI shard 负载下
    dispatcher_cycle 红同族：环判定没拿到、只剩核心不可用）
    重试一次再 fail-closed；重试不产生第二判定权威，
    两次都失败仍绝不编造放行。"""
    verdict = None
    last_exc: Exception | None = None
    for _attempt in range(2):
        try:
            from src.dual_engine.delegation_registry import (
                GLOBAL_SPACE,
                default_client,
            )

            verdict = default_client().call("register", GLOBAL_SPACE, facts)
            last_exc = None
            break
        except Exception as exc:  # noqa: BLE001 - 核心不可用绝不编造放行
            last_exc = exc
    if last_exc is not None:
        raise DelegationRejected(
            "委派登记判定核心不可用，拒绝派活（fail-closed），活的继续。"
        ) from last_exc
    judged = delegate_verdict_or_none(verdict, facts)
    if judged is None:
        # 篡改 verdict（假 accept 绕暂停/环/跨 Space、额外 secret
        # 键、垃圾 source/depth）绝不回填放行。
        raise DelegationRejected(
            "委派登记判定核心不可用，拒绝派活（fail-closed），活的继续。"
        )
    return judged


def _rejection_message(
    reason: str,
    *,
    parent: str,
    child: str,
    space: str,
    parent_space: str,
    child_space: str,
    base_chain: tuple[str, ...],
    max_depth: int,
) -> str:
    """按 TS 核拒绝原因渲染旧文案（id/Space 只在本层拼，不进 IPC）。"""
    if reason == "missing_attribution":
        return "委派登记缺 parent/child agent 归属，拒绝派活。"
    if reason == "parent_child_space_mismatch":
        return (
            f"跨 Space 委派被拒绝：父 agent 属 Space {parent_space}，"
            f"子 agent 属 Space {child_space}。跨 Space 派活默认禁止，"
            "不静默改派。"
        )
    if reason in ("parent_space_mismatch", "child_space_mismatch"):
        label = "父" if reason == "parent_space_mismatch" else "子"
        owner = parent_space if label == "父" else child_space
        return (
            f"跨 Space 委派被拒绝：{label} agent 属 Space {owner}，"
            f"委派 Space 为 {space}。跨 Space 派活默认禁止，不静默改派。"
        )
    if reason == "cycle":
        return (
            f"委派环被拒绝：{child} 已在委派链 "
            f"{' -> '.join(base_chain + (parent,))} 中，不许互调成环。"
        )
    if reason == "depth_exceeded":
        return (
            f"委派深度超帽被拒绝：链长 {len(base_chain) + 1} > 上限 "
            f"{max_depth}，不许无界嵌套派活。"
        )
    if reason == "spawn_paused":
        return "委派暂停中（spawn paused）：新派活被拒绝，活的继续。"
    return "委派登记判定核心不可用，拒绝派活（fail-closed），活的继续。"


class DelegationRegistry:
    """活委派登记表：active + 有界 recent，线程安全。"""

    def __init__(self, *, recent_cap: int = RECENT_CAP,
                 max_depth: int = MAX_DELEGATION_DEPTH) -> None:
        self._lock = threading.Lock()
        self._active: Dict[str, DelegationRecord] = {}
        self._recent: Dict[str, DelegationRecord] = {}
        self._recent_cap = clamped_limit(recent_cap, default=RECENT_CAP, high=10000)
        self._max_depth = clamped_limit(max_depth, default=MAX_DELEGATION_DEPTH, high=32)
        self._spawn_paused = False

    # -- spawn 暂停（Hermes set_spawn_paused 模型：只拦新派，活的不动） ------
    def set_spawn_paused(self, paused: bool) -> bool:
        with self._lock:
            self._spawn_paused = judged_paused(paused)
            return self._spawn_paused

    def is_spawn_paused(self) -> bool:
        with self._lock:
            return judged_spawn_flag(self._spawn_paused)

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
        parent = judged_principal(parent_agent_id)
        child = judged_principal(child_agent_id)
        space = judged_principal(space_id)
        parent_space = judged_principal(parent_space_id)
        child_space = judged_principal(child_space_id)
        base_chain = judged_chain(chain) if chain is not None \
            else judged_chain(current_chain())
        if not parent or not child:
            # 容器/空 id 绝不 repr 进记录，缺归属 fail-closed。
            raise DelegationRejected("委派登记缺 parent/child 归属，拒绝派活。")
        # 准入判定唯一权威在 TS 核；锁内判定+入表保暂停原子性。
        with self._lock:
            if type(getattr(self, "_active", None)) is not dict:
                raise DelegationRejected(
                    "委派登记表不可用，拒绝派活（fail-closed）。")
            facts = {
                "parent_present": bool(parent),
                "child_present": bool(child),
                "parent_space_present": bool(parent_space),
                "child_space_present": bool(child_space),
                "declared_space_present": bool(space),
                "parent_child_space_equal": parent_space == child_space,
                "parent_declared_space_equal": parent_space == space,
                "child_declared_space_equal": child_space == space,
                "child_equals_parent": child == parent,
                "child_in_chain": child in base_chain,
                "chain_length": len(base_chain),
                "max_depth": self._judged_max_depth(),
                "spawn_paused": judged_spawn_flag(self._spawn_paused),
            }
            # 回填判定：篡改 verdict 绝不绕暂停/环/跨 Space 放行。
            verdict = delegate_verdict_or_none(
                _register_verdict(facts), facts)
            if verdict is None:
                raise DelegationRejected(
                    "委派登记判定核心不可用，拒绝派活"
                    "（fail-closed），活的继续。")
            if verdict.get("decision") != "accept":
                raise DelegationRejected(_rejection_message(
                    str(verdict.get("reason") or ""),
                    parent=parent, child=child, space=space,
                    parent_space=parent_space, child_space=child_space,
                    base_chain=base_chain, max_depth=self._judged_max_depth(),
                ))
            # Space 推导来源由 TS 核裁定，本层只按来源取自家值。
            source = verdict.get("space_source")
            resolved_space = (
                space if source == "declared"
                else parent_space if source == "parent"
                else child_space if source == "child"
                else ""
            )
            record = DelegationRecord(
                delegation_id=f"dlg_{uuid.uuid4().hex[:12]}",
                parent_agent_id=parent,
                child_agent_id=child,
                space_id=resolved_space,
                goal=judged_delegate_text(goal, 500),
                task_id=judged_delegate_id(task_id),
                chain=base_chain + (parent, child),
            )
            self._active[record.delegation_id] = record
            return record

    def _judged_max_depth(self) -> int:
        return clamped_limit(getattr(self, "_max_depth", None),
                             default=MAX_DELEGATION_DEPTH, high=32)

    def _judged_recent_cap(self) -> int:
        return clamped_limit(getattr(self, "_recent_cap", None),
                             default=RECENT_CAP, high=10000)

    def _table(self, name: str) -> Dict[str, DelegationRecord]:
        table = getattr(self, name, None)
        return table if type(table) is dict else {}

    def finish(self, delegation_id: str, *, status: str = "completed",
               error: str = "") -> Optional[DelegationRecord]:
        with self._lock:
            active = self._table("_active")
            recent = self._table("_recent")
            key = judged_delegate_id(delegation_id)
            record = active.pop(key, None) if key else None
            if record is None:
                found = recent.get(key) if key else None
                return found if type(found) is DelegationRecord else None
            if type(record) is not DelegationRecord:
                return None
            judged = judged_status(status)
            record.status = judged if judged in (
                "completed", "failed", "cancelled") else "failed"
            record.error = judged_delegate_text(error, 500)
            record.finished_at = time.time()
            if type(getattr(self, "_recent", None)) is not dict:
                self._recent = {}
            self._recent[record.delegation_id] = record
            cap = self._judged_recent_cap()
            while len(self._recent) > cap:
                self._recent.pop(next(iter(self._recent)))
            return record

    # -- 查询 ----------------------------------------------------------------
    def list_active(self, *, space_id: Optional[str] = None) -> List[DelegationRecord]:
        with self._lock:
            rows = [r for r in self._table("_active").values()
                    if type(r) is DelegationRecord]
        if space_id is not None:
            wanted = judged_principal(space_id)
            rows = [r for r in rows
                    if judged_principal(r.space_id) == wanted]
        return rows

    def list_recent(self, *, space_id: Optional[str] = None) -> List[DelegationRecord]:
        with self._lock:
            rows = [r for r in self._table("_recent").values()
                    if type(r) is DelegationRecord]
        if space_id is not None:
            wanted = judged_principal(space_id)
            rows = [r for r in rows
                    if judged_principal(r.space_id) == wanted]
        return rows

    def attribution(self, delegation_id: str) -> Optional[Dict[str, Any]]:
        key = judged_delegate_id(delegation_id)
        if not key:
            return None
        with self._lock:
            record = self._table("_active").get(key) \
                or self._table("_recent").get(key)
        if type(record) is not DelegationRecord:
            return None
        # Tampered record fields re-judge on the read face: a
        # split-secret goal / garbage status never echoes.
        return {
            "delegation_id": judged_delegate_id(record.delegation_id),
            "parent_agent_id": judged_principal(
                record.parent_agent_id),
            "child_agent_id": judged_principal(record.child_agent_id),
            "space_id": judged_principal(record.space_id),
            "goal": judged_delegate_text(record.goal, 500),
            "task_id": judged_delegate_id(record.task_id),
            "depth": max(0, len(judged_chain(record.chain)) - 1),
            "status": judged_status(record.status) or "failed",
        }


#: 进程级唯一登记面。测试/隔离场景可注入独立实例。
REGISTRY = DelegationRegistry()


def run_with_chain(chain: Sequence[str], fn, *args, **kwargs):
    """在委派链上下文中执行 fn（嵌套派活据此做环/深度检测）。"""
    token = _chain_var.set(judged_chain(chain))
    try:
        return fn(*args, **kwargs)
    finally:
        _chain_var.reset(token)
