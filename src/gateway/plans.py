"""分步计划审批视图（任务 3）。

派活前贾维斯先出分步计划，Hughes 能改、能批、能叫停。状态机：

    draft → pending_approval → approved → running → completed / failed
                 │                 │           │
                 │                 └─ cancelled（叫停）
                 ├─ rejected（驳回，可改后重送）
                 └─ amended → pending_approval（改完必须重批，不许直接执行）

计划本身一张表（workflow_plans）；计划的“审批”复用 workflow_approvals
（kind='plan'、ref_id=plan_id），不另起第二套审批。审批中心点通过/拒绝
与计划页点通过/拒绝走同一个 store.decide_approval，状态双向同步。
执行中某步失败两次，计划停下（failed），问 Hughes。
叫停 = 不再开始新步骤，正在跑的跑到安全点再停；叫停报告与审计记录
用同一个 plan_id 对上。已对外发出的消息、已花掉的钱回滚不了，
如实写进叫停报告；已创建文件的回滚要再走危险动作卡片确认，不擅自删。
"""

from __future__ import annotations

import logging
import time
from typing import Any, Callable, Dict, List, Optional

from fastapi import APIRouter, Body, Depends, HTTPException, Query
from pydantic import BaseModel, Field, field_validator

from src.common.filter_value import enum_filter
from src.common.planner_value import (
    MAX_COMMENT, MAX_GOAL, MAX_LABEL, MAX_NOTE, MAX_STEP_NOTE,
    MAX_TITLE, MAX_WHAT, approval_view_or_none,
    audit_event_view_or_none, bot_ref_or_none, emit_facts_or_none,
    flag_or_none, optional_step_text_or_none, plan_body_text_or_none,
    plan_optional_body_or_none, plan_row_view,
    plan_title_text_or_none, plan_version_or_default,
    step_text_or_none, store_error_view, targets_or_none)
from src.common.step_value import plan_steps_out
from src.common.query_value import query_offset
from src.workflow.engine import get_workflow_runtime
from src.workflow.store import StoreError, get_workflow_store
from .approvals import (
    _owners_for,
    require_root_principal,
)
from src.kernels.audit.state_change import make_state_auditor

logger = logging.getLogger(__name__)

PLAN_ROLES = ("captain", "researcher", "organizer", "reminder", "coder")
PLAN_STATUSES = (
    "draft",
    "pending_approval",
    "approved",
    "rejected",
    "amended",
    "running",
    "completed",
    "failed",
    "cancelled",
)
STEP_STATUSES = ("pending", "running", "done", "failed", "skipped", "cancelled")
STEP_RISKS = ("low", "medium", "high")


def _judged_title(value):
    text = plan_title_text_or_none(value)
    if text is None:
        raise ValueError("title shape invalid")
    return text


def _judged_goal(value):
    text = plan_body_text_or_none(value, MAX_GOAL)
    if text is None:
        raise ValueError("goal shape invalid")
    return text


def _judged_optional(value, judge):
    if value is None:
        return None
    text = judge(value)
    if text is None:
        raise ValueError("text shape invalid")
    return text


def _judged_bot_ref(value):
    text = bot_ref_or_none(value)
    if text is None:
        raise ValueError("bot_id shape invalid")
    return text


def _judged_body(cap):
    def judge(value):
        text = plan_optional_body_or_none(value, cap)
        if text is None:
            raise ValueError("text shape invalid")
        return text
    return judge


# 请求模型放模块级：FastAPI 要在模块全局解析到它们（放 build_router 里会
# 被当成 query 参数）。
class PlanCreateRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    goal: str = Field(min_length=1, max_length=2000)
    steps: List[Dict[str, Any]] = Field(min_length=1, max_length=50)
    # mascot-live 写入方：整份计划派给某员工时写员工编号/名字，
    # 后端确证成员工 ID 后填入未写 bot_id 的步骤；确证不了 422
    # 明示，不静默丢弃、不拿角色猜员工。可空=未派给具体员工。
    bot_id: str = Field(default="", max_length=200)

    @field_validator("title")
    @classmethod
    def _title_judged(cls, value):
        return _judged_title(value)

    @field_validator("goal")
    @classmethod
    def _goal_judged(cls, value):
        return _judged_goal(value)

    @field_validator("bot_id")
    @classmethod
    def _bot_ref_judged(cls, value):
        return _judged_bot_ref(value)


