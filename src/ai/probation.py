"""Bot 试用期 + 逐级放权（第三季 S3-1，规格第五节「Bot 试用期 + 试跑区」）。

定版口径：新 Bot 先低权限 + 件件必审，达标逐级放权；机主可随时手动
转正/打回。本模块是这套机制的适配器，不新建第二套审批流——审批
一律走既有 ``src/ai/approval.py`` 的 :class:`ApprovalWorkflow`（提交 →
待审 → 批准/拒绝 → 审计留痕），放权/驳回/手动变更另经 audit kernel
留痕，并在 Bot 记录自身的 ``probation`` 字段里记 history，可查可回看。

判定唯一权威（双引擎，2026-12-19 Hughes 改裁）：三态两级放权、
达标连续件数、高危动作种类、allow/needs_approval/deny 判定与原因、
计数/放权转移、手动打回清零、存量记录按 promoted 解读、history
截断，全部只在 TS 核心 ``sidecar/src/probation-gate.ts``（Paperclip
approval validator 形态，MIT），经唯一 sidecar IPC ``probation.gate``
调用；本模块旧判定已删，只做事实提取与副作用应用（Bot 记录、
审批流提交/决策、pending 记账、history 事件、审计、落盘）。
核心不可用一律 fail-closed：不放行、不提交/不计数审批、不创建
无试用期记录的 Bot，绝无本地回退判定。进 IPC 的只有判定事实
（状态、计数、动作 kind/risk 枚举、pending 条目状态）；bot key、
动作 summary、审批人、决策原因不进 IPC。

状态机（三态两级放权，判定在 TS 核心）
--------------------------------------
- ``probation``（试用期，level 0）：每个动作必须先过审批（件件
  必审）；高危动作直接不可用（低权限 = 工具集收窄，高危工具在
  这一级根本不提交审批、不执行）。
- ``supervised``（观察期，level 1）：普通动作免审直行；只有高危
  动作必须先过审批。
- ``promoted``（正式，level 2）：无试用期闸门（其余既有闸门——
  预算、权限令牌、危险动作确认卡——照旧，不在本模块范围内）。

达标口径（连续审批通过、驳回清零连续计数）与所需连续件数都在
TS 核心；``required_streak()`` 向核心查询，不在本模块复制常量。

Bot 记录落点
------------
试用期记录就是 Bot 记录上的一个 ``probation`` 字段（dict），随 Bot
本体一起持久化，不另建第二张表（单一账本）：

- 员工（``src/ai/employee.py`` 的 ``Employee``）：字段 ``probation``，
  经 ``EmployeeStore`` 序列化进 ``jarvis_employees.json``。
- 工作台 Bot（``src/workbench/store.py`` 的 bots 表）：字段
  ``probation``（TEXT 列存 JSON），经 ``create_bot`` 写入、
  ``set_bot_probation`` 更新。

存量不追溯：老记录没有这个字段（或为 None/空/损坏）时一律按
``promoted``（origin="legacy"）解读——升级不改变任何存量 Bot 的
既有权限面貌（解读判定在 TS 核心）。

对外接口（常驻泵线合并时接闸门用）
----------------------------------
``probation_state(bot) -> dict``：``bot`` 可以是 ``Employee`` 对象、
Bot 记录 dict（员工序列化 dict 或工作台 bots 行 dict 均可）、试用期
记录 dict 本身，或员工名字符串（按名查默认 ``EmployeeStore``，查
不到按存量 promoted 返回）。返回恒定形状::

    {
      "bot": <key>, "state": "probation"|"supervised"|"promoted",
      "level": 0|1|2, "origin": <来源>,
      "approved_streak": int, "required_streak": int,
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
from src.common.probation_value import (
    MAX_PENDING_ENTRIES,
    MAX_STREAK,
    action_or_none,
    action_risk_facts,
    probation_verdict_or_none,
    approver_or_none,
    bot_key_or_none,
    clean_history,
    clean_pending,
    clean_record_in_place,
    counter_fact,
    counter_or_zero,
    origin_or_none,
    pending_status_or_none,
    reason_or_none,
    record_containers_ok,
    slip_id_or_none,
    state_or_none,
    timestamp_or_none,
)
from src.common.state_audit import state_change_audit

import copy
import logging
import math
import time
from typing import Any, Callable, Dict, Optional

logger = logging.getLogger("jarvis.ai.probation")


# ─── TS 判定核心调用（唯一权威，fail-closed）────────────────────


def _client() -> Any:
    from src.dual_engine.probation_gate import default_client

    return default_client()


def _json_fact(value: Any) -> Any:
    """把判定事实压成 JSON 可 crossing 的形态（结构提取，非判定）。

    Exact types only (probation-check-c): subclass hooks never run
    and container contents (secret-shaped or not) never cross IPC --
    a container fact travels as a type marker, preserving truthiness
    and enum inequality.  Oversize text is truncated to a bounded
    non-enum marker shape (still truthy, never an enum token).
    """
    if value is None or type(value) is bool:
        return value
    if type(value) is str:
        return value if len(value) <= 4096 else value[:4096] + "\x00oversize"
    if type(value) is int:
        return value if abs(value) <= 10 ** 18 else str(value)
    if type(value) is float:
        return value if math.isfinite(value) else str(value)
    if type(value) in (list, tuple):
        return [_json_fact(item) for item in list(value)[:10000]]
    return {"__unserializable__": type(value).__name__}


def _judge(method: str, params: Dict[str, Any]) -> Dict[str, Any]:
    """调用 TS 核心；拒绝按旧 Python 异常形态翻译，传输失败上抛。"""
    from src.dual_engine.probation_gate import (
        GLOBAL_SPACE,
        ProbationGateRefusalError,
    )

    try:
        verdict = _client().call(method, GLOBAL_SPACE, params)
        judged = probation_verdict_or_none(method, params, verdict)
        if judged is None:
            # Tampered/buggy verdict: fail closed before any caller
            # applies it (no allow, no execute, no promotion, no
            # workflow decision lands on a garbage verdict).
            from src.dual_engine.probation_gate import (
                ProbationGateContractError,
            )

            raise ProbationGateContractError(
                "probation verdict shape refused")
        return judged
    except ProbationGateRefusalError as exc:
        if exc.reason in ("counter_value", "timestamp_value"):
            raise ValueError(str(exc)) from exc
        if exc.reason in ("counter_type", "timestamp_type"):
            raise TypeError(str(exc)) from exc
        if exc.reason == "history_type":
            raise AttributeError(str(exc)) from exc
        raise


def required_streak() -> int:
    """达标所需连续通过件数（TS 核心唯一权威，不复制常量）。"""
    return int(_judge("required_streak", {})["required_streak"])


# ─── 记录构造 / 归一化（判定在 TS，pending/history 本体留本地）──


def new_probation_record(origin: str = "created", now: Optional[float] = None) -> Dict[str, Any]:
    """新建 Bot 的试用期记录：进 probation（level 0），计数清零。"""
    judged_origin = origin_or_none(origin)
    ts = timestamp_or_none(now if now is not None else time.time())
    if judged_origin is None or ts is None:
        raise ValueError("invalid probation record shape")
    verdict = _judge(
        "new_record", {"origin": judged_origin, "now": ts}
    )
    return dict(verdict["record"])


def legacy_probation_record() -> Dict[str, Any]:
    """存量 Bot 的解读：没有试用期记录 = 已正式（不追溯）。"""
    return dict(_judge("legacy_record", {})["record"])


def _normalize_facts(raw: Any) -> Dict[str, Any]:
    """从原始 probation 字段提取判定事实（结构提取，非判定）。"""
    if type(raw) is not dict or not raw:
        return {"present": False}
    pending = raw.get("pending")
    history = raw.get("history")
    return {
        "present": True,
        # Judged facts (probation-check-e): a shadow state spelling
        # is that state, secret origin/timestamps and tampered
        # counters never cross or fabricate.  A garbage state
        # still reads legacy in the TS core, as before.
        "state": state_or_none(raw.get("state")),
        "origin": origin_or_none(raw.get("origin")),
        "approved_streak": counter_fact(
            raw.get("approved_streak"), MAX_STREAK),
        "total_approved": counter_fact(raw.get("total_approved")),
        "total_rejected": counter_fact(raw.get("total_rejected")),
        "pending_is_dict": type(pending) is dict,
        "history_is_list": type(history) is list,
        "created_at": timestamp_or_none(raw.get("created_at")),
        "updated_at": timestamp_or_none(raw.get("updated_at")),
    }


def _assemble_record(verdict: Dict[str, Any], raw: Any,
                     keep_id: Optional[str] = None) -> Dict[str, Any]:
    """按 TS 归一判定组装记录；pending/history 本地判定清洗有界
    (probation-check-e)，时间戳判定后保留。"""
    raw_dict = raw if type(raw) is dict else {}
    return {
        "state": verdict["state"],
        "origin": verdict["origin"],
        "approved_streak": verdict["approved_streak"],
        "total_approved": verdict["total_approved"],
        "total_rejected": verdict["total_rejected"],
        "pending": clean_pending(raw_dict.get("pending"), keep_id)
        if verdict.get("pending_keep")
        else {},
        "history": clean_history(raw_dict.get("history"))
        if verdict.get("history_keep")
        else [],
        "created_at": timestamp_or_none(raw_dict.get("created_at"))
        if not verdict.get("legacy")
        else None,
        "updated_at": timestamp_or_none(raw_dict.get("updated_at"))
        if not verdict.get("legacy")
        else None,
    }


def normalise_probation(raw: Any) -> Dict[str, Any]:
    """把任意来源的 probation 字段归一成完整记录；缺失/损坏 → 存量口径。"""
    verdict = _judge("normalize", _normalize_facts(raw))
    return _assemble_record(verdict, raw)


def _record_of(bot: Any) -> Any:
    """从各种 Bot 形态里取出 probation 原始字段（取不到返回 None）。"""
    if bot is None:
        return None
    if type(bot) is dict:
        if "probation" in bot:
            return bot.get("probation")
        # bot 本身就是一条试用期记录的识别是结构提取：带 state 与
        # origin 两键即按记录送核心归一（state 是否合法由核心判）。
        if "state" in bot and "origin" in bot:
            return bot
        return None
    return getattr(bot, "probation", None)


def _key_of(bot: Any) -> str:
    """Display key only; container/evil shapes never str()-ify."""
    def _text(value: Any) -> str:
        if type(value) is str:
            return value[:256]
        if type(value) is int:
            return str(value)
        return ""

    # Display key is judged as a principal (probation-check-e):
    # a secret/garbage id never echoes into the state view.
    if type(bot) is str:
        return bot_key_or_none(bot) or ""
    if type(bot) is dict:
        # 稳定 id 优先于显示名：工作台 Bot 的 name 只是显示名，员工摘要
        # 行的 id 即员工名，员工序列化 dict 则退到 employee_id / name。
        for candidate in (bot.get("id"), bot.get("employee_id"),
                          bot.get("name")):
            judged = bot_key_or_none(candidate)
            if judged:
                return judged
        return ""
    stable = getattr(bot, "stable_id", None)
    if callable(stable):
        try:
            judged = bot_key_or_none(stable())
            if judged:
                return judged
        except Exception:  # noqa: BLE001 - 取 key 失败退回名字
            pass
    return (bot_key_or_none(getattr(bot, "name", None))
            or bot_key_or_none(getattr(bot, "id", None)) or "")


def probation_state(bot: Any) -> Dict[str, Any]:
    """查询一个 Bot 的试用期状态（常驻泵线接闸门的唯一查询面）。

    ``bot`` 可为 ``Employee`` 对象、Bot 记录 dict、试用期记录 dict，
    或员工名字符串（按名查默认 ``EmployeeStore``）。无记录一律按
    存量 ``promoted`` 返回，形状恒定，见模块 docstring。
    """
    record_raw = _record_of(bot)
    key = _key_of(bot)
    if record_raw is None and type(bot) is str and bot:
        # 按名查默认员工库；查不到/读不出按存量处理，绝不臆造试用期。
        try:
            from .employee_store import EmployeeStore

            emp = EmployeeStore().load(bot)
            if emp is not None:
                record_raw = getattr(emp, "probation", None)
        except Exception:  # noqa: BLE001 - 查询面必须稳，失败按存量
            logger.warning("probation_state: store lookup failed for %s", bot, exc_info=True)
            record_raw = None
    facts = _normalize_facts(record_raw)
    pending = record_raw.get("pending") if type(record_raw) is dict else None
    # Bounded judged statuses only (probation-check-e): tampered
    # bulk never crosses IPC whole.
    facts["pending_statuses"] = [
        pending_status_or_none(entry.get("status"))
        if type(entry) is dict else None
        for entry in list(pending.values())[:MAX_PENDING_ENTRIES]
    ] if type(pending) is dict else []
    verdict = _judge("state_view", facts)
    record = _assemble_record(verdict, record_raw)
    return {
        "bot": key,
        "state": verdict["state"],
        "level": verdict["level"],
        "origin": verdict["origin"],
        "approved_streak": verdict["approved_streak"],
        "required_streak": verdict["required_streak"],
        "total_approved": verdict["total_approved"],
        "total_rejected": verdict["total_rejected"],
        "pending_approvals": verdict["pending_approvals"],
        "history": list(record["history"]),
    }


# ─── 动作分级 ───────────────────────────────────────────────────


def classify_action(action: Optional[Dict[str, Any]]) -> str:
    """动作 → ``"high"`` / ``"normal"``（判定在 TS 核心）。"""
    facts = action_risk_facts(action)
    verdict = _judge(
        "classify",
        {
            "action_is_dict": type(action) is dict,
            "kind": facts["kind"],
            "risk": facts["risk"],
        },
    )
    return str(verdict["risk"])


# ─── 审计（best effort：写不进只记日志，不伪造已留痕）────────────


def _audit(action: str, principal: str, outcome: str, details: Dict[str, Any]) -> None:
    state_change_audit(action, principal, outcome, details,
                       fallback_principal="system",
                       log_label="probation audit failed", logger=logger)


def _history_facts(record: Dict[str, Any]) -> Dict[str, Any]:
    history = record.get("history", [])
    return {
        "history_length": len(history) if type(history) is list else -1,
        "history_type": type(history).__name__,
    }


def _append_history(
    record: Dict[str, Any], event: Dict[str, Any], drop: int = 0
) -> None:
    """追加 history 事件；截断条数由 TS 核心判定（drop），本地只应用。"""
    history = record.setdefault("history", [])
    history.append(event)
    if drop:
        del history[:drop]
    if len(history) > 100:
        del history[:len(history) - 100]
    record["updated_at"] = float(event.get("at") or time.time())


# ─── 闸门 ───────────────────────────────────────────────────────


class ProbationGate:
    """试用期闸门：判定（TS 核心）、提交审批、计达标数、放权。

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

    def _submit_approval(
        self,
        record: Dict[str, Any],
        bot_key: str,
        action: Dict[str, Any],
        verdict: Dict[str, Any],
    ) -> Dict[str, Any]:
        """按 TS needs_approval 判定提交既有审批流并记 pending/history。"""
        req = self.workflow.submit(
            subject=f"Bot 动作审批：{bot_key}",
            action=str((action or {}).get("summary") or (action or {}).get("kind") or "action"),
            requester=bot_key,
            risk_level=str(verdict["risk_level"]),
        )
        slip = slip_id_or_none(getattr(req, "id", None))
        if slip is None:
            raise ValueError("invalid approval slip shape")
        pending = record.setdefault("pending", {})
        pending[slip] = {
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
                "approval_id": slip,
                "action": dict(action or {}),
            },
            drop=int(verdict.get("history_drop") or 0),
        )
        return {
            "decision": "needs_approval",
            "approval_id": slip,
            "reason": verdict["reason"],
            "risk": verdict["risk"],
        }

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
        核心不可用时抛错（fail-closed），不提交审批、不放行。
        """
        record = normalise_probation(record) if type(record) is not dict else record
        clean_bot = bot_key_or_none(bot_key)
        clean_action = action_or_none(action)
        if clean_bot is None or clean_action is None \
                or not clean_record_in_place(record):
            return {"decision": "deny", "reason": "invalid_probation_shape", "risk": "normal"}
        bot_key, action = clean_bot, clean_action
        verdict = _judge(
            "authorize",
            {
                "state": _json_fact(record.get("state")),
                "action_is_dict": type(action) is dict,
                "kind": _json_fact(action.get("kind"))
                if type(action) is dict
                else None,
                "risk": _json_fact(action.get("risk"))
                if type(action) is dict
                else None,
                **_history_facts(record),
            },
        )
        if verdict["decision"] == "deny":
            _append_history(
                record,
                {
                    "event": "action_denied_high_risk",
                    "at": time.time(),
                    "action": dict(action or {}),
                },
                drop=int(verdict.get("history_drop") or 0),
            )
            _audit(
                "probation.action_denied",
                bot_key,
                "deny",
                {
                    "bot": bot_key,
                    "action": dict(action or {}),
                    "state": str(record.get("state") or "promoted"),
                },
            )
            return {
                "decision": "deny",
                "reason": verdict["reason"],
                "risk": verdict["risk"],
            }
        if verdict["decision"] == "needs_approval":
            return self._submit_approval(record, bot_key, action, verdict)
        return {
            "decision": "allow",
            "reason": verdict["reason"],
            "risk": verdict["risk"],
        }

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
        同样在计数前上抛，record 不推进。TS 判定在 workflow 决策
        之前完成：核心不可用时不决审批、不计数（fail-closed）。
        """
        if type(record) is not dict:
            return {"ok": False, "reason": "invalid_decision_shape",
                    "approval_id": slip_id_or_none(approval_id)}
        clean_record_in_place(record)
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
        judged_id = slip_id_or_none(approval_id)
        judged_approver = approver_or_none(approver)
        judged_reason = reason_or_none(reason)
        if (
            type(approved) is not bool
            or judged_id is None
            or judged_approver is None
            or judged_reason is None
            or state_or_none(record.get("state")) is None
            or not record_containers_ok(record)
        ):
            return {"ok": False, "reason": "invalid_decision_shape",
                    "approval_id": judged_id}
        approval_id, approver, reason = judged_id, judged_approver, judged_reason
        pending = record.setdefault("pending", {})
        entry = pending.get(approval_id)
        if type(entry) is not dict or entry.get("status") != "pending":
            return {"ok": False, "reason": "unknown_or_decided_approval", "approval_id": approval_id}
        verdict = _judge(
            "decide",
            {
                "state": _json_fact(record.get("state")),
                "approved_streak": _json_fact(record.get("approved_streak")),
                "total_approved": _json_fact(record.get("total_approved")),
                "total_rejected": _json_fact(record.get("total_rejected")),
                "approved": bool(approved),
                **_history_facts(record),
            },
        )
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
        promoted_to = verdict.get("promoted_to")
        drops = list(verdict.get("history_drops") or [])
        record["approved_streak"] = verdict["approved_streak"]
        record["total_approved"] = verdict["total_approved"]
        record["total_rejected"] = verdict["total_rejected"]
        if promoted_to is not None:
            record["state"] = promoted_to
            _append_history(
                record,
                {
                    "event": "level_promoted",
                    "at": time.time(),
                    "from": verdict["from_state"],
                    "to": promoted_to,
                    "by": "streak",
                    "approver": approver,
                },
                drop=int(drops.pop(0)) if drops else 0,
            )
            _audit(
                "probation.level_promoted",
                approver,
                "allow",
                {"bot": _key_of(record) or "", "from": verdict["from_state"], "to": promoted_to},
            )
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
            drop=int(drops.pop(0)) if drops else 0,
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
        或 ``run_action``，不许绕过。核心不可用时抛错、不执行。
        """
        judged_id = slip_id_or_none(approval_id)
        if judged_id is None or not callable(fn) \
                or not clean_record_in_place(record) \
                or state_or_none(record.get("state")) is None:
            return {"executed": False, "reason": "invalid_probation_shape"}
        approval_id = judged_id
        pending = record.setdefault("pending", {})
        entry = pending.get(approval_id)
        entry_is_dict = type(entry) is dict
        # workflow 状态事实只在条目形态可能放行时取（旧短路顺序）；
        # 是否放行由 TS 核心判定。
        workflow_status = None
        if (
            entry_is_dict
            and entry.get("status") == "approved"
            and not entry.get("consumed")
        ):
            workflow_status = self.workflow.status(approval_id)
        verdict = _judge(
            "execute",
            {
                "entry_is_dict": entry_is_dict,
                "entry_status": _json_fact(entry.get("status"))
                if entry_is_dict
                else None,
                "entry_consumed": _json_fact(entry.get("consumed"))
                if entry_is_dict
                else None,
                "workflow_status": _json_fact(workflow_status),
            },
        )
        if not verdict["allowed"]:
            return {"executed": False, "reason": verdict["reason"]}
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
        if not callable(fn):
            return {"decision": "deny",
                    "reason": "invalid_probation_shape",
                    "risk": "normal", "executed": False}
        verdict = self.authorize(record, bot_key, action)
        if verdict["decision"] != "allow":
            return {**verdict, "executed": False}
        return {**verdict, "executed": True, "result": fn()}

    # -- 机主手动转正 / 打回 --------------------------------------

    def set_state(
        self, record: Dict[str, Any], state: str, by: str, reason: str = ""
    ) -> Dict[str, Any]:
        """机主手动改状态（转正 / 打回试用期）：立即生效，记 history + 审计。

        打回（降级）同时清零连续计数——重新达标必须重新连续通过，
        不许带着旧计数直接再升（清零判定在 TS 核心）。核心不可用
        时抛错、状态不变（fail-closed）。
        """
        if isinstance(state, (list, dict, set)):
            raise TypeError(f"unhashable type: '{type(state).__name__}'")
        judged_state = state_or_none(state)
        if judged_state is None:
            raise ValueError("未知试用期状态")
        state = judged_state
        judged_by = approver_or_none(by)
        judged_reason = reason_or_none(reason)
        if judged_by is None or judged_reason is None \
                or not clean_record_in_place(record):
            raise ValueError("invalid probation shape")
        by, reason = judged_by, judged_reason
        from src.dual_engine.probation_gate import ProbationGateRefusalError

        try:
            verdict = _judge(
                "set_state",
                {
                    "state": _json_fact(record.get("state")),
                    "approved_streak": _json_fact(record.get("approved_streak")),
                    "target": _json_fact(state),
                    **_history_facts(record),
                },
            )
        except ProbationGateRefusalError as exc:
            if exc.reason == "unknown_state":
                raise ValueError("未知试用期状态") from exc
            raise
        old = verdict["old_state"]
        record["state"] = verdict["state"]
        record["approved_streak"] = counter_or_zero(
            verdict["approved_streak"], MAX_STREAK)
        _append_history(
            record,
            {
                "event": "manual_state_change",
                "at": time.time(),
                "from": old,
                "to": verdict["state"],
                "by": by,
                "reason": str(reason or ""),
            },
            drop=int(verdict.get("history_drop") or 0),
        )
        _audit(
            "probation.manual_state_change",
            by,
            str(verdict["audit_outcome"]),
            {"from": old, "to": verdict["state"], "reason": str(reason or "")},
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
    提示调用方落盘。判定在 TS 核心；核心不可用时抛错、不派活
    （fail-closed）。
    """
    facts = _normalize_facts(record)
    raw_pending = record.get("pending") if type(record) is dict else None
    judged_id = slip_id_or_none(approval_id)
    entry = (
        clean_pending(raw_pending, judged_id).get(judged_id)
        if type(raw_pending) is dict and judged_id
        else None
    )
    entry_is_dict = type(entry) is dict
    workflow_status = None
    if (
        judged_id
        and entry_is_dict
        and entry.get("status") == "approved"
        and not entry.get("consumed")
    ):
        workflow_status = get_default_gate().workflow.status(judged_id)
    history = record.get("history", []) if type(record) is dict else []
    verdict = _judge(
        "dispatch",
        {
            **facts,
            "has_approval_id": bool(approval_id),
            "entry_is_dict": entry_is_dict,
            "entry_status": _json_fact(entry.get("status"))
            if entry_is_dict
            else None,
            "entry_consumed": _json_fact(entry.get("consumed"))
            if entry_is_dict
            else None,
            "workflow_status": _json_fact(workflow_status),
            "history_length": len(history) if type(history) is list else -1,
            "history_type": type(history).__name__,
        },
    )
    if verdict["action"] == "none":
        return {"allowed": True, "reason": verdict["reason"], "mutated": False}
    if verdict["action"] == "invalid":
        return {
            "allowed": False,
            "reason": verdict["reason"],
            "approval_id": judged_id,
            "mutated": False,
        }
    normalised = _assemble_record(verdict, record, keep_id=judged_id)
    if verdict["action"] == "consume":
        pending = normalised.setdefault("pending", {})
        consumed_entry = pending.get(judged_id)
        consumed_entry["consumed"] = True
        consumed_entry["consumed_at"] = time.time()
        if type(record) is dict:
            record.update(normalised)
        return {"allowed": True, "reason": verdict["reason"], "mutated": True}
    # submit：按 TS 判定提交审批（与 authorize 同一提交路径）。
    clean_bot = bot_key_or_none(bot_key)
    if clean_bot is None:
        return {"allowed": False, "reason": "invalid_probation_shape", "mutated": False}
    bot_key = clean_bot
    gate = get_default_gate()
    submitted = gate._submit_approval(
        normalised,
        bot_key,
        {"kind": "task_execute", "risk": "medium"},
        verdict,
    )
    if type(record) is dict:
        record.update(normalised)
    return {
        "allowed": False,
        "reason": submitted.get("reason", verdict["reason"]),
        "approval_id": submitted.get("approval_id"),
        "mutated": True,
    }
