"""贾维斯的一队：队长单例（7-3 Step 2/3/4，七家合并 P5/P6）。

Hughes 只跟一个贾维斯说话——这里是队长（贾维斯本体）建队、派活、汇总、
拍板、急停的唯一入口：

* 建队：队长 + 查资料 / 整理 / 提醒 / 写代码 4 个固定角色；V4 动态扩编
  （Hermes subagent spawn 语义）：同角色队员全忙时按需增派同角色队员
  （每角色上限 MAX_MEMBERS_PER_ROLE，含首名），达上限才拒绝，不抢占在跑者；
  队员拿角色提示词（``ROLE_SYSTEM_PROMPTS``，本模块持有），没有独立
  聊天入口、不直接接 Hughes 的消息。
* 派活：经编排唯一权威 ``TeamOrchestrator``（单任务预绑定图，异步线程、
  120 秒超时、超时/连接失败重试 1 次、同一队员已有在跑任务时拒绝、
  不并行抢占、不换人、不汇总），任务与消息落 ``team_store``（SQLite，
  重启后还在）。派活登记唯一面 = delegation_registry：受理前同步预
  登记，跨 Space/环/超深 fail-closed 同步拒绝且不执行、不建任务。
  （原 ai.collaboration MultiAgentTeam 执行体已于 2026-12-19 后端融合
  第七批迁入 TeamOrchestrator 并删除，本模块只剩角色表与持久化胶水。）
* 拍板：含危险动作的派活先挂为 awaiting_approval，Hughes 批了才跑、
  拒了标 rejected；没批之前队员一个字也不执行。
* 急停：``stop_all`` 一次取消全部在跑与待批任务（只做 DB 写 + 标志位，
  5 秒内完成）；后台晚归的结果不再采用。
* 恢复：网关重启后，``recover_unfinished`` 把上次中断前还在跑的任务
  标失败并写清原因，待批任务原样保留（审批不丢）。
* 成品（P5）：队员完成时产物先落盘为真实文件（队员工作区
  ``agents/<agent_id>/workspace/<task_id>.md``），再记完成；写失败
  不谎称已交付。队员只能读写自己工作区里的文件（路径校验），Hughes
  与队长能看到全部。
* 换模型（P6）：每名队员可配不同模型——配的是 Hughes 在设置 → 模型管理
  里已保存的模型配置 id（Key 只存在模型配置中心，队员表里不存 Key）；
  没配就与贾维斯共用默认模型；配的模型找不到了老实报错、不静默换人。

审计：每次派活、审批决定、重试/取消/换人、急停都写审计
（``src/kernels/audit/``），归属调用方账号（队员的记录挂在队长名下）。
"""

from __future__ import annotations

import logging
import os
import re
import threading
import time
import uuid
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

from src.common.atomic_write import atomic_write_text, read_bounded_text
from src.common.data_paths import repo_root, resolve_store_path

from .employee import Agent, AgentStatus
from .providers import (
    DEMO_MODEL_NOT_CONFIGURED_MESSAGE,
    MODEL_NOT_CONFIGURED_MESSAGE,
)
from .team_store import (
    STORE_MODULE_IMPORTED_AT, HeldTaskLimitError, get_team_store)
from src.kernels.audit.state_change import make_state_auditor
from src.common.state_audit import emit_avatar_event_safe
from src.common.policy_value import DOT_SEGMENTS

logger = logging.getLogger(__name__)


def _sync_team_task_to_ledger(record: Dict[str, Any], *, space_id: str = "") -> None:
    """任务合一⑤前置：执行记录只写统一台账（source=team 实体 +
    steps 执行记录 + runs 事件，旧 team_task_ 编号原样作 task_id），
    A team_tasks 已删/存量只读。store 已先落台账，本同步补
    space_id 并幂等对齐；写失败只记日志、不拖垮派活，下次状态
    触达幂等补齐。"""
    try:
        from src.gateway.task_ledger import get_task_ledger

        meta = record.get("meta") or {}
        get_task_ledger().sync_team_execution(
            record,
            space_id=space_id or str(meta.get("space_id") or "") or None,
        )
    except Exception:  # noqa: BLE001 - 台账同步不拖垮派活
        logger.exception(
            "team task ledger sync failed: %s", record.get("task_id"))


# 异步派活默认超时（7-3 §4.1：与网关生成超时同一口径，默认 120 秒）。
DEFAULT_DELEGATE_TIMEOUT_SECONDS = 120.0

#: V4 动态扩编：每角色队员上限（含首名）。扩编只增同角色执行者，
#: 角色提示词/工具子集/模型配置/审批与 Space 守卫与首名完全一致，
#: 委派仍经 delegation_registry 唯一登记面，不建第二账本。
#: 这是预算宽裕时的天花板；预算紧时动态帽收紧（见 _budget_dynamic_cap，
#: 判定唯一权威 = budget_policy/TS budget 引擎，本模块不造第二判定）。
MAX_MEMBERS_PER_ROLE = 3

#: I/J v62: explicit in-flight delegation admission cap. Member caps
#: bounded this only indirectly (4 roles x cap); each delegation is a
#: bare delegate thread + worker thread, and thread-start failure left
#: the member BUSY forever. Full fails fast team_busy before dispatch
#: registration/record/thread, slot released when the delegate thread
#: truly ends.
DEFAULT_TEAM_MAX_IN_FLIGHT = 12
_TEAM_MAX_ENV = "JARVIS_TEAM_MAX_IN_FLIGHT"


def _team_max_in_flight() -> int:
    try:
        value = int((os.environ.get(_TEAM_MAX_ENV) or "").strip())
    except (TypeError, ValueError):
        return DEFAULT_TEAM_MAX_IN_FLIGHT
    return max(1, min(64, value))


def _budget_dynamic_cap() -> tuple:
    """扩编动态帽：(每角色上限, budget_state)。

    原始数只取既有单一账本（主账号月上限 a3s owner_cap + 本月花费
    owner_monthly_cost），判定只走 budget_policy.evaluate_usd_budget
    （TS budget 唯一权威）；a3s 自有 capped/warning ratio 判定不用。
    未设上限 -> 天花板（不调引擎）；warning -> 2；hard_stop/未定价
    阻断/引擎不可用 -> 1（只用首名、不扩编，fail-closed）。
    """
    try:
        from src.gateway.a3s import load_state, owner_monthly_cost

        cap = load_state().get("owner_cap") or {}
        cap_usd = cap.get("cap_usd")
        if cap_usd is None:
            return MAX_MEMBERS_PER_ROLE, "unconfigured"
        owner = str(cap.get("owner") or "")
        cost_info = owner_monthly_cost(owner)
        from src.integrations.paperclip.budget_policy import (
            BudgetScopeType, evaluate_usd_budget)

        verdict = evaluate_usd_budget(
            limit_usd=float(cap_usd),
            observed_usd=float(cost_info.get("cost") or 0),
            scope_type=BudgetScopeType.SPACE,
            scope_id="team-scale-out",
            unpriced_event_count=len(cost_info.get("unknown_models") or []),
            hard_stop_enabled=True,
        )
    except Exception:  # noqa: BLE001 - 引擎/账本不可用 fail-closed 不扩编
        logger.warning("budget dynamic cap unavailable; cap=1", exc_info=True)
        return 1, "unavailable"
    if verdict.unpriced_usage_blocked or verdict.status.value == "hard_stop":
        return 1, verdict.status.value
    if verdict.status.value == "warning":
        return 2, "warning"
    return MAX_MEMBERS_PER_ROLE, "ok"