class PlanAmendRequest(BaseModel):
    title: Optional[str] = Field(default=None, max_length=200)
    goal: Optional[str] = Field(default=None, max_length=2000)
    steps: Optional[List[Dict[str, Any]]] = Field(default=None, max_length=50)
    # 同 PlanCreateRequest.bot_id：改计划时（重）派给某员工。
    bot_id: Optional[str] = Field(default=None, max_length=200)

    @field_validator("title")
    @classmethod
    def _title_judged(cls, value):
        return _judged_optional(value, _judged_title)

    @field_validator("goal")
    @classmethod
    def _goal_judged(cls, value):
        return _judged_optional(value, _judged_goal)

    @field_validator("bot_id")
    @classmethod
    def _bot_ref_judged(cls, value):
        return _judged_optional(value, _judged_bot_ref)


class PlanDecisionRequest(BaseModel):
    """批/驳计划请求：comment 进审批记录与审计，可空（无批注直接批）。"""

    comment: str = Field(default="", max_length=1000)

    @field_validator("comment")
    @classmethod
    def _comment_judged(cls, value):
        return _judged_body(MAX_COMMENT)(value)


class PlanCancelRequest(BaseModel):
    """叫停计划请求：reason 进叫停报告与审计，可空（空时用默认叫停语）。"""

    reason: str = Field(default="", max_length=1000)

    @field_validator("reason")
    @classmethod
    def _reason_judged(cls, value):
        return _judged_body(MAX_COMMENT)(value)


class StepStatusRequest(BaseModel):
    status: str = Field(min_length=1, max_length=20)
    note: str = Field(default="", max_length=2000)

    @field_validator("status")
    @classmethod
    def _status_judged(cls, value):
        return _judged_title(value)

    @field_validator("note")
    @classmethod
    def _note_judged(cls, value):
        return _judged_body(MAX_STEP_NOTE)(value)


def _step_task_id(plan_id: str, step_n: int) -> str:
    return f"plan:{plan_id}:step:{step_n}"


def _emit_step_blocked(plan: Dict[str, Any], step: Dict[str, Any]) -> None:
    """计划步骤 blocked -> 员工受阻事件（吉祥物 13 状态）。

    归属确证口径（2026-12-16 mascot13b 实查）：计划数据里只有
    assignee 固定角色（captain/researcher/organizer/reminder/coder，
    无 role->bot 映射，员工由 Hughes 自建、无预设员工）、created_by
    （owner principal / routine: / email_rule:）与 owner_account_id，
    都不能确证步骤归哪个员工。只有步骤自带 bot_id（派活方真派给某
    员工时写入）才发 dependency.blocked；无 bot_id 保持不发，
    绝不拿角色/创建者猜员工。解除走 _emit_step_resolved 同 task_id。
    """
    facts = emit_facts_or_none(plan, step)
    if facts is None:
        return
    try:
        from src.avatar_state_adapters import notify_dependency_blocked

        notify_dependency_blocked(
            facts["bot_id"],
            reason=facts["note"] or f"计划「{facts['plan_title']}」第 "
            f"{facts['n']} 步「{facts['step_title']}」受阻",
            # 步骤 blocked 的状态机语义就是等 Hughes 回话后继续/跳过。
            # 与 a2b 缺材料的 waiting_on="Hughes" 区分：前端「材料已
            # 补齐」按钮只认后者，计划步骤不冒充缺材料。
            waiting_on="Hughes 回话",
            task_id=_step_task_id(facts["plan_id"], facts["n"]),
        )
    except Exception:  # noqa: BLE001 - 状态事件失败不拖垮计划操作
        logger.warning("plan step blocked event failed", exc_info=True)


def _emit_step_resolved(plan: Dict[str, Any], step: Dict[str, Any]) -> None:
    """步骤离开 blocked（继续/跳过/计划终局）-> 同 task_id 解除锁定。
    无 bot_id 的步骤从未发过 blocked，这里同样不发。"""
    facts = emit_facts_or_none(plan, step)
    if facts is None:
        return
    try:
        from src.avatar_state_adapters import notify_dependency_resolved

        notify_dependency_resolved(
            facts["bot_id"],
            task_id=_step_task_id(facts["plan_id"], facts["n"]),
        )
    except Exception:  # noqa: BLE001
        logger.warning("plan step resolved event failed", exc_info=True)


_audit = make_state_auditor(logger, "plan")


# Dual-engine 155A: plan steps validation judgement
# sole authority is the TS core
# sidecar/src/plan-steps-judgement.ts (IPC
# plan.steps, global_legacy envelope); this module
# only extracts typed facts (shape/truthiness/
# equality probe outcomes, conversion error kinds)
# and refills step title/what/targets/bot_id text
# locally -- original text never crosses IPC.
# FastAPI request models, plan storage and approval
# state machine, bot identity resolution and
# event/audit emission stay Python data plane; core
# unavailable fails closed, no plan verdict is
# fabricated.

