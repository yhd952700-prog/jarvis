"""Bot 试用期 + 逐级放权（第三季 S3-1，规格第五节「Bot 试用期 + 试跑区」）。

定版口径：新 Bot 先低权限 + 件件必审，达标逐级放权；机主可随时手动
转正/打回。本模块是这套机制的唯一实现处，不新建第二套审批流——审批
一律走既有 ``src/ai/approval.py`` 的 :class:`ApprovalWorkflow`（提交 →
待审 → 批准/拒绝 → 审计留痕），放权/驳回/手动变更另经 audit kernel
留痕，并在 Bot 记录自身的 ``probation`` 字段里记 history，可查可回看。

状态机（三态两级放权）
----------------------
- ``probation``（试用期，level 0）：每个动作（工具调用 / 对外动作 /
  任务执行）必须先过审批（件件必审）；高危动作直接不可用（低权限 =
  工具集收窄，高危工具在这一级根本不提交审批、不执行）。
- ``supervised``（观察期，level 1）：普通动作免审直行；只有高危动作
  必须先过审批。
- ``promoted``（正式，level 2）：无试用期闸门（其余既有闸门——预算、
  权限令牌、危险动作确认卡——照旧，不在本模块范围内）。

达标口径（可量化，写死在本模块常量里）
--------------------------------------
``REQUIRED_STREAK = 5``：连续 5 件审批通过且其间无驳回 → 升一级；
任一驳回把当前连续计数清零（``approved_streak = 0``），总量计数不清。
选 5 的理由：试用期要的是"连续稳定"而非"累计量大"，连续口径能把偶发
通过和真稳定区分开；5 件在试跑/日常派活节奏下 1–2 天可达，不会把新
Bot 长期卡在件件必审上，又足够暴露乱批/乱干的模式。两级各 5 件，
全程最少 10 件连续通过才转正式。

Bot 记录落点
------------
试用期记录就是 Bot 记录上的一个 ``probation`` 字段（dict），随 Bot
本体一起持久化，不另建第二张表：

- 员工（``src/ai/employee.py`` 的 ``Employee``）：字段 ``probation``，
  经 ``EmployeeStore`` 序列化进 ``jarvis_employees.json``。
- 工作台 Bot（``src/workbench/store.py`` 的 bots 表）：字段
  ``probation``（TEXT 列存 JSON），经 ``create_bot`` 写入、
  ``set_bot_probation`` 更新。

存量不追溯：老记录没有这个字段（或为 None/空）时一律按
``promoted``（origin="legacy"）解读——升级不改变任何存量 Bot 的
既有权限面貌。

对外接口（常驻泵线合并时接闸门用）
----------------------------------
``probation_state(bot) -> dict``：``bot`` 可以是 ``Employee`` 对象、
Bot 记录 dict（员工序列化 dict 或工作台 bots 行 dict 均可）、试用期
记录 dict 本身，或员工名字符串（按名查默认 ``EmployeeStore``，查
不到按存量 promoted 返回）。返回恒定形状::

    {
      "bot": <key>, "state": "probation"|"supervised"|"promoted",
      "level": 0|1|2, "origin": <来源>,
      "approved_streak": int, "required_streak": 5,
      "total_approved": int, "total_rejected": int,
      "pending_approvals": int, "history": [...],
    }

闸门入口是 :class:`ProbationGate`：``authorize``（判定 + 需要时提交
审批）、``decide``（机主决策的唯一计数入口）、``execute_approved``
（凭已批准的 approval_id 执行一次）、``run_action``（一步到位：
放行才执行函数，否则绝不执行）、``set_state``（机主手动转正/打回）。
派活路径的最小接法见 ``check_dispatch``（``AIStateManager`` 的派活
闸门已按此接入，与预算闸并列）。
"""

from __future__ import annotations

import copy
import logging
import time
from typing import Any, Callable, Dict, Optional

logger = logging.getLogger("jarvis.ai.probation")

# ─── 状态与口径常量 ─────────────────────────────────────────────