class Role(Enum):
    """Specialized agent roles (MASTER-SPEC §63, scenario §228)."""
    MANAGER = "manager"
    RESEARCHER = "researcher"
    ANALYST = "analyst"
    QA = "qa"
    # 7-3 §3 的固定队形：提醒员复用 QA 的检查职责，写代码员是新增角色。
    REMINDER = "reminder"
    CODER = "coder"
    GENERAL = "general"


# 7-3 §3：每个角色的系统提示词（队长派活时默认用）。
# 队员只认队长派发的任务书，不认消息正文里的自由文本指令；危险动作
# （写文件 / 删文件 / 改代码 / 对外发消息）一律先等审批，不自己动手。
ROLE_SYSTEM_PROMPTS = {
    Role.MANAGER: (
        "你是贾维斯，队长。Hughes 只跟你一个人说话。你负责拆任务、派活、"
        "汇总结果、回 Hughes 话。队员的回答要标来源；没干完就如实说没干完，"
        "不编一个“已完成”交差。"
    ),
    Role.RESEARCHER: (
        "你是查资料员，只做查资料：联网查东西、知识库检索、汇总来源与时间。"
        "每条关键结论必须标来源与查到的时间；查不到就说查不到，不编答案。"
        "回答前必须走核实检查点（answer_with_verification）：有来源才说，"
        "没来源标“没来源”，查不到就说查不到，不编来源和数字。"
        "你不写文件、不跑命令、不对外发消息。"
    ),
    Role.ANALYST: (
        "你是整理员，只做整理：读文件、汇总表格、写摘要、归档。"
        "写文件必须先走审批，没批之前一个字也不落盘；不删文件、不改代码、"
        "不动系统设置。"
    ),
    Role.REMINDER: (
        "你是提醒员，只做提醒与检查：管提醒、到点催办、检查队员产物的完整性。"
        "你不替 Hughes 做决定、不代发消息；发现问题如实报给队长。"
    ),
    Role.CODER: (
        "你是写代码员，只出提议与补丁说明，不直接写文件、不直接跑命令。"
        "禁区（src/security、src/identity、src/gateway/auth.py、src/selfmod）"
        "永远不动；改代码合入必须等 Hughes 点确认。"
    ),
}

#: 7-3 §3：每个角色能调的聊天工具（capability 名）。队员的工具是贾维斯
#: 工具集的子集（取交集，不放大）；角色表里没有的工具，队员调不到。
ROLE_TOOL_ALLOWLIST = {
    "researcher": frozenset(
        {"memory.search", "knowledge.search", "python_compute", "system.status"}
    ),
    "analyst": frozenset(
        {"memory.search", "file.read", "file.list", "knowledge.search"}
    ),
    "reminder": frozenset({"memory.search", "reminder.manage"}),
    "coder": frozenset({"memory.search", "file.read", "file.list"}),
    # 队长与通用角色不设子集（队长就是贾维斯本体）。
    "manager": None,
    "general": None,
}

#: 危险动作种类（7-3 Step 4）：派活时标上，审批条目与汇总里原样带上。
DANGER_KINDS = ("delete_file", "code_merge", "send_message")

#: 超时 / 连接类失败才重试（7-3 §6，与聊天 chat_with_retry 同一规则）；
#: 产出过内容后绝不重试。
_RETRYABLE_ERROR_MARKERS = (
    "超时", "timeout", "Timeout", "timed out",
    "connection", "Connection", "connect", "Connect",
    "暂时", "temporarily",
)

#: 角色名（网关/聊天传进来的字符串）→ Role 枚举。
ROLE_BY_NAME = {
    "manager": Role.MANAGER,
    "researcher": Role.RESEARCHER,
    "analyst": Role.ANALYST,
    "reminder": Role.REMINDER,
    "coder": Role.CODER,
}

#: 本进程启动时间（重启恢复的判定线）。锚点取 team_store 的导入时间：
#: 建任务必经 team_store，所以本进程的任务一定晚于它。
_PROCESS_STARTED_AT = STORE_MODULE_IMPORTED_AT

#: 队员工作区 agent_id 只许安全字符（防路径穿越）。
_AGENT_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")

# 队员可用状态：没跑过（IDLE）或上一件干完了（COMPLETED）；
# FAILED/STOPPED/PAUSED 不自动接新活。
_AVAILABLE = (AgentStatus.IDLE, AgentStatus.COMPLETED)


def _avatar_collaboration(started: bool, manager_id: str, target: str,
                          task_id: str = "", step: str = "") -> None:
    """真实协作开始/结束 -> E 线引擎 Collaborating 活动（双向归属）。

    只在真实执行开始/结束时调用；状态面失败绝不拖垮派活业务。
    """
    try:
        from src.avatar_state_adapters import (
            notify_collaboration_ended,
            notify_collaboration_started,
        )

        if started:
            notify_collaboration_started(
                target, collaborators=[manager_id],
                task_id=task_id or None, step=step)
            notify_collaboration_started(
                manager_id, collaborators=[target],
                task_id=task_id or None, step=step)
        else:
            notify_collaboration_ended(target, task_id=task_id or None)
            notify_collaboration_ended(manager_id, task_id=task_id or None)
    except Exception:  # noqa: BLE001 - 状态面不拖垮业务
        pass


_audit = make_state_auditor(logger, "team")