def _plan_probe(fn: Any) -> tuple[Any, str | None]:
    """Run one typed-fact probe; capture outcome, never judge."""
    try:
        return fn(), None
    except Exception as exc:  # noqa: BLE001 - outcome is the fact
        return None, type(exc).__name__


def _plan_step_facts(raw: Any) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Extract typed facts + local refill rows; no judgement here."""
    params: dict[str, Any] = {
        "is_list": isinstance(raw, list),
        "truthy_error": None, "truthy": False,
        "len_error": None, "length": 0,
        "iter_error": None, "steps": [],
    }
    locals_rows: list[dict[str, Any]] = []
    if not params["is_list"]:
        return params, locals_rows
    truthy, error = _plan_probe(lambda: bool(raw))
    params["truthy"] = bool(truthy)
    params["truthy_error"] = error
    if error or not truthy:
        return params, locals_rows
    length, error = _plan_probe(lambda: len(raw))
    params["length"] = length if error is None else 0
    params["len_error"] = error
    if error or length > 50:
        return params, locals_rows
    iterator, error = _plan_probe(lambda: iter(raw))
    if error:
        params["iter_error"] = error
        return params, locals_rows
    while True:
        item, error = _plan_probe(lambda: next(iterator))
        if error == "StopIteration":
            break
        if error:
            params["iter_error"] = error
            break
        fact, local = _plan_one_step_facts(item)
        params["steps"].append(fact)
        locals_rows.append(local)
    return params, locals_rows


def _plan_one_step_facts(
    item: Any,
) -> tuple[dict[str, Any], dict[str, Any]]:
    fact: dict[str, Any] = {
        "is_dict": isinstance(item, dict),
        "title_error": None, "what_error": None,
        "assignee_error": None, "risk_error": None,
        "title_nonempty": False, "what_nonempty": False,
        "assignee_match": -1, "risk_match": -1,
        "targets_error": None, "targets_is_list": False,
        "targets_all_str": False,
        "bot_id_error": None, "tool_error": None,
        "expected_error": None, "targets_str_error": None,
        "reversible_error": None, "reversible_value": False,
        "rollback_error": None,
        "approval_error": None, "approval_value": False,
    }
    local: dict[str, Any] = {
        "title": "", "what": "", "assignee": "", "risk": "",
        "bot_id": "", "tool": "", "expected_impact": "",
        "targets": [], "rollback_note": "",
    }
    if not fact["is_dict"]:
        return fact, local
    # Shape judgement (planner-check 20261226): text fields
    # are judged by planner_value, never str()-ified -- a list
    # title used to ride in as "['evil']".  Garbage sets the
    # fact error the TS core already maps to a refusal.

    def judged(value, cap, optional=False):
        text = optional_step_text_or_none(value, cap) if optional else step_text_or_none(value, cap)
        if text is None:
            raise ValueError("bad step text shape")
        return text

    head = (
        ("title", lambda: judged(item.get("title"), MAX_TITLE, optional=True)),
        ("what", lambda: judged(item.get("what"), MAX_WHAT, optional=True)),
        ("assignee", lambda: judged(item.get("assignee"), MAX_LABEL, optional=True)),
        ("risk", lambda: judged(
            item.get("risk") or "low", MAX_LABEL)),
    )
    for name, probe in head:
        value, error = _plan_probe(probe)
        fact[f"{name}_error"] = error
        if error:
            return fact, local
        local[name] = value
    fact["title_nonempty"] = bool(local["title"])
    fact["what_nonempty"] = bool(local["what"])
    if local["assignee"] in PLAN_ROLES:
        fact["assignee_match"] = PLAN_ROLES.index(local["assignee"])
    if local["risk"] in STEP_RISKS:
        fact["risk_match"] = STEP_RISKS.index(local["risk"])
    targets, error = _plan_probe(lambda: item.get("targets") or [])
    fact["targets_error"] = error
    if error:
        return fact, local
    fact["targets_is_list"] = isinstance(targets, list)
    if fact["targets_is_list"]:
        fact["targets_all_str"] = (
            targets_or_none(targets) is not None)
    output = (
        ("bot_id", "bot_id_error",
         lambda: judged(item.get("bot_id"), MAX_LABEL, optional=True)),
        ("tool", "tool_error",
         lambda: judged(item.get("tool"), MAX_LABEL, optional=True)),
        ("expected_impact", "expected_error",
         lambda: judged(item.get("expected_impact"), MAX_NOTE,
                        optional=True)),
        ("targets", "targets_str_error",
         lambda: targets_or_none(targets) or []),
    )
    for name, error_key, probe in output:
        value, error = _plan_probe(probe)
        fact[error_key] = error
        if error:
            return fact, local
        local[name] = value

    def flag(key, default):
        if key not in item:
            return default
        value = flag_or_none(item.get(key))
        if value is None:
            raise ValueError("bad step flag shape")
        return value

    value, error = _plan_probe(lambda: flag("reversible", True))
    fact["reversible_error"] = error
    fact["reversible_value"] = bool(value)
    if error:
        return fact, local
    value, error = _plan_probe(
        lambda: judged(item.get("rollback_note"), MAX_NOTE,
                       optional=True))
    fact["rollback_error"] = error
    if error:
        return fact, local
    local["rollback_note"] = value
    value, error = _plan_probe(
        lambda: flag("approval_required", False))
    fact["approval_error"] = error
    fact["approval_value"] = bool(value)
    return fact, local


def _validate_steps(raw: Any) -> List[Dict[str, Any]]:
    """校验计划步骤形状。队长只能派给 4 个固定角色 + 自己。

    Judgement lives in the TS core (dual155 A); this
    adapter extracts typed facts, refills step text
    locally, and maps the verdict back to the exact
    HTTP 422 codes/messages. Core unavailable raises
    and fails closed -- no plan is created on a
    fabricated verdict.
    """
    from src.dual_engine import plan_steps as contract

    params, locals_rows = _plan_step_facts(raw)
    verdict = contract.judge(
        "validate", contract.GLOBAL_SPACE, params)
    error = verdict.get("error")
    if error:
        # Shape garbage is a client error with a code, never a
        # raw exception escaping as a 500 (planner-check).
        raise HTTPException(
            status_code=422,
            detail={"code": "bad_step_shape",
                    "message": "计划步骤形状不对，请检查每步的文字、目标和开关"})
    code = verdict.get("code")
    if code:
        index = verdict.get("index") or 0
        assignee = (
            locals_rows[index]["assignee"]
            if index < len(locals_rows) else "")
        messages = {
            "empty_steps": "计划至少要有一个步骤",
            "too_many_steps": "计划最多 50 步，先拆小再派",
            "bad_assignee": (
                f"第 {index + 1} 步的执行人只能是队长或 "
                f"4 个固定角色（{assignee} 不在其中）"),
            "bad_risk": (
                f"第 {index + 1} 步的风险只能是 low/medium/high"),
            "bad_targets": (
                f"第 {index + 1} 步的目标清单必须是字符串列表"),
        }
        if code == "bad_step":
            which = verdict.get("which")
            if which == "title":
                message = f"第 {index + 1} 步没有标题"
            elif which == "what":
                message = f"第 {index + 1} 步没有写要干什么"
            else:
                message = f"第 {index + 1} 步不是一个步骤对象"
        else:
            message = messages.get(code, code)
        raise HTTPException(
            status_code=422,
            detail={"code": code, "message": message},
        )
    steps: List[Dict[str, Any]] = []
    for local, judged in zip(
            locals_rows, verdict.get("steps") or [], strict=True):
        steps.append({
            "title": local["title"],
            "what": local["what"],
            "assignee": local["assignee"],
            # 可选 bot_id：步骤真派给某个员工时由派活方写入，是步骤
            # blocked 归属到员工的唯一确证（assignee 只是固定角色，
            # 无 role->bot 映射，绝不拿角色猜员工）。不写就是没有。
            "bot_id": local["bot_id"],
            "tool": local["tool"],
            "risk": local["risk"],
            "expected_impact": local["expected_impact"],
            "targets": local["targets"],
            "reversible": bool(judged.get("reversible")),
            "rollback_note": local["rollback_note"],
            "approval_required": bool(
                judged.get("approval_required")),
        })
    return steps


def _stamp_dispatch_bot(steps: List[Dict[str, Any]], bot_ref: Any,
                        owner: str) -> List[Dict[str, Any]]:
    """顶层 bot_id（整计划派活）确证后写入步骤；确证不了 422。

    派活方显式写了员工却查无此人/重名时必须明示失败，不能静默
    建一份无归属计划冒充已派活。未写 bot_ref 时原样返回。
    """
    wanted = bot_ref_or_none(bot_ref)
    if wanted is None:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "bad_bot_ref",
                "message": "要派活的员工编号/名字形状不对，请检查",
            },
        )
    if not wanted:
        return steps
    from src.tasks.routines import resolve_agent_bot_id, stamp_plan_steps_bot_id

    bot_id = resolve_agent_bot_id(wanted, owner)
    if not bot_id:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "unknown_bot",
                "message": f"找不到要派活的员工：{wanted}（请写员工编号，或不重名的员工名字）",
            },
        )
    return stamp_plan_steps_bot_id(steps, bot_id)


def build_router(viewer_dependency: Optional[Callable[..., Any]] = None) -> APIRouter:
    from .approvals import _no_viewer

    dependency = viewer_dependency or _no_viewer
    router = APIRouter(prefix="/v1/plans", tags=["plans"])

    def _store():
        return get_workflow_store()

    def _runtime():
        return get_workflow_runtime()

    def _require_plan(plan_id: str, viewer: Any) -> Dict[str, Any]:
        plan = _store().get_plan(plan_id)
        owners = _owners_for(viewer)
        cleaned = plan_row_view(plan) if isinstance(plan, dict) else {}
        if not cleaned or (
            owners is not None
            and cleaned.get("owner_account_id") not in owners
        ):
            judged_id = plan_title_text_or_none(plan_id) or ""
            raise HTTPException(
                status_code=404,
                detail={"code": "plan_not_found",
                        "message": f"计划不存在：{judged_id}"},
            )
        return cleaned

    def _require_root(viewer: Any) -> str:
        return require_root_principal(viewer, "只有 Owner 能操作计划")

    def _audit_trail(plan_id: str) -> List[Dict[str, Any]]:
        try:
            from src.kernels.audit import audit_query

            events = audit_query(correlation_id=plan_id, limit=100)
        except Exception:  # noqa: BLE001 - 审计只读回看，失败不阻断详情
            logger.warning("plan audit trail unavailable: %s", plan_id)
            return []
        trail = []
        for event in events if isinstance(events, list) else []:
            view = audit_event_view_or_none(event)
            if view is not None:
                trail.append(view)
        return trail

    def _view(plan: Dict[str, Any]) -> Dict[str, Any]:
        item = plan_row_view(plan)
        approval_id = item.get("approval_id") or ""
        item["approval"] = (
            approval_view_or_none(
                _store().get_approval(approval_id), time.time())
            if approval_id else None
        )
        return item

    def _stop_report(plan: Dict[str, Any], *, reason: str) -> Dict[str, Any]:
        """叫停报告：做到第几步、每步结果、哪些已回滚、哪些回滚不了、下一步建议。

        回滚本身不擅自执行：已创建文件的留/删要 Hughes 在报告里选，删文件
        另走危险动作卡片确认；已对外发出的消息、已花掉的钱回滚不了，如实写明。
        """
        steps = plan_steps_out(plan.get("steps"))
        done_steps = [s for s in steps if s.get("status") == "done"]
        failed_steps = [s for s in steps if s.get("status") == "failed"]
        # 叫停报告在步骤已置 cancelled 后才生成：被叫停的步骤就是状态为 cancelled 的。
        pending_steps = [s for s in steps if s.get("status") == "cancelled"]
        rollbackable = [
            {
                "n": s["n"],
                "title": plan_title_text_or_none(s.get("title")) or "",
                "targets": targets_or_none(s.get("targets")) or [],
                "rollback_note": plan_optional_body_or_none(
                    s.get("rollback_note"), MAX_NOTE)
                or "按步骤记录回滚",
            }
            for s in done_steps
            if s.get("reversible")
        ]
        not_rollbackable = [
            {
                "n": s["n"],
                "title": plan_title_text_or_none(s.get("title")) or "",
                "reason": "该步不可逆（已对外发出或已花掉的钱，回不去）",
            }
            for s in done_steps
            if not s.get("reversible")
        ]
        return {
            "plan_id": plan["plan_id"],
            "title": plan_title_text_or_none(plan.get("title")) or "",
            "reason": reason,
            "stopped_at": time.time(),
            "done_count": len(done_steps),
            "failed_count": len(failed_steps),
            "cancelled_count": len(pending_steps),
            "steps": [
                {
                    "n": s["n"],
                    "title": plan_title_text_or_none(s.get("title")) or "",
                    "status": s.get("status"),
                    "note": plan_optional_body_or_none(
                        s.get("note"), MAX_STEP_NOTE) or "",
                }
                for s in steps
            ],
            "rollbackable": rollbackable,
            "not_rollbackable": not_rollbackable,
            "rollback_executed": False,
            "rollback_note": (
                "回滚没有擅自执行：可回滚的步骤列在上面，删文件要你确认后另走确认卡；"
                "回滚不了的步骤已如实列出。"
                if rollbackable or not_rollbackable
                else "没有已完成的步骤，无需回滚。"
            ),
            "next_steps": (
                "看看上面哪些已做的要留、哪些要删，再决定要不要改完重新批。"
                if done_steps
                else "什么都没开始做，可以直接改完重新批，或不要这个计划了。"
            ),
        }

    # ── 创建 / 查看 ───────────────────────────────────────────

    @router.post("", status_code=201)
    def create_plan(payload: PlanCreateRequest, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        owner = _require_root(viewer)
        steps = _stamp_dispatch_bot(
            _validate_steps(payload.steps), payload.bot_id, owner)
        plan = _store().create_plan(
            title=payload.title.strip(),
            goal=payload.goal.strip(),
            created_by=owner,
            owner_account_id=owner,
            steps=steps,
        )
        _audit(
            "workflow.plan.created",
            principal_id=owner,
            outcome="success",
            details={"title": plan["title"], "step_count": len(steps)},
            correlation_id=str(plan["plan_id"]),
        )
        return {"plan": _view(plan)}

    @router.get("")
    def list_plans(
        status: Optional[str] = Query(default=None),
        limit: int = Query(default=100, ge=1, le=300),
        offset: int = Query(default=0, ge=0),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        try:
            status = enum_filter(status, PLAN_STATUSES)
        except ValueError:
            raise HTTPException(
                status_code=422,
                detail={"code": "bad_status", "message": f"没有这个计划状态：{status}"},
            )
        plans = _store().list_plans(
            status=status, owners=_owners_for(viewer), limit=limit, offset=query_offset(offset)
        )
        return {"plans": [_view(plan) for plan in plans
                          if isinstance(plan, dict)]}

    @router.get("/{plan_id}")
    def get_plan(plan_id: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        plan = _require_plan(plan_id, viewer)
        item = _view(plan)
        item["audit"] = _audit_trail(plan_id)
        return {"plan": item}

    # ── 送审 / 批 / 改 ────────────────────────────────────────

    @router.post("/{plan_id}/submit")
    def submit_plan(plan_id: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        owner = _require_root(viewer)
        plan = _require_plan(plan_id, viewer)
        if plan["status"] != "draft":
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "bad_plan_status",
                    "message": f"只有草稿能送审，现在是 {plan['status']}",
                },
            )
        approval = _store().create_approval(
            run_id="",
            step_id="",
            node_id="",
            def_id="plan",
            title=f"执行计划：{plan['title']}",
            operation=f"按计划执行：{plan['goal']}",
            reason=plan["goal"],
            approvers=[owner],
            submitted_by=owner,
            owner_account_id=owner,
            timeout_seconds=0,
            kind="plan",
            proposer="jarvis",
            ref_id=plan_id,
        )
        updated = _store().update_plan(
            plan_id, status="pending_approval", approval_id=str(approval["approval_id"])
        )
        _audit(
            "workflow.plan.submitted",
            principal_id=owner,
            outcome="success",
            details={"approval_id": approval["approval_id"]},
            correlation_id=plan_id,
        )
        return {"plan": _view(updated)}

    def _decide_linked(plan: Dict[str, Any], decision: str, owner: str, comment: str) -> Dict[str, Any]:
        approval_id = plan_row_view(plan).get("approval_id") or ""
        if not approval_id:
            raise HTTPException(
                status_code=409,
                detail={"code": "no_linked_approval", "message": "这个计划没有关联的审批记录"},
            )
        try:
            _runtime().apply_approval_decision(
                approval_id,
                decision=decision,
                decided_by=owner,
                comment=comment,
            )
        except StoreError as exc:
            status, code, message = store_error_view(exc)
            raise HTTPException(
                status_code=status,
                detail={"code": code, "message": message},
            )
        return _store().get_plan(str(plan["plan_id"])) or plan

    @router.post("/{plan_id}/approve")
    def approve_plan(
        plan_id: str,
        payload: Optional[PlanDecisionRequest] = Body(default=None),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        owner = _require_root(viewer)
        plan = _require_plan(plan_id, viewer)
        if plan["status"] != "pending_approval":
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "bad_plan_status",
                    "message": f"只有待批的计划能批，现在是 {plan['status']}",
                },
            )
        comment = payload.comment if payload else ""
        updated = _decide_linked(plan, "approved", owner, comment)
        _audit(
            "workflow.plan.approved",
            principal_id=owner,
            outcome="success",
            details={"comment": comment},
            correlation_id=plan_id,
        )
        return {"plan": _view(updated)}

    @router.post("/{plan_id}/reject")
    def reject_plan(
        plan_id: str,
        payload: Optional[PlanDecisionRequest] = Body(default=None),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        owner = _require_root(viewer)
        plan = _require_plan(plan_id, viewer)
        if plan["status"] != "pending_approval":
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "bad_plan_status",
                    "message": f"只有待批的计划能驳回，现在是 {plan['status']}",
                },
            )
        comment = payload.comment if payload else ""
        updated = _decide_linked(plan, "rejected", owner, comment)
        _audit(
            "workflow.plan.rejected",
            principal_id=owner,
            outcome="deny",
            details={"comment": comment},
            correlation_id=plan_id,
        )
        return {"plan": _view(updated)}

    @router.post("/{plan_id}/amend")
    def amend_plan(
        plan_id: str, payload: PlanAmendRequest, viewer: Any = Depends(dependency)
    ) -> Dict[str, Any]:
        owner = _require_root(viewer)
        plan = _require_plan(plan_id, viewer)
        if plan["status"] not in ("pending_approval", "approved", "rejected"):
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "bad_plan_status",
                    "message": f"现在是 {plan['status']}，改计划要先叫停正在跑的计划",
                },
            )
        steps = _validate_steps(payload.steps) if payload.steps is not None else None
        if payload.bot_id is not None and str(payload.bot_id).strip():
            # 改计划时派活：有新步骤填新步骤，没新步骤填现有步骤的空位。
            base = steps if steps is not None else plan_steps_out(
                plan.get("steps"))
            steps = _stamp_dispatch_bot(base, payload.bot_id, owner)
        version = plan_version_or_default(plan.get("version")) + 1
        updated = _store().update_plan(
            plan_id,
            status="pending_approval",
            title=payload.title.strip() if payload.title is not None else None,
            goal=payload.goal.strip() if payload.goal is not None else None,
            steps=steps,
            version=version,
        )
        approval = _store().create_approval(
            run_id="",
            step_id="",
            node_id="",
            def_id="plan",
            title=f"执行计划（第 {version} 版）：{updated['title']}",
            operation=f"按计划执行：{updated['goal']}",
            reason=updated["goal"],
            approvers=[owner],
            submitted_by=owner,
            owner_account_id=owner,
            timeout_seconds=0,
            kind="plan",
            proposer="jarvis",
            ref_id=plan_id,
        )
        # R6 Fix-C (R6-4 re-review-after-edit): 旧批准不沿用 -- 不论旧审批
        # 是待批还是已批准/已驳回，一律标记为 superseded（指回新审批），
        # 旧审批记录本身不再是"已批准"。已过期/已取代的旧审批已是终态，
        # 不必再动（StoreError 直接忽略）。
        old_approval_id = plan.get("approval_id") or ""
        old_status = ""
        if old_approval_id and old_approval_id != str(approval["approval_id"]):
            old = _store().get_approval(old_approval_id)
            old_status = (approval_view_or_none(old, time.time())
                          or {}).get("status", "")
            if old is not None and old_status in ("pending", "approved", "rejected"):
                try:
                    _store().supersede_approval(
                        old_approval_id,
                        superseded_by=str(approval["approval_id"]),
                        comment="已修改，重新审批",
                    )
                except StoreError:
                    pass
        updated = _store().update_plan(
            plan_id, approval_id=str(approval["approval_id"])
        )
        _audit(
            "workflow.plan.amended",
            principal_id=owner,
            outcome="success",
            details={
                "version": version,
                "approval_id": approval["approval_id"],
                "old_approval_id": old_approval_id,
                "old_approval_status": old_status,
            },
            correlation_id=plan_id,
        )
        return {"plan": _view(updated)}

    # ── 执行 / 叫停 ───────────────────────────────────────────

    @router.post("/{plan_id}/start")
    def start_plan(plan_id: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        owner = _require_root(viewer)
        plan = _require_plan(plan_id, viewer)
        if plan["status"] != "approved":
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "bad_plan_status",
                    "message": f"只有已批的计划能开始执行，现在是 {plan['status']}",
                },
            )
        updated = _store().update_plan(
            plan_id, status="running", started_at=time.time()
        )
        _audit(
            "workflow.plan.started",
            principal_id=owner,
            outcome="success",
            details={},
            correlation_id=plan_id,
        )
        return {"plan": _view(updated)}

    @router.post("/{plan_id}/steps/{step_n}/status")
    def update_step_status(
        plan_id: str,
        step_n: int,
        payload: StepStatusRequest,
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        owner = _require_root(viewer)
        plan = _require_plan(plan_id, viewer)
        if plan["status"] != "running":
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "bad_plan_status",
                    "message": f"只有执行中的计划能更新步骤，现在是 {plan['status']}",
                },
            )
        steps = plan_steps_out(plan.get("steps"))
        target = next((s for s in steps if s.get("n") == step_n), None)
        if target is None:
            raise HTTPException(
                status_code=404,
                detail={"code": "step_not_found", "message": f"没有第 {step_n} 步"},
            )
        new_status = payload.status.strip()
        if new_status not in ("running", "done", "failed", "skipped", "blocked"):
            raise HTTPException(
                status_code=422,
                detail={"code": "bad_step_status", "message": f"步骤状态只能是 running/done/failed/skipped/blocked：{new_status}"},
            )
        current = target.get("status") or "pending"
        allowed = {
            "pending": {"running", "done", "failed", "skipped", "blocked"},
            "running": {"done", "failed", "skipped", "blocked"},
            # 失败过的步骤可以重试（再跑一次）或跳过；再失败一次就按“失败两次”停下。
            "failed": {"running", "failed", "skipped"},
            # 卡住的步骤不是失败：等 Hughes 回话后继续（running）或跳过；
            # 不能直接标 done——没干完的事不能算干完了。
            "blocked": {"running", "skipped"},
        }
        if new_status not in allowed.get(current, set()):
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "bad_step_transition",
                    "message": f"第 {step_n} 步现在是 {current}，不能变成 {new_status}",
                },
            )
        target["status"] = new_status
        target["note"] = payload.note.strip()
        plan_status = "running"
        finished_at = None
        if new_status == "failed":
            target["fail_count"] = target.get("fail_count", 0) + 1
            if target["fail_count"] >= 2:
                # 某步失败两次，停下问 Hughes：不再开始新步骤。
                plan_status = "failed"
                finished_at = time.time()
                for other in steps:
                    if other.get("status") in ("pending", "running"):
                        other["status"] = "cancelled"
        if plan_status == "running" and all(
            s.get("status") in ("done", "skipped", "cancelled") for s in steps
        ):
            plan_status = "completed"
            finished_at = time.time()
        updated = _store().update_plan(
            plan_id,
            status=plan_status,
            steps=steps,
            finished_at=finished_at,
        )
        _audit(
            "workflow.plan.step",
            principal_id=owner,
            outcome="success" if new_status != "failed" else "deny",
            details={"step": step_n, "status": new_status, "plan_status": plan_status},
            correlation_id=plan_id,
        )
        # 吉祥物受阻/解除：仅步骤带 bot_id 才发（见 _emit_step_blocked
        # 归属口径）；进 blocked 发、离开 blocked 发同 task_id 解除。
        if new_status == "blocked" and current != "blocked":
            _emit_step_blocked(updated, target)
        elif current == "blocked" and new_status != "blocked":
            _emit_step_resolved(updated, target)
        if plan_status in ("failed", "completed"):
            # 计划终局：仍 blocked 的带 bot_id 步骤一并解除锁定，
            # 不留无人能解的受阻态。
            for other in steps:
                if other is not target and other.get("status") == "blocked":
                    _emit_step_resolved(updated, other)
        return {"plan": _view(updated)}

    @router.post("/{plan_id}/complete")
    def complete_plan(plan_id: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        owner = _require_root(viewer)
        plan = _require_plan(plan_id, viewer)
        if plan["status"] != "running":
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "bad_plan_status",
                    "message": f"只有执行中的计划能标记完成，现在是 {plan['status']}",
                },
            )
        steps = plan_steps_out(plan.get("steps"))
        unfinished = [s for s in steps if s.get("status") in ("pending", "running")]
        if not steps or unfinished:
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "steps_unfinished",
                    "message": (f"还有 {len(unfinished)} 步没做完，不能直接标记完成"
                                if steps else "这个计划没有步骤，不能标记完成"),
                },
            )
        updated = _store().update_plan(
            plan_id, status="completed", finished_at=time.time()
        )
        _audit(
            "workflow.plan.completed",
            principal_id=owner,
            outcome="success",
            details={},
            correlation_id=plan_id,
        )
        return {"plan": _view(updated)}

    @router.post("/{plan_id}/cancel")
    def cancel_plan(
        plan_id: str,
        payload: Optional[PlanCancelRequest] = Body(default=None),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        owner = _require_root(viewer)
        plan = _require_plan(plan_id, viewer)
        if plan["status"] != "running":
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "bad_plan_status",
                    "message": f"只有执行中的计划能叫停，现在是 {plan['status']}",
                },
            )
        reason = ((payload.reason if payload else "") or "Hughes 叫停").strip()
        steps = plan_steps_out(plan.get("steps"))
        for step in steps:
            if step.get("status") in ("pending", "running"):
                step["status"] = "cancelled"
        updated = _store().update_plan(
            plan_id,
            status="cancelled",
            steps=steps,
            finished_at=time.time(),
        )
        report = _stop_report(updated, reason=reason)
        # 叫停后 blocked 步骤不再等回话：带 bot_id 的解除受阻锁定。
        for step in steps:
            if step.get("status") == "blocked":
                _emit_step_resolved(updated, step)
        _audit(
            "workflow.plan.cancelled",
            principal_id=owner,
            outcome="deny",
            details={"reason": reason, "report": report},
            correlation_id=plan_id,
        )
        return {"plan": _view(updated), "stop_report": report}

    return router