STATE_PROBATION = "probation"
STATE_SUPERVISED = "supervised"
STATE_PROMOTED = "promoted"

#: 状态 → 放权级别（0 最严，2 正式）。
LEVELS: Dict[str, int] = {
    STATE_PROBATION: 0,
    STATE_SUPERVISED: 1,
    STATE_PROMOTED: 2,
}

#: 达标口径：连续审批通过件数（每级相同），驳回清零连续计数。
REQUIRED_STREAK = 5

#: 高危动作种类：对外发送/发布、删除、付款、主机命令、凭据相关。
#: 试用期（level 0）这些动作直接不可用；观察期（level 1）必须审批。
HIGH_RISK_KINDS = frozenset(
    {
        "send",
        "send_external",
        "external_send",
        "publish",
        "delete",
        "delete_file",
        "payment",
        "pay",
        "host_command",
        "computer_control",
        "credential",
    }
)

_HIGH_RISK_LEVELS = frozenset({"high", "critical"})

_HISTORY_LIMIT = 100


# ─── 记录构造 / 归一化 ──────────────────────────────────────────


def new_probation_record(origin: str = "created", now: Optional[float] = None) -> Dict[str, Any]:
    """新建 Bot 的试用期记录：进 probation（level 0），计数清零。"""
    ts = float(now if now is not None else time.time())
    return {
        "state": STATE_PROBATION,
        "origin": str(origin or "created"),
        "approved_streak": 0,
        "total_approved": 0,
        "total_rejected": 0,
        "pending": {},
        "history": [
            {"event": "entered_probation", "at": ts, "origin": str(origin or "created")}
        ],
        "created_at": ts,
        "updated_at": ts,
    }


def legacy_probation_record() -> Dict[str, Any]:
    """存量 Bot 的解读：没有试用期记录 = 已正式（不追溯）。"""
    return {
        "state": STATE_PROMOTED,
        "origin": "legacy",
        "approved_streak": 0,
        "total_approved": 0,
        "total_rejected": 0,
        "pending": {},
        "history": [],
        "created_at": None,
        "updated_at": None,
    }


def normalise_probation(raw: Any) -> Dict[str, Any]:
    """把任意来源的 probation 字段归一成完整记录；缺失/损坏 → 存量口径。"""
    if not isinstance(raw, dict) or not raw:
        return legacy_probation_record()
    state = str(raw.get("state") or "")
    if state not in LEVELS:
        return legacy_probation_record()
    record = legacy_probation_record()
    record.update(
        {
            "state": state,
            "origin": str(raw.get("origin") or "created"),
            "approved_streak": int(raw.get("approved_streak") or 0),
            "total_rejected": int(raw.get("total_rejected") or 0),
            "total_approved": int(raw.get("total_approved") or 0),
            "pending": dict(raw.get("pending") or {})
            if isinstance(raw.get("pending"), dict)
            else {},
            "history": list(raw.get("history") or [])
            if isinstance(raw.get("history"), list)
            else [],
            "created_at": raw.get("created_at"),
            "updated_at": raw.get("updated_at"),
        }
    )
    return record


def _record_of(bot: Any) -> Any:
    """从各种 Bot 形态里取出 probation 原始字段（取不到返回 None）。"""
    if bot is None:
        return None
    if isinstance(bot, dict):
        if "probation" in bot:
            return bot.get("probation")
        if str(bot.get("state") or "") in LEVELS and "origin" in bot:
            return bot  # bot 本身就是一条试用期记录
        return None
    return getattr(bot, "probation", None)


def _key_of(bot: Any) -> str:
    if isinstance(bot, str):
        return bot
    if isinstance(bot, dict):
        # 稳定 id 优先于显示名：工作台 Bot 的 name 只是显示名，员工摘要
        # 行的 id 即员工名，员工序列化 dict 则退到 employee_id / name。
        return str(bot.get("id") or bot.get("employee_id") or bot.get("name") or "")
    stable = getattr(bot, "stable_id", None)
    if callable(stable):
        try:
            return str(stable() or "")
        except Exception:  # noqa: BLE001 - 取 key 失败退回名字
            pass
    return str(getattr(bot, "name", "") or getattr(bot, "id", "") or "")