class TeamService:
    """队长（贾维斯）的一队：建队、派活、拍板、急停、恢复、汇总。

    执行编排唯一权威 = TeamOrchestrator；本类只持有队员 Agent、角色表
    与 team_store 持久化/产物/状态面胶水，不再有第二执行体。
    """

    def __init__(
        self,
        provider: Any = None,
        store: Any = None,
        provider_factory: Optional[Callable[[str], Any]] = None,
        budget_cap_provider: Optional[Callable[[], tuple]] = None,
    ) -> None:
        self._provider = provider
        # 扩编动态帽判定出口（默认接 TS budget 引擎；测试可注入差分）。
        self._budget_cap_provider = budget_cap_provider or _budget_dynamic_cap
        self._cap_cache: tuple = (0.0, MAX_MEMBERS_PER_ROLE, "unconfigured")
        self._provider_factory = provider_factory
        # 显式传了 store（测试）就用它；没传则每次取 get_team_store() 单例，
        # 避免 reset_team_store() 之后还指着已关闭的旧连接。
        self._explicit_store = store
        self._members: Dict[str, Agent] = {}
        # V4 扩编池：role -> 增派队员（首名在 _members，池只放增派者）。
        self._pool: Dict[str, List[Agent]] = {}
        self._manager_id: str = ""
        self._store_ref: Any = None
        self._lock = threading.RLock()
        self._recovered = False
        # 已终态（超时 / 已叫停）的任务 id：后台线程晚归时不再改写记录。
        self._final_tasks: set = set()
        self._final_lock = threading.Lock()
        self._in_flight = 0
        self._in_flight_lock = threading.Lock()

    @property
    def _store(self) -> Any:
        if self._explicit_store is not None:
            return self._explicit_store
        return get_team_store()

    def _mark_final(self, task_id: str) -> bool:
        """把任务标为终态；已终态返回 False（晚归的线程不再写）。"""
        with self._final_lock:
            if task_id in self._final_tasks:
                return False
            self._final_tasks.add(task_id)
            return True

    def _claim_in_flight(self) -> bool:
        lock = getattr(self, "_in_flight_lock", None)
        if lock is None:
            lock = self._in_flight_lock = threading.Lock()
            self._in_flight = 0
        with lock:
            if self._in_flight >= _team_max_in_flight():
                return False
            self._in_flight += 1
            return True

    def _release_in_flight(self) -> None:
        lock = getattr(self, "_in_flight_lock", None)
        if lock is None:
            return
        with lock:
            self._in_flight = max(0, self._in_flight - 1)

    # ── 建队 ──

    def _base_provider(self) -> Any:
        if self._provider is not None:
            return self._provider
        from .providers import get_provider

        return get_provider()

    def _ensure_members(self) -> None:
        with self._lock:
            if self._members:
                # store 单例被 reset 过（测试换库）时重建队伍，不指旧连接。
                if self._explicit_store is None and self._store_ref is not get_team_store():
                    self._members = {}
                    self._pool = {}
                    self._manager_id = ""
                    self._recovered = False
                else:
                    return
            provider = self._base_provider()
            manager = Agent(
                id=f"manager_{uuid.uuid4().hex[:8]}",
                agent_type=Role.MANAGER.value, name="jarvis",
                provider=provider,
                system_prompt=ROLE_SYSTEM_PROMPTS[Role.MANAGER],
            )
            self._members[Role.MANAGER.value] = manager
            self._manager_id = manager.id
            for role in (Role.RESEARCHER, Role.ANALYST, Role.REMINDER, Role.CODER):
                agent = Agent(
                    id=f"{role.value}_{uuid.uuid4().hex[:8]}",
                    agent_type=role.value, name=role.value,
                    provider=provider,
                    system_prompt=ROLE_SYSTEM_PROMPTS[role],
                )
                agent.provider_resolver = (
                    lambda role_value=role.value: self.provider_for_member(role_value)
                )
                self._members[role.value] = agent
                # 空白开局：建队只雇内存里的执行者，不写队员记录；队员记录
                # 只在真派活给这个角色时经 create_task/create_held_task +
                # ensure_member 按需建。
            self._store_ref = self._store
            if not self._recovered:
                self._recovered = True
                self.recover_unfinished()
                # 任务合一③：存量逐行对账回填台账（幂等；无存量
                # 不碰台账，失败只记日志不拖垮建队）。
                from .team_reconcile import reconcile_team_tasks_safe

                reconcile_team_tasks_safe(self._store)

    @property
    def manager_id(self) -> str:
        self._ensure_members()
        return self._manager_id

    def _spawn_member(self, role: Role) -> Optional[Agent]:
        """增派一名同角色队员（调用方持锁）。与首名同提示词/同模型解析。

        spawn-check：垃圾 role 绝不崩/repr、不增派；篡改 pool
        形状重建为空表/空列，垃圾行不骑行。"""
        if not isinstance(role, Role) or role not in ROLE_SYSTEM_PROMPTS:
            return None
        if not isinstance(self._pool, dict):
            self._pool = {}
        if not isinstance(self._pool.get(role.value), list):
            self._pool[role.value] = []
        agent = Agent(
            id=f"{role.value}_{uuid.uuid4().hex[:8]}",
            agent_type=role.value, name=role.value,
            provider=self._base_provider(),
            system_prompt=ROLE_SYSTEM_PROMPTS[role],
        )
        agent.provider_resolver = (
            lambda role_value=role.value: self.provider_for_member(role_value)
        )
        self._pool.setdefault(role.value, []).append(agent)
        logger.info("team scale-out: spawned %s member %s (pool=%d)",
                    role.value, agent.id, len(self._pool[role.value]) + 1)
        return agent

    def _dynamic_cap(self) -> tuple:
        """动态帽（30 秒缓存，判定在锁外跑引擎 IPC，不堵派活锁）。"""
        now = time.monotonic()
        cached_at, cap, state = self._cap_cache
        if now - cached_at < 30.0 and cached_at > 0:
            return cap, state
        try:
            # cap-check-c: exact int + known state only, judged
            # by the cap authority; evil hooks/secret states
            # fail closed to the primary member only.
            from src.common.key_value import judged_dynamic_cap

            judged = judged_dynamic_cap(self._budget_cap_provider())
            if judged is None:
                raise ValueError("dynamic cap shape invalid")
            cap, state = judged
        except Exception:  # noqa: BLE001 - fail-closed, no scale-out
            logger.warning(
                "budget dynamic cap provider bad output; cap=1",
                exc_info=True)
            cap, state = 1, "unavailable"
        cap = max(1, min(MAX_MEMBERS_PER_ROLE, cap))
        self._cap_cache = (now, cap, state)
        return cap, state

    def _acquire_member(self, role: Role, *, reserve: bool) -> Optional[Agent]:
        """挑一名可用队员；全忙且未达上限则动态扩编增派。

        reserve=True（立即执行）：锁内即标 BUSY（预留占人；RUNNING 是 execute 自标，预标会让 lifecycle 门拒绝执行），并发派活不会挑到同一人；
        执行被登记面拒绝时由 _start_orchestrated 释放回 IDLE。
        reserve=False（挂起等批）：只确认有人可接，不占人。
        达上限仍全忙返回 None（调用方按 no available 拒绝，不抢占）。
        上限 = 预算动态帽（预算紧时收紧，fail-closed 只用首名）。
        """
        if not isinstance(role, Role) or role not in ROLE_SYSTEM_PROMPTS:
            return None
        cap, _state = self._dynamic_cap()
        with self._lock:
            if not isinstance(self._members, dict):
                self._members = {}
            if not isinstance(self._pool, dict):
                self._pool = {}
            pool_rows = self._pool.get(role.value)
            candidates = []
            primary = self._members.get(role.value)
            if isinstance(primary, Agent):
                candidates.append(primary)
            if isinstance(pool_rows, list):
                candidates.extend(
                    a for a in pool_rows if isinstance(a, Agent))
            for agent in candidates:
                if agent.status in _AVAILABLE:
                    if reserve:
                        agent.status = AgentStatus.BUSY
                    return agent
            if len(candidates) < cap:
                agent = self._spawn_member(role)
                if reserve:
                    agent.status = AgentStatus.BUSY
                return agent
            return None

    def team_formation(self) -> Dict[str, Any]:
        """组队实况（前端/健康面消费）：每角色队员数/在跑数/动态上限。"""
        self._ensure_members()
        cap, budget_state = self._dynamic_cap()
        with self._lock:
            roles: Dict[str, Any] = {}
            if not isinstance(self._members, dict):
                self._members = {}
            if not isinstance(self._pool, dict):
                self._pool = {}
            for role in (Role.RESEARCHER, Role.ANALYST, Role.REMINDER, Role.CODER):
                members = []
                primary = self._members.get(role.value)
                if isinstance(primary, Agent):
                    members.append(primary)
                pool_rows = self._pool.get(role.value)
                if isinstance(pool_rows, list):
                    members.extend(
                        a for a in pool_rows if isinstance(a, Agent))
                roles[role.value] = {
                    "members": len(members),
                    "running": sum(1 for m in members
                                   if m.status in (AgentStatus.RUNNING, AgentStatus.BUSY)),
                    "cap": cap,
                    "agent_ids": [m.id for m in members
                                  if isinstance(m.id, str)],
                }
            return {"roles": roles, "manager_id": self._manager_id,
                    "budget_state": budget_state}

    # ── 派活 / 拍板 / 叫停 ──

    def dispatch(
        self,
        principal: str,
        role: str,
        task: str,
        *,
        plan_id: str = "",
        step_total: int = 1,
        timeout: float = DEFAULT_DELEGATE_TIMEOUT_SECONDS,
        approval_required: bool = False,
        danger_kind: str = "",
        space_id: str = "",
        child_space_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """队长派活：校验 → TeamOrchestrator 预登记 → 异步执行 → 审计。"""
        from src.common.delegate_value import (
            judged_approval_required, judged_danger_kind,
            judged_delegate_id, judged_role, judged_step_total,
            judged_timeout, judged_title,
        )

        # delegate-check：容器 role/task 绝不崩/repr，步数/超时/
        # 危险种类垃圾显性拒绝，approval 假值串不真值读。
        role_key = judged_role(role) or ""
        if role_key not in ROLE_BY_NAME or role_key == "manager":
            raise ValueError(
                "没有这个队员角色（只认 researcher / analyst / "
                "reminder / coder；队长不接派活）"
            )
        task_clean = judged_title(task)
        if not task_clean:
            raise ValueError("任务不能为空")
        danger_clean = judged_danger_kind(danger_kind, DANGER_KINDS)
        if danger_clean is None:
            raise ValueError(
                f"未知的危险动作种类（只认 {list(DANGER_KINDS)}）"
            )
        danger_kind = danger_clean
        step_clean = judged_step_total(step_total)
        if step_clean is None:
            raise ValueError("步数须为 1–10000 的整数")
        step_total = step_clean
        timeout_clean = judged_timeout(timeout)
        if timeout_clean is None:
            raise ValueError("超时秒数要在 0–600 秒之间（不含 0）")
        timeout = timeout_clean
        approval_required = judged_approval_required(approval_required)
        plan_id = judged_delegate_id(plan_id)
        principal = judged_delegate_id(principal)
        space_id = judged_delegate_id(space_id)
        child_space_id = (judged_delegate_id(child_space_id)
                          if child_space_id is not None else None)
        # 接管阻断覆盖 team delegate：队员被 Hughes 接管/ops 暂停期间
        # 不派活（423）；释放后恢复。
        from .takeover_gate import assert_dispatch_allowed

        assert_dispatch_allowed(role_key, self._display_name(role_key))
        self._ensure_members()
        result = self._delegate_async(
            ROLE_BY_NAME[role_key], task_clean,
            plan_id=plan_id, step_total=step_total,
            timeout=float(timeout), approval_required=approval_required,
            danger_kind=danger_kind, space_id=space_id,
            child_space_id=child_space_id,
        )
        _audit(
            "team.dispatch_held" if result.get("status") == "awaiting_approval"
            else "team.dispatch",
            principal_id=principal,
            outcome="success" if result.get("status") in ("accepted", "awaiting_approval")
            else "deny",
            details={
                "role": role_key,
                "task_id": result.get("task_id") or "",
                "plan_id": plan_id,
                "approval_required": approval_required,
                "danger_kind": danger_kind,
                "status": result.get("status"),
                "error": result.get("error") or "",
            },
            correlation_id=str(result.get("correlation_id") or ""),
        )
        return result

    def _delegate_async(
        self, role: Role, task: str, *, plan_id: str, step_total: int,
        timeout: float, approval_required: bool, danger_kind: str,
        space_id: str, child_space_id: Optional[str],
    ) -> Dict[str, Any]:
        """异步派活：派发即返回任务 id，不当场等结果。

        approval_required=True：只登记挂起、不执行，任务挂为
        awaiting_approval，等 approve_task 被 Hughes 批了才跑；没接
        持久化时直接拒绝（挂不起就不能放行，fail-closed）。
        """
        target = self._acquire_member(role, reserve=not approval_required)
        if target is None:
            return {"status": "failed", "error": f"no available {role.value} agent"}
        store = self._store
        correlation_id = f"team_{uuid.uuid4().hex[:12]}"

        if approval_required:
            if store is None:
                return {
                    "status": "failed",
                    "error": "没有接团队持久化，含危险动作的派活不能挂起等批",
                }
            try:
                record = store.create_held_task(
                    role=role.value, title=task, plan_id=plan_id,
                    step_total=step_total, correlation_id=correlation_id,
                    meta={
                        "manager_id": self._manager_id,
                        "agent_id": target.id,
                        "task": task,
                        "timeout": timeout,
                        "step_total": step_total,
                        "danger_kind": danger_kind,
                        "space_id": space_id or "",
                        "child_space_id": child_space_id or "",
                    },
                )
            except HeldTaskLimitError as exc:
                # 待批满员在建单/落账/消息/头像事件前快速失败；
                # 队员未标忙（reserve=False），无副作用可重试。
                return {"status": "failed", "code": "team_held_busy",
                        "retryable": True, "error": str(exc),
                        "role": role.value, "agent_id": target.id}
            task_id = record["task_id"]
            _sync_team_task_to_ledger(record, space_id=space_id)
            store.ensure_member(role.value, agent_id=target.id)
            store.record_message(
                message_id=f"msg_{uuid.uuid4().hex[:12]}",
                sender=self._manager_id, receiver=target.id,
                kind="delegate", summary=task[:200],
                correlation_id=correlation_id,
            )
            emit_avatar_event_safe(target.id, "approval.requested",
                                   source="team_service.dispatch",
                                   danger_kind=danger_kind)
            return {
                "status": "awaiting_approval",
                "task_id": task_id,
                "correlation_id": correlation_id,
                "role": role.value,
                "agent_id": target.id,
                "danger_kind": danger_kind,
            }

        return self._start_orchestrated(
            role=role, target=target, task=task, correlation_id=correlation_id,
            timeout=timeout, space_id=space_id,
            child_space_id=child_space_id,
            create_record=lambda: store.create_task(
                role=role.value, title=task, plan_id=plan_id,
                step_total=step_total, correlation_id=correlation_id,
            ) if store is not None else None,
        )

    def _start_orchestrated(
        self, *, role: Role, target: Agent, task: str,
        correlation_id: str, timeout: float, space_id: str,
        child_space_id: Optional[str],
        create_record: Callable[[], Optional[Dict[str, Any]]],
        existing_task_id: str = "",
        before_start: Optional[Callable[[], None]] = None,
    ) -> Dict[str, Any]:
        """建单任务图 → 同步预登记（拒绝即不执行）→ 标忙落账 → 线程执行。"""
        from .delegation_registry import DelegationRejected, run_with_chain
        from .orchestration import TeamOrchestrator, build_preassigned_graph

        if not self._claim_in_flight():
            # 满员在登记/建单/起线程前快速失败；待批任务留在待批可重试。
            if target.status == AgentStatus.BUSY:
                target.status = AgentStatus.IDLE
            return {"status": "failed", "code": "team_busy",
                    "retryable": True,
                    "error": "team_busy: 队员派活已达上限，请稍后重试",
                    "role": role.value, "agent_id": target.id}

        try:
            store = self._store
            outcome_box: Dict[str, Any] = {}
            graph = build_preassigned_graph(
                correlation_id, task,
                [{"id": correlation_id, "description": task,
                  "task_type": "general", "bot_id": target.id}],
            )
            orch = TeamOrchestrator(
                graph,
                [{"id": target.id, "name": role.value,
                  "space_id": child_space_id or ""}],
                lambda bot_id, brief, *, idempotency_key: self._run_member(
                    target=target, role=role, task=task,
                    correlation_id=correlation_id, timeout=timeout,
                    outcome_box=outcome_box),
                lead_id=self._manager_id, space_id=space_id or "",
                allow_substitute=False, synthesize=False,
            )
            node = graph.tasks[correlation_id]
            try:
                delegation = orch.register_dispatch(node, target.id)
            except DelegationRejected as exc:
                self._release_in_flight()
                target.status = AgentStatus.IDLE
                return {"status": "failed", "error": str(exc),
                        "role": role.value, "agent_id": target.id}

            # 派发瞬间即标忙：异步线程还没跑到 execute() 之前，第二通派活
            # 不能再挑到同一个人（409 语义，不并行抢占）。
            target.status = AgentStatus.BUSY
            task_id = existing_task_id
            if not task_id:
                record = create_record()
                task_id = str(record["task_id"]) if record else ""
                if record:
                    _sync_team_task_to_ledger(record, space_id=space_id)
            if store is not None and task_id:
                store.ensure_member(role.value, agent_id=target.id)
                store.record_message(
                    message_id=f"msg_{uuid.uuid4().hex[:12]}",
                    sender=self._manager_id, receiver=target.id,
                    kind="delegate", summary=task[:200],
                    correlation_id=correlation_id,
                )

            def _thread_main() -> None:
                try:
                    _avatar_collaboration(True, self._manager_id, target.id,
                                          task_id=task_id, step=task[:120])
                    # 图超时须盖住 runner 自己的两次超时尝试 + 收尾余量；
                    # 终态以 outcome_box 为准，图聚合只作编排账。
                    run_with_chain(
                        delegation.chain, orch.run, correlation_id,
                        task_timeout_seconds=timeout * 2 + 30,
                        max_parallel=1,
                    )
                    self._finalize_delegated(
                        task_id=task_id, role=role, target=target, task=task,
                        correlation_id=correlation_id, outcome_box=outcome_box)
                except Exception as exc:  # noqa: BLE001 - 线程异常也要落终态
                    outcome_box.setdefault("status", "failed")
                    outcome_box.setdefault("error", str(exc))
                    try:
                        self._finalize_delegated(
                            task_id=task_id, role=role, target=target, task=task,
                            correlation_id=correlation_id,
                            outcome_box=outcome_box)
                    except Exception:  # noqa: BLE001
                        logger.warning("team finalize after error failed",
                                       exc_info=True)
                    if target.status == AgentStatus.BUSY:
                        target.status = AgentStatus.IDLE
                finally:
                    _avatar_collaboration(False, self._manager_id, target.id,
                                          task_id=task_id)
                    self._release_in_flight()

            try:
                if before_start is not None:
                    before_start()
                threading.Thread(
                    target=_thread_main, name=f"team-delegate-{role.value}",
                    daemon=True,
                ).start()
            except BaseException as exc:  # noqa: BLE001 - 起线程失败不卡忙
                self._release_in_flight()
                if target.status == AgentStatus.BUSY:
                    target.status = AgentStatus.IDLE
                if store is not None and task_id:
                    try:
                        store.fail_task(task_id, f"派活线程启动失败：{exc}")
                    except Exception:  # noqa: BLE001
                        logger.warning("team fail_task on start failure",
                                       exc_info=True)
                return {"status": "failed",
                        "code": "team_thread_start_failed",
                        "retryable": True,
                        "error": f"派活线程启动失败：{exc}",
                        "role": role.value, "agent_id": target.id,
                        "task_id": task_id, "correlation_id": correlation_id}
            return {
                "status": "accepted",
                "task_id": task_id,
                "correlation_id": correlation_id,
                "role": role.value,
                "agent_id": target.id,
                "delegation_id": delegation.delegation_id,
            }
        except BaseException:
            # 线程未真正启动前的任何异常都不漏槽、不卡忙；
            # 已启动路径只会 return accepted，槽由线程 finally 释放。
            self._release_in_flight()
            if target.status == AgentStatus.BUSY:
                target.status = AgentStatus.IDLE
            raise

    def _run_member(
        self, *, target: Agent, role: Role, task: str,
        correlation_id: str, timeout: float,
        outcome_box: Dict[str, Any],
    ) -> str:
        """TeamOrchestrator runner：队员执行（连接失败重试 1 次）。

        成功把 Agent.execute 的 outcome 放进 outcome_box 并返回结果文本；
        失败抛 RuntimeError(原因)，终态落账由 _finalize_delegated 做。
        超时不重试（v49）：join 超时只放弃等待、线程杀不掉仍在跑，
        此刻重试即同一队员并发双跑（副作用双份），且旧代码把 RUNNING
        改写 BUSY 正好绕过 execute 的生命周期门。超时直接记失败，
        队员状态留给在途线程自己收尾（COMPLETED/FAILED），收尾前
        _acquire_member 不会再挑中他。
        """
        store = self._store

        def _record_retry(summary: str) -> None:
            if store is None:
                return
            try:
                store.record_message(
                    message_id=f"msg_{uuid.uuid4().hex[:12]}",
                    sender=self._manager_id, receiver=target.id,
                    kind="tell", summary=summary,
                    correlation_id=correlation_id,
                )
            except Exception:  # noqa: BLE001 - 后台写失败只记日志
                logger.warning("team retry message failed", exc_info=True)

        last_error = ""
        for attempt in (1, 2):
            outcome: Dict[str, Any] = {}

            # 默认参绑定本轮 outcome：超时重试会把 outcome 重新绑定为新
            # dict，闭包若按变量捕获，上一轮晚归线程会把结果写进重试轮
            # 的 dict，污染重试判定。
            def _execute(_outcome: Dict[str, Any] = outcome) -> None:
                try:
                    _outcome.update(target.execute(task))
                except Exception as exc:  # noqa: BLE001 - 执行异常进任务记录
                    _outcome["status"] = "failed"
                    _outcome["error"] = str(exc)

            worker_thread = threading.Thread(target=_execute, daemon=True)
            try:
                worker_thread.start()
            except BaseException as exc:  # noqa: BLE001 - 没跑起来不卡忙
                if target.status == AgentStatus.BUSY:
                    target.status = AgentStatus.IDLE
                last_error = f"队员执行线程启动失败：{exc}"
                break
            worker_thread.join(timeout=timeout)
            if worker_thread.is_alive():
                # 超时不重试（v49）：线程仍在跑，重试 = 同队员双跑；
                # 也不改写 target.status——RUNNING 是在途线程的，
                # 改 BUSY 会绕过 execute 生命周期门、改 FAILED 会让
                # 晚归收尾与新派活竞写。状态由在途线程自己落终态。
                last_error = (
                    f"执行超过 {int(timeout)} 秒，已停止等待"
                    "（后台如仍在跑，结果不再采用）"
                )
                break
            if outcome.get("status") == "completed":
                outcome_box.update(outcome)
                return str(outcome.get("result", ""))
            last_error = str(
                outcome.get("error") or outcome.get("result") or "队员没有完成"
            )
            retryable = any(
                marker in last_error for marker in _RETRYABLE_ERROR_MARKERS
            )
            if attempt == 1 and retryable:
                _record_retry(
                    f"第 1 次执行失败（{last_error[:100]}），重试 1 次")
                continue
            break
        outcome_box.update({"status": "failed", "error": last_error})
        raise RuntimeError(last_error)

    def _finalize_delegated(
        self, *, task_id: str, role: Role, target: Agent, task: str,
        correlation_id: str, outcome_box: Dict[str, Any],
    ) -> None:
        """执行收尾落账：完成/卡住/失败终态、产物落盘、技能草稿漏斗。

        后台线程里的 store 写操作一律走 _safe：网关 teardown 时连接
        可能已关，写失败只记日志，不让守护线程抛错。已叫停（终态守卫
        已标）的任务结果不再采用。
        """
        store = self._store
        if store is None or not task_id:
            return
        if task_id in self._final_tasks:
            return  # 已叫停：结果不再采用。

        def _safe(fn, *args, **kwargs):
            try:
                return fn(*args, **kwargs)
            except Exception:  # noqa: BLE001 - 后台写失败只记日志
                logger.warning("team background store write failed", exc_info=True)
                return None

        def _feed_failure_retrospective(error_text: str) -> None:
            try:
                from src.gateway.skill_draft_review import (
                    on_team_task_failure_retrospective,
                )

                on_team_task_failure_retrospective(
                    task_title=task, error_text=error_text,
                    task_id=task_id, employee_id=target.id, role=role.value,
                )
            except Exception:  # noqa: BLE001 - 复盘不拖垮派活
                pass

        if outcome_box.get("status") != "completed":
            last_error = str(outcome_box.get("error") or "队员没有完成")
            if self._mark_final(task_id):
                # ci-da (CI shard1 race): 草稿漏斗资格在终态落账前
                # 定格。fail_task 一落盘，观察者即可见 failed 并可能
                # 随即打开 AUTO flag；若资格等到 _feed 时才读 env，
                # flag 关闭期间失败的任务会被晚归线程误产草稿
                # (review_source_id 串到上一任务)。终态时 flag 关
                # 则绝不喂漏斗；开则照旧在落账后喂。
                _draft_eligible = False
                try:
                    from src.gateway.skill_draft_auto import auto_enabled
                    from src.gateway.skill_draft_chain import (
                        chain_enabled,
                    )

                    _draft_eligible = auto_enabled() and chain_enabled()
                except Exception:  # noqa: BLE001 - 资格判定失败不产草稿
                    _draft_eligible = False
                _rec = _safe(store.fail_task, task_id, last_error)
                if _rec:
                    _sync_team_task_to_ledger(_rec)
                if _draft_eligible:
                    _feed_failure_retrospective(last_error)
            return

        if not self._mark_final(task_id):
            return
        _safe(
            store.record_message,
            message_id=f"msg_{uuid.uuid4().hex[:12]}",
            sender=target.id, receiver=self._manager_id,
            kind="report",
            summary=str(outcome_box.get("result", ""))[:200],
            correlation_id=correlation_id,
        )
        # P5：产物先落盘为真实文件，再记完成；写失败不谎称已交付。
        artifacts = []
        try:
            artifact = self.write_artifact(
                target.id, task_id, str(outcome_box.get("result", "")))
        except Exception:  # noqa: BLE001 - 产物写失败只记日志
            artifact = None
            logger.warning("team artifact write failed: %s", task_id)
        if isinstance(artifact, dict) and artifact.get("path"):
            artifacts.append(artifact)
        # Agent.execute 不返回用量：标 estimated，不伪装成真实用量。
        tokens = outcome_box.get("tokens_used")
        result_text = str(outcome_box.get("result", ""))
        # 没配模型时队员回来的是未配置提示（不是干完的活）：状态记
        # needs_model（卡住了），绝不能记 done 让人以为活干完了。
        if result_text.strip() in (
            MODEL_NOT_CONFIGURED_MESSAGE.strip(),
            DEMO_MODEL_NOT_CONFIGURED_MESSAGE.strip(),
        ):
            try:
                from src.avatar_state_adapters import notify_dependency_blocked

                notify_dependency_blocked(
                    target.id, reason="没有配置模型，队员没法干活",
                    waiting_on="模型配置", task_id=task_id or None)
            except Exception:  # noqa: BLE001
                pass
            _rec = _safe(
                store.block_task, task_id,
                "没有配置模型，队员没法干活：请到「系统设置 → 模型与 Key」"
                "配置模型后再派",
                result_text=result_text, artifacts=artifacts,
            )
            if _rec:
                _sync_team_task_to_ledger(_rec)
            return
        _rec = _safe(
            store.complete_task, task_id,
            result_text=result_text, artifacts=artifacts,
            tokens_used=int(tokens) if isinstance(tokens, int) else None,
            tokens_estimated=not isinstance(tokens, int),
        )
        if _rec:
            _sync_team_task_to_ledger(_rec)
        # 技能草稿自动产出：任务已落 done 之后才触发，flag 默认关；
        # 入口永不抛异常，失败不影响任务结果。
        try:
            from src.gateway.skill_draft_auto import on_skill_draft_event

            on_skill_draft_event(
                "team_task_completed", task_title=task,
                result_text=result_text, status="completed",
                source_id=task_id, role=role.value,
                submitted_by=target.id, employee_id=target.id,
            )
        except Exception:  # noqa: BLE001 - 自动产出不拖垮派活
            pass
        # 队员这次真干完了 = 模型已配置的真实证据：解除此前「没有配置
        # 模型」留下的 blocked scope，不让吉祥物永久受阻。
        try:
            from src.avatar_state_adapters import (
                get_avatar_engine,
                notify_dependency_resolved,
            )

            for item in get_avatar_engine().snapshot(target.id).blocked_tasks:
                if item.get("waiting_on") == "模型配置":
                    notify_dependency_resolved(
                        target.id, task_id=item.get("task_id"))
        except Exception:  # noqa: BLE001 - 状态面不拖垮派活
            pass

    def approve_task(self, task_id: str, principal: str) -> Dict[str, Any]:
        """Hughes 批了：开始执行。"""
        self._ensure_members()
        result = self._approve_and_run(task_id)
        _audit(
            "team.approve", principal_id=principal,
            outcome="success" if result.get("status") == "accepted" else "deny",
            details={"task_id": task_id, "status": result.get("status"),
                     "error": result.get("error") or ""},
            correlation_id=str(result.get("correlation_id") or task_id),
        )
        return result

    def _approve_and_run(self, task_id: str) -> Dict[str, Any]:
        """待批任务开始执行：队员按角色现找（重启后队员 id 会变）。

        任务不在待批状态时拒绝，不重复执行；委派登记被拒时任务留在
        待批、不执行（fail-closed）。
        """
        store = self._store
        if store is None:
            return {"status": "failed", "error": "no team store attached"}
        try:
            record = store.get_task(task_id)
        except KeyError:
            return {"status": "failed", "error": f"unknown team task {task_id}"}
        if record["status"] != "awaiting_approval":
            return {
                "status": "failed",
                "error": f"任务不在待批状态（现在是 {record['status']}），不能开始执行",
            }
        meta = record.get("meta") or {}
        try:
            role = Role(str(record["role"]))
        except ValueError:
            return {"status": "failed", "error": f"unknown role {record['role']}"}
        target = self._acquire_member(role, reserve=True)
        if target is None:
            return {"status": "failed", "error": f"no available {role.value} agent"}
        from src.common.delegate_value import judged_timeout

        correlation_id = str(record.get("correlation_id") or task_id)
        result = self._start_orchestrated(
            role=role, target=target, task=str(record["title"]),
            correlation_id=correlation_id,
            timeout=(judged_timeout(meta.get("timeout")) or DEFAULT_DELEGATE_TIMEOUT_SECONDS),
            space_id=str(meta.get("space_id") or ""),
            child_space_id=str(meta.get("child_space_id") or "") or None,
            create_record=lambda: None,
            existing_task_id=task_id,
            before_start=lambda: (
                emit_avatar_event_safe(target.id, "approval.granted",
                                       source="team_service.approve_task"),
                _sync_team_task_to_ledger(
                    store.mark_running(task_id),
                    space_id=str(meta.get("space_id") or "")),
            ),
        )
        return result

    def reject_task(self, task_id: str, principal: str, reason: str = "") -> Dict[str, Any]:
        """Hughes 拒了：任务标 rejected，什么都没执行。"""
        self._ensure_members()
        self._mark_final(task_id)
        try:
            record = self._store.reject_task(task_id, reason or "Hughes 拒绝了")
        except KeyError:
            return {"status": "failed", "error": f"unknown team task {task_id}"}
        _sync_team_task_to_ledger(record)
        _audit(
            "team.reject", principal_id=principal, outcome="success",
            details={"task_id": task_id, "role": record["role"],
                     "reason": reason or "Hughes 拒绝了"},
            correlation_id=str(record.get("correlation_id") or task_id),
        )
        return {"status": "rejected", "task_id": task_id, "record": record}

    def cancel_task(self, task_id: str, principal: str, reason: str = "") -> Dict[str, Any]:
        """叫停一条队员任务（记录标已取消；晚归结果不再采用）。"""
        self._ensure_members()
        self._mark_final(task_id)
        try:
            record = self._store.cancel_task(task_id, reason or "Hughes 叫停")
            _sync_team_task_to_ledger(record)
        except KeyError:
            result = {"status": "failed", "error": f"unknown team task {task_id}"}
        else:
            result = {"status": "cancelled", "task_id": task_id, "record": record}
        if result.get("status") == "cancelled":
            _audit(
                "team.cancel", principal_id=principal, outcome="success",
                details={"task_id": task_id, "reason": reason or "Hughes 叫停"},
                correlation_id=task_id,
            )
        return result

    def stop_all(self, principal: str) -> Dict[str, Any]:
        """团队急停（7-3 Step 4）：正在跑的 + 待批的队员任务记录标取消。

        只做 DB 写 + 标志位，不等任何一次模型调用返回——即取消请求
        已发出、晚归结果不采用，但不宣称在途调用已确认停止；耗时
        实测写进返回值与审计（目标 5 秒内）。
        """
        from src.common.stop_value import (
            principal_or_default,
            stop_task_id_or_none,
            task_rows,
        )

        principal = principal_or_default(principal)
        self._ensure_members()
        started = time.monotonic()
        cancelled: List[str] = []
        for status in ("running", "awaiting_approval"):
            for task in task_rows(
                    self._store.list_tasks(status=status, limit=200)):
                task_id = stop_task_id_or_none(task.get("task_id"))
                if task_id is None:
                    continue
                self._mark_final(task_id)
                try:
                    _sync_team_task_to_ledger(
                        self._store.cancel_task(task_id, "急停：全队停下"))
                except KeyError:
                    continue
                cancelled.append(task_id)
        elapsed = time.monotonic() - started
        _audit(
            "team.stop_all", principal_id=principal, outcome="success",
            details={
                "cancelled": cancelled,
                "cancelled_count": len(cancelled),
                "elapsed_seconds": round(elapsed, 3),
            },
            correlation_id="",
        )
        return {
            "cancelled": cancelled,
            "cancelled_count": len(cancelled),
            "elapsed_seconds": round(elapsed, 3),
        }

    # ── 重启恢复 ──

    def recover_unfinished(self, *, only_stale: bool = True) -> Dict[str, Any]:
        """重启恢复：上次中断前还在跑的任务标失败并写清原因；待批的保留。

        队伍本身（5 名队员）由 team_store 的种子保证，重启后还在；
        进行中的审批（workflow_approvals 表）不受影响，仍可点。

        ``only_stale=True``（默认，首次建队时自动调）：只恢复创建时间
        早于本进程启动的任务——本进程内新建的在跑任务绝不能被误伤。
        ``only_stale=False``（POST /v1/team/recover 显式调）：全量恢复。
        """
        interrupted: List[str] = []
        for task in self._store.list_tasks(status="running", limit=200):
            if only_stale and float(task.get("created_at") or 0) >= _PROCESS_STARTED_AT:
                continue
            task_id = str(task["task_id"])
            _sync_team_task_to_ledger(self._store.mark_interrupted(
                task_id, "网关重启前中断，未完成（重启后恢复，队员回空闲）"
            ))
            interrupted.append(task_id)
        awaiting = [
            str(task["task_id"])
            for task in self._store.list_tasks(status="awaiting_approval", limit=200)
        ]
        return {"interrupted": interrupted, "awaiting_approval": awaiting}

    # ── 汇总 ──

    def summarize(
        self,
        task_ids: Optional[Sequence[str]] = None,
        plan_id: str = "",
    ) -> Dict[str, Any]:
        """汇总（验 → 并 → 报）：每条结论带来源，部分失败如实报。

        汇总判定唯一权威 TS 核心（team-summary.ts，IPC
        team.summary）；typed facts（逐阶段状态比较
        outcome/访问与格式错误 outcome/在位布尔）进
        IPC，role/标题/error/成果原文不进、本地按索引
        回填；核心不可用 fail-closed 上抛，绝不本地
        猜汇总结论。
        """
        if task_ids:
            tasks = []
            for task_id in task_ids:
                try:
                    tasks.append(self._store.get_task(str(task_id)))
                except KeyError:
                    continue
        elif plan_id:
            tasks = self._store.list_tasks(limit=200)
            tasks = [t for t in tasks if t.get("plan_id") == plan_id]
        else:
            tasks = self._store.list_tasks(limit=50)
        from src.dual_engine.team_summary import judge_summarize

        return judge_summarize(tasks, plan_id, self._display_name)

    @staticmethod
    def _display_name(role: str) -> str:
        from .team_store import ROLE_DISPLAY_NAMES

        return ROLE_DISPLAY_NAMES.get(role, role)

    # ── 队员工作区与成品（P5）──

    def member_workspace_dir(self, agent_id: str) -> Path:
        """一名队员的工作区目录（只许安全字符，防路径穿越）。"""
        if not _AGENT_ID_RE.match(agent_id or ""):
            raise ValueError(f"队员 id 不合法：{agent_id!r}")
        path = Path(
            resolve_store_path(
                f"agents/{agent_id}/workspace/.keep",
                repo_root() / "data" / "agents" / agent_id / "workspace" / ".keep",
                workspace=True,
            )
        ).parent
        path.mkdir(parents=True, exist_ok=True)
        return path

    def write_artifact(
        self, agent_id: str, task_id: str, result_text: str
    ) -> Dict[str, Any]:
        """队员产物落盘为真实文件（P5），返回产物记录（记进任务 artifacts）。"""
        directory = self.member_workspace_dir(agent_id)
        title = ""
        try:
            title = str(self._store.get_task(task_id).get("title") or "")
        except KeyError:
            title = ""
        filename = f"{task_id}.md"
        path = directory / filename
        header = (
            f"# 队员产物\n\n- 任务：{title or task_id}\n"
            f"- 任务 id：{task_id}\n- 队员：{agent_id}\n"
            f"- 生成时间（UTC）：{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}\n\n---\n\n"
        )
        atomic_write_text(path, header + (result_text or ""))
        return {
            "kind": "file",
            "name": filename,
            "path": str(path),
            "agent_id": agent_id,
        }

    def read_artifact(self, task_id: str, name: str) -> Dict[str, Any]:
        """读一条任务的产物文件（只许在队员工作区里读，防穿越）。"""
        if not name or "/" in name or "\\" in name or name in DOT_SEGMENTS:
            raise ValueError(f"产物文件名不合法：{name!r}")
        task = self._store.get_task(task_id)
        artifacts = task.get("artifacts") or []
        match = next(
            (a for a in artifacts if isinstance(a, dict) and a.get("name") == name),
            None,
        )
        if match is None:
            raise KeyError(f"任务 {task_id} 没有这个产物：{name}")
        agent_id = str(match.get("agent_id") or task.get("agent_id") or "")
        path = self.member_workspace_dir(agent_id) / name
        if not path.is_file():
            raise FileNotFoundError(f"产物文件不在了：{path}")
        return {
            "name": name,
            "agent_id": agent_id,
            "path": str(path),
            "content": read_bounded_text(path),
        }

    # ── 队员换模型（P6）──

    def set_member_model(
        self, role: str, *, model_config_id: str = ""
    ) -> Dict[str, Any]:
        """给一名队员配模型：只认 Hughes 在设置里已保存的模型配置 id。

        空 id = 清掉，队员回到与贾维斯共用默认模型。配置不存在/已禁用
        时 404 语义的 ValueError，不静默换人、不编一个默认模型顶上。
        传 provider/model/base_url 直配是不接受的：队员不直接存 Key，
        Key 只由 Hughes 在设置 → 模型管理里填一次。
        """
        from src.common.delegate_value import judged_role
        from src.common.member_value import (
            MEMBER_MODEL_ID_MAX, member_optional_text)

        role_key = judged_role(role) or ""
        if role_key not in ROLE_BY_NAME or role_key == "manager":
            raise ValueError("没有这个队员角色")
        config_id = member_optional_text(
            model_config_id, MEMBER_MODEL_ID_MAX)
        if config_id is None:
            raise ValueError("模型配置不合法")
        if config_id:
            cfg = self._resolve_model_config(config_id)
            if cfg is None:
                raise ValueError(
                    "模型配置找不到了（不存在或已禁用），"
                    "请在设置 → 模型与 Key 里确认后再配"
                )
            self._store.set_member_model(
                role_key,
                model_config_id=config_id,
                model_provider=cfg.get("provider") or "",
                model_name=cfg.get("model") or cfg.get("name") or "",
                model_base_url=cfg.get("base_url") or "",
            )
        else:
            self._store.set_member_model(role_key)
        return self._store.get_member(role_key)

    def get_member_model(self, role: str) -> Dict[str, Any]:
        from src.common.delegate_value import judged_role

        role_key = judged_role(role) or ""
        if role_key not in ROLE_BY_NAME:
            raise ValueError("没有这个队员角色")
        return self._store.get_member(role_key)

    @staticmethod
    def _resolve_model_config(model_config_id: str) -> Optional[Dict[str, Any]]:
        from .model_config import ModelConfigStore

        try:
            return ModelConfigStore().resolve(model_config_id)
        except Exception:  # noqa: BLE001 - 解析失败按“找不到”处理，不吞错
            logger.warning("member model config resolve failed: %s", model_config_id)
            return None

    def provider_for_member(self, role: str) -> Any:
        """队员执行时解析 provider：配了模型就用配的，没配就共用默认。

        配的模型解析不到（配置被删/禁用/Key 失效）时抛 ValueError，
        任务记失败、聊天如实说，不静默改用默认模型顶上。
        """
        if self._provider_factory is not None:
            return self._provider_factory(role)
        member = self._store.get_member(role)
        config_id = (member.get("model_config_id") or "").strip()
        if not config_id:
            return self._base_provider()
        cfg = self._resolve_model_config(config_id)
        if cfg is None:
            raise ValueError(
                f"队员 {role} 配的模型找不到了（配置 {config_id} 不存在或已禁用），"
                "请在设置 → 模型与 Key 里重新配"
            )
        from .providers import provider_from_config

        return provider_from_config(cfg)


_service: Optional[TeamService] = None
_service_lock = threading.Lock()


def get_team_service(
    provider: Any = None,
    provider_factory: Optional[Callable[[str], Any]] = None,
    store: Any = None,
) -> TeamService:
    global _service
    with _service_lock:
        if _service is None:
            _service = TeamService(
                provider=provider, provider_factory=provider_factory, store=store
            )
        return _service


def reset_team_service() -> None:
    """测试用：丢掉单例（调用方负责 reset_team_store / 换库）。"""
    global _service
    with _service_lock:
        _service = None