def probation_state(bot: Any) -> Dict[str, Any]:
    """查询一个 Bot 的试用期状态（常驻泵线接闸门的唯一查询面）。

    ``bot`` 可为 ``Employee`` 对象、Bot 记录 dict、试用期记录 dict，
    或员工名字符串（按名查默认 ``EmployeeStore``）。无记录一律按
    存量 ``promoted`` 返回，形状恒定，见模块 docstring。
    """
    record_raw = _record_of(bot)
    key = _key_of(bot)
    if record_raw is None and isinstance(bot, str) and bot:
        # 按名查默认员工库；查不到/读不出按存量处理，绝不臆造试用期。
        try:
            from .employee_store import EmployeeStore

            emp = EmployeeStore().load(bot)
            if emp is not None:
                record_raw = getattr(emp, "probation", None)
        except Exception:  # noqa: BLE001 - 查询面必须稳，失败按存量
            logger.warning("probation_state: store lookup failed for %s", bot, exc_info=True)
            record_raw = None
    record = normalise_probation(record_raw)
    pending = record.get("pending") or {}
    open_pending = sum(
        1
        for item in pending.values()
        if isinstance(item, dict) and item.get("status") == "pending"
    )
    return {
        "bot": key,
        "state": record["state"],
        "level": LEVELS[record["state"]],
        "origin": record["origin"],
        "approved_streak": record["approved_streak"],
        "required_streak": REQUIRED_STREAK,
        "total_approved": record["total_approved"],
        "total_rejected": record["total_rejected"],
        "pending_approvals": open_pending,
        "history": list(record["history"]),
    }


# ─── 动作分级 ───────────────────────────────────────────────────


def classify_action(action: Optional[Dict[str, Any]]) -> str:
    """动作 → ``"high"`` / ``"normal"``。

    判定：``risk`` ∈ {high, critical} 或 ``kind`` ∈ ``HIGH_RISK_KINDS``
    即高危；其余（工具调用、任务执行、只读动作等）为普通。
    """
    if not isinstance(action, dict):
        return "normal"
    risk = str(action.get("risk") or "").strip().lower()
    if risk in _HIGH_RISK_LEVELS:
        return "high"
    kind = str(action.get("kind") or "").strip().lower()
    if kind in HIGH_RISK_KINDS:
        return "high"
    return "normal"


# ─── 审计（best effort：写不进只记日志，不伪造已留痕）────────────


def _audit(action: str, principal: str, outcome: str, details: Dict[str, Any]) -> None:
    try:
        from src.kernels.audit import AuditEventType, AuditScope, get_audit_store

        get_audit_store().log_event(
            event_type=AuditEventType.STATE_CHANGE,
            principal_id=principal or "system",
            scope=AuditScope.L1,
            outcome=outcome,
            details={"action": action, **details},
        )
    except Exception:  # noqa: BLE001 - 审计不可用不阻断机制本身，但不假装成功
        logger.warning("probation audit failed: %s", action, exc_info=True)


def _append_history(record: Dict[str, Any], event: Dict[str, Any]) -> None:
    history = record.setdefault("history", [])
    history.append(event)
    if len(history) > _HISTORY_LIMIT:
        del history[: len(history) - _HISTORY_LIMIT]
    record["updated_at"] = float(event.get("at") or time.time())


# ─── 闸门 ───────────────────────────────────────────────────────


class ProbationGate:
    """试用期闸门：判定、提交审批、计达标数、放权，全在这里。

    ``workflow`` 可注入（测试用）；默认用既有
    ``src.ai.approval.ApprovalWorkflow`` 的进程内单例（见
    :func:`get_default_gate`）——审批的批准/拒绝本身经 audit kernel
    留痕，本闸门的计数与放权再经 history + audit 双留痕。
    """

    def __init__(self, workflow: Any = None) -> None:
        self._workflow = workflow

    @property
    def workflow(self) -> Any:
        if self._workflow is None:
            from .approval import ApprovalWorkflow

            self._workflow = ApprovalWorkflow()
        return self._workflow

    # -- 判定：要不要审、能不能干 --------------------------------

    def authorize(
        self, record: Dict[str, Any], bot_key: str, action: Dict[str, Any]
    ) -> Dict[str, Any]:
        """对一个动作做试用期判定（会就地更新 ``record``，调用方负责落盘）。

        返回 ``{"decision": "allow"|"needs_approval"|"deny", ...}``：
        - ``allow``：可直接执行；
        - ``needs_approval``：已提交既有审批流，带 ``approval_id``，
          批准前绝不执行；
        - ``deny``：试用期低权限下该动作不可用（高危工具收窄），
          不提交审批、不可执行。
        """
        record = normalise_probation(record) if not isinstance(record, dict) else record
        state = str(record.get("state") or STATE_PROMOTED)
        level = LEVELS.get(state, 2)
        risk = classify_action(action)
        if level >= 2:
            return {"decision": "allow", "reason": "promoted", "risk": risk}
        if risk == "high" and level == 0:
            _append_history(
                record,
                {
                    "event": "action_denied_high_risk",
                    "at": time.time(),
                    "action": dict(action or {}),
                },
            )
            _audit(
                "probation.action_denied",
                bot_key,
                "deny",
                {"bot": bot_key, "action": dict(action or {}), "state": state},
            )
            return {
                "decision": "deny",
                "reason": "high_risk_unavailable_on_probation",
                "risk": risk,
            }
        if risk == "high" or level == 0:
            req = self.workflow.submit(
                subject=f"Bot 动作审批：{bot_key}",
                action=str((action or {}).get("summary") or (action or {}).get("kind") or "action"),
                requester=bot_key,
                risk_level="HIGH" if risk == "high" else "MEDIUM",
            )
            pending = record.setdefault("pending", {})
            pending[req.id] = {
                "action": dict(action or {}),
                "status": "pending",
                "created_at": time.time(),
                "consumed": False,
            }
            _append_history(
                record,
                {
                    "event": "approval_requested",
                    "at": time.time(),
                    "approval_id": req.id,
                    "action": dict(action or {}),
                },
            )
            return {
                "decision": "needs_approval",
                "approval_id": req.id,
                "reason": "probation_requires_approval" if level == 0 else "high_risk_requires_approval",
                "risk": risk,
            }
        return {"decision": "allow", "reason": "supervised_normal_action", "risk": risk}

    # -- 决策：机主批/驳的唯一计数入口 ----------------------------

    def decide(
        self,
        record: Dict[str, Any],
        approval_id: str,
        approver: str,
        approved: bool,
        reason: str = "",
        persist: Optional[Callable[[Dict[str, Any]], None]] = None,
    ) -> Dict[str, Any]:
        """机主对一条待审动作做决定：走审批流决策，并计达标数/触发放权。

        返回更新后的 ``probation_state`` 视图 + ``promoted_to``（若本次
        决策触发升级）。未知/已决的 approval_id 返回 ``ok=False``，
        不计数、不改状态（与审批流自身的诚实口径一致）。

        F3：传 ``persist`` 时计数/放权与落盘同成同败——persist 抛错
        则 record 内存态回滚到决定前快照、workflow 决定补偿回滚为
        pending，异常上抛（503 语义由调用方翻译），整件可重试且
        不双计、不丢计数。workflow 落盘失败（ApprovalPersistError）
        同样在计数前上抛，record 不推进。
        """
        snapshot = copy.deepcopy(record)
        try:
            return self._decide_inner(record, approval_id, approver, approved, reason, persist)
        except Exception:
            record.clear()
            record.update(snapshot)
            raise

    def _decide_inner(
        self,
        record: Dict[str, Any],
        approval_id: str,
        approver: str,
        approved: bool,
        reason: str,
        persist: Optional[Callable[[Dict[str, Any]], None]],
    ) -> Dict[str, Any]:
        pending = record.setdefault("pending", {})
        entry = pending.get(approval_id)
        if not isinstance(entry, dict) or entry.get("status") != "pending":
            return {"ok": False, "reason": "unknown_or_decided_approval", "approval_id": approval_id}
        decided = (
            self.workflow.approve(approval_id, approver, reason)
            if approved
            else self.workflow.reject(approval_id, approver, reason)
        )
        if decided is None:
            return {"ok": False, "reason": "approval_workflow_refused", "approval_id": approval_id}
        entry["status"] = "approved" if approved else "rejected"
        entry["decided_by"] = approver
        entry["decided_at"] = time.time()
        promoted_to: Optional[str] = None
        if approved:
            record["total_approved"] = int(record.get("total_approved") or 0) + 1
            record["approved_streak"] = int(record.get("approved_streak") or 0) + 1
            state = str(record.get("state") or STATE_PROMOTED)
            if (
                state in (STATE_PROBATION, STATE_SUPERVISED)
                and record["approved_streak"] >= REQUIRED_STREAK
            ):
                promoted_to = (
                    STATE_SUPERVISED if state == STATE_PROBATION else STATE_PROMOTED
                )
                record["state"] = promoted_to
                record["approved_streak"] = 0
                _append_history(
                    record,
                    {
                        "event": "level_promoted",
                        "at": time.time(),
                        "from": state,
                        "to": promoted_to,
                        "by": "streak",
                        "approver": approver,
                    },
                )
                _audit(
                    "probation.level_promoted",
                    approver,
                    "allow",
                    {"bot": _key_of(record) or "", "from": state, "to": promoted_to},
                )
        else:
            record["total_rejected"] = int(record.get("total_rejected") or 0) + 1
            record["approved_streak"] = 0
        _append_history(
            record,
            {
                "event": "approval_decided",
                "at": time.time(),
                "approval_id": approval_id,
                "approved": bool(approved),
                "approver": approver,
                "reason": str(reason or ""),
            },
        )
        if persist is not None:
            try:
                persist(record)
            except Exception:
                # 承载记录落盘失败：补偿回滚 workflow 决定，计数由
                # 外层快照回滚；异常上抛，决定整体未生效。
                try:
                    self.workflow.rollback_decision(approval_id)
                except Exception:  # noqa: BLE001 - 原异常优先，诚实上抛
                    logger.exception(
                        "probation decide rollback failed: %s", approval_id
                    )
                raise
        view = probation_state({"probation": record})
        view.update({"ok": True, "promoted_to": promoted_to, "approval_id": approval_id})
        return view

    # -- 执行：批准后凭单执行一次 --------------------------------

    def execute_approved(
        self, record: Dict[str, Any], approval_id: str, fn: Callable[[], Any]
    ) -> Dict[str, Any]:
        """凭已批准的 ``approval_id`` 执行 ``fn`` 一次（消费该批准）。

        未批准 / 已消费 / 未知单号一律不执行，返回 ``executed=False``
        与原因——这是"无审批不执行"的落点，任何执行路径都必须过它
        或 ``run_action``，不许绕过。
        """
        pending = record.setdefault("pending", {})
        entry = pending.get(approval_id)
        if not isinstance(entry, dict):
            return {"executed": False, "reason": "unknown_approval"}
        if entry.get("status") != "approved":
            return {"executed": False, "reason": f"approval_{entry.get('status')}"}
        if entry.get("consumed"):
            return {"executed": False, "reason": "approval_already_consumed"}
        if self.workflow.status(approval_id) != "approved":
            return {"executed": False, "reason": "approval_not_approved"}
        entry["consumed"] = True
        entry["consumed_at"] = time.time()
        result = fn()
        return {"executed": True, "result": result, "approval_id": approval_id}

    def run_action(
        self,
        record: Dict[str, Any],
        bot_key: str,
        action: Dict[str, Any],
        fn: Callable[[], Any],
    ) -> Dict[str, Any]:
        """一步到位：判定 → 放行才执行 ``fn``，否则绝不执行。

        返回 ``authorize`` 的判定；放行时多带 ``executed=True`` 与
        ``result``。需要审批时返回 ``approval_id``，机主 ``decide``
        后由调用方凭 ``execute_approved`` 执行。
        """
        verdict = self.authorize(record, bot_key, action)
        if verdict["decision"] != "allow":
            return {**verdict, "executed": False}
        return {**verdict, "executed": True, "result": fn()}

    # -- 机主手动转正 / 打回 --------------------------------------

    def set_state(
        self, record: Dict[str, Any], state: str, by: str, reason: str = ""
    ) -> Dict[str, Any]:
        """机主手动改状态（转正 / 打回试用期）：立即生效，记 history + 审计。

        打回（降到 probation/supervised）同时清零连续计数——重新达标
        必须重新连续通过，不许带着旧计数直接再升。
        """
        if state not in LEVELS:
            raise ValueError(f"未知试用期状态：{state}")
        old = str(record.get("state") or STATE_PROMOTED)
        record["state"] = state
        if LEVELS[state] < LEVELS.get(old, 2):
            record["approved_streak"] = 0
        _append_history(
            record,
            {
                "event": "manual_state_change",
                "at": time.time(),
                "from": old,
                "to": state,
                "by": by,
                "reason": str(reason or ""),
            },
        )
        _audit(
            "probation.manual_state_change",
            by,
            "allow" if state == STATE_PROMOTED else "deny",
            {"from": old, "to": state, "reason": str(reason or "")},
        )
        return probation_state({"probation": record})


_default_gate: Optional[ProbationGate] = None


def get_default_gate() -> ProbationGate:
    """进程内默认闸门（与默认 ApprovalWorkflow 单例绑定）。"""
    global _default_gate
    if _default_gate is None:
        _default_gate = ProbationGate()
    return _default_gate


def check_dispatch(
    record: Any, bot_key: str, approval_id: Optional[str] = None
) -> Dict[str, Any]:
    """派活闸门（任务执行 = 一个动作）：供派活路径与常驻泵调用。

    - promoted / 无记录（存量）：放行；
    - supervised：任务执行属普通动作，放行（高危动作另走 authorize）；
    - probation：件件必审——无凭单不放行，并当场提交一条审批、
      把 ``approval_id`` 回给调用方（机主批准后凭单重试派活）；
      凭已批准且未消费的单号放行一次（消费该单）。

    ``record`` 会被就地更新（提交/消费审批时），返回 ``mutated=True``
    提示调用方落盘。
    """
    normalised = normalise_probation(record)
    state = normalised["state"]
    if state == STATE_PROMOTED:
        return {"allowed": True, "reason": "promoted", "mutated": False}
    if state == STATE_SUPERVISED:
        return {"allowed": True, "reason": "supervised_normal_action", "mutated": False}
    gate = get_default_gate()
    if approval_id:
        pending = normalised.setdefault("pending", {})
        entry = pending.get(approval_id)
        if (
            isinstance(entry, dict)
            and entry.get("status") == "approved"
            and not entry.get("consumed")
            and gate.workflow.status(approval_id) == "approved"
        ):
            entry["consumed"] = True
            entry["consumed_at"] = time.time()
            if isinstance(record, dict):
                record.update(normalised)
            return {"allowed": True, "reason": "approved_dispatch", "mutated": True}
        return {
            "allowed": False,
            "reason": "approval_not_valid",
            "approval_id": approval_id,
            "mutated": False,
        }
    verdict = gate.authorize(normalised, bot_key, {"kind": "task_execute", "risk": "medium"})
    if isinstance(record, dict):
        record.update(normalised)
    return {
        "allowed": False,
        "reason": verdict.get("reason", "probation_requires_approval"),
        "approval_id": verdict.get("approval_id"),
        "mutated": True,
    }
