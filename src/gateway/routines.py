"""例程管理接口（任务 5）。

定时 / webhook 是第一批触发器；第三季 S3-2 接入邮件（email）与日历
（calendar）触发器及 agent_goal 动作。新消息触发器还没接，创建时
直接 422，不画假选项。

webhook 调用不走人类登录——只认密钥（``X-Routine-Secret``），密钥错了
401 并记审计；其余端点都要人类 Owner。
"""

from __future__ import annotations

import json
import logging
import time
from typing import Any, Callable, Dict, List, Optional

from fastapi import APIRouter, Body, Depends, Header, HTTPException, Request
from pydantic import BaseModel, Field, StrictBool, ValidationError

from src.common.coded_error import CodedError
from src.tasks.natural_schedule import (
    NaturalScheduleUnavailable,
    parse_natural_schedule,
)
from src.tasks.routines import (
    ACTION_AGENT_GOAL,
    ACTION_CHAT_MESSAGE,
    ACTION_CREATE_PLAN,
    ACTION_WEB_RESEARCH,
    ALLOWED_ACTIONS,
    ALLOWED_TRIGGERS,
    DEFAULT_WINDOW_END,
    DEFAULT_WINDOW_START,
    TRIGGER_CALENDAR,
    TRIGGER_EMAIL,
    TRIGGER_SCHEDULE,
    TRIGGER_WEBHOOK,
    CronSchedule,
    RoutineError,
    RoutineRunner,
    audit_routine_event as _audit,
    email_trigger_status,
    generate_webhook_secret,
    get_routine_store,
    resolve_timezone,
    routine_spend,
    validate_plan_steps,
    validate_trigger_config,
    validate_window,
)
from .approvals import (
    _owners_for,
    _principal,
    require_root_principal,
)
from .idempotency import idempotent_response

logger = logging.getLogger(__name__)


def _hosted_scheduler(request: Request):
    """网关进程内托管的那份 LocalScheduler（没有时返回 None）。"""
    host = getattr(request.app.state, "local_scheduler_host", None)
    return getattr(host, "scheduler", None) if host is not None else None


def _sync_routine_fire(request: Request, routine: Dict[str, Any],
                       *, cancel_only: bool = False) -> None:
    """建/改/开关例程后同步触发作业（能力阶段）。

    有托管排程器时即时排队（先取消该例程的旧待触发作业，再按新的
    next_run_at 排）；本进程未托管时记 INFO——排程器启动播种会补排，
    不静默丢任务。
    """
    from src.tasks.routines import ROUTINE_FIRE_KEY_PREFIX, enqueue_routine_fire

    routine_id = str(routine.get("routine_id") or "")
    if not routine_id:
        return
    scheduler = _hosted_scheduler(request)
    if scheduler is None:
        logger.info(
            "例程 %s 的触发作业未即时排队：本进程未托管排程器，启动播种补排",
            routine_id,
        )
        return
    try:
        scheduler.cancel_jobs_by_prefix(f"{ROUTINE_FIRE_KEY_PREFIX}:{routine_id}:")
    except Exception:  # noqa: BLE001 - 取消旧作业失败不阻断新排队
        logger.warning("routine fire job cancel failed: %s", routine_id, exc_info=True)
    if cancel_only:
        return
    enqueue_routine_fire(scheduler, routine)


def _cancel_routine_fire(request: Request, routine_id: str) -> None:
    """删例程时取消其待触发作业（没有托管排程器时跳过）。"""
    from src.tasks.routines import ROUTINE_FIRE_KEY_PREFIX

    scheduler = _hosted_scheduler(request)
    if scheduler is None:
        return
    try:
        scheduler.cancel_jobs_by_prefix(f"{ROUTINE_FIRE_KEY_PREFIX}:{routine_id}:")
    except Exception:  # noqa: BLE001 - 取消失败不阻断删除
        logger.warning("routine fire job cancel failed: %s", routine_id, exc_info=True)


def _validated_space_id(space_id: Optional[str], principal: str) -> Optional[str]:
    """显式 Space 归属服务端校验（队列生产者接线）：带 space_id 必须
    本人是该 Space 成员（space_memberships 权威），否则中性 404
    （与不存在同形，不泄漏存在性），绝不静默降为全局。不带=None 全局旧行为。"""
    cleaned = (space_id or "").strip() or None
    if cleaned is None:
        return None
    from src.company_space import IsolationError, resolve_space_context

    try:
        resolve_space_context(cleaned, principal)
    except IsolationError:
        raise HTTPException(
            status_code=404,
            detail={"code": "company_or_space_not_found",
                    "message": "找不到该 Space"},
        ) from None
    return cleaned


# CodedError.http_exception 唯一权威（backend-five18 分片 B）
_http_error = CodedError.http_exception


# 请求模型放模块级：FastAPI 要在模块全局解析到它们。
class RoutineCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    trigger_type: str = Field(min_length=1, max_length=20)
    schedule: str = Field(default="", max_length=100)
    # 能力阶段：自然语言时间（“每天早上 8 点”），有它时优先于 schedule。
    schedule_text: str = Field(default="", max_length=200)
    timezone: str = Field(default="Asia/Shanghai", max_length=100)
    # 能力阶段：执行窗口（默认 08:00–22:00）与手动/自动开关（默认自动）。
    window_start: str = Field(default=DEFAULT_WINDOW_START, max_length=5)
    window_end: str = Field(default=DEFAULT_WINDOW_END, max_length=5)
    auto_run: bool = True
    # v1.0 301：每例程费用上限（None = 不限）与结算周期（默认 day）。
    cost_limit: Optional[float] = Field(default=None, ge=0, le=1e9)
    cost_period: str = Field(default="day", max_length=10)
    action_kind: str = Field(min_length=1, max_length=20)
    action_text: str = Field(default="", max_length=2000)
    plan_title: str = Field(default="", max_length=200)
    plan_goal: str = Field(default="", max_length=2000)
    plan_steps: List[Dict[str, Any]] = Field(default_factory=list)
    # S3-2：agent_goal 的执行 Bot/员工（可空）与 email/calendar 触发配置。
    agent_bot: str = Field(default="", max_length=200)
    trigger_config: Dict[str, Any] = Field(default_factory=dict)
    # R6 Fix-C (R6-7): 同名例程确认 -- 新建时已有同名例程，先回 409 请
    # 客户端弹确认框；用户点确认后带 confirm_duplicate=true 再调一次，
    # 允许建第二条。缺省 false，绝不悄悄建重名。
    confirm_duplicate: StrictBool = False
    e6: Dict[str, Any] = Field(default_factory=dict)
    # 队列生产者接线: 显式 Space 归属(服务端验 membership; 不带时
    # 触发作业按 agent_bot 绑定推导, 再无=全局)
    space_id: Optional[str] = Field(default=None, max_length=200)


class PauseAllRequest(BaseModel):
    paused: bool


class RoutineImportShareRequest(BaseModel):
    """E24: typed body for import-share (was untyped Dict payload).

    Extra keys stay allowed so a bare share definition (no ``share``
    wrapper, the pre-E24 accepted shape) keeps working via model_extra.
    """

    model_config = {"extra": "allow"}

    share: Dict[str, Any] = Field(default_factory=dict)
    # fe14: 导入归属 Space（显式传才归属，服务端验 membership，
    # 跨 Space/不存在中性 404，绝不静默降全局；不传=全局旧行为）。
    space_id: Optional[str] = Field(default=None, max_length=200)


class RoutineUpdateRequest(BaseModel):
    """改名 / 改时间 / 改窗口 / 改手动自动 / 改费用上限：传了的才改，一个都不传 422。"""

    # 界与创建口径一致（cron-check）：更新面此前无界，超长
    # schedule 绕过创建 100 字上限落盘。
    name: Optional[str] = Field(default=None, max_length=200)
    schedule: Optional[str] = Field(default=None, max_length=100)
    schedule_text: Optional[str] = Field(default=None, max_length=200)
    timezone: Optional[str] = Field(default=None, max_length=100)
    window_start: Optional[str] = Field(default=None, max_length=5)
    window_end: Optional[str] = Field(default=None, max_length=5)
    auto_run: Optional[bool] = None
    # v1.0 301：费用上限（显式 null = 清上限）与结算周期。
    cost_limit: Optional[float] = Field(default=None, ge=0, le=1e9)
    cost_period: Optional[str] = Field(default=None, max_length=10)
    e6: Optional[Dict[str, Any]] = None
    # Routines 独立页编辑：要做的事 / 执行员工 / Space 归属
    # （space_id 显式 null = 移回全局，不传 = 不动）。
    action_text: Optional[str] = Field(default=None, max_length=2000)
    agent_bot: Optional[str] = Field(default=None, max_length=200)
    space_id: Optional[str] = Field(default=None, max_length=200)
    # 改名成已有同名与新建同门：未确认 409，确认后带 true 再调。
    confirm_duplicate: StrictBool = False


def build_router(
    viewer_dependency: Optional[Callable[..., Any]] = None,
    write_dependency: Optional[Callable[..., Any]] = None,
) -> APIRouter:
    from .approvals import _no_viewer

    dependency = viewer_dependency or _no_viewer
    write_dependency = write_dependency or dependency
    router = APIRouter(prefix="/v1/routines", tags=["routines"])

    def _store():
        return get_routine_store()

    def _routine_space_ok(viewer: Any, routine: Dict[str, Any]) -> bool:
        # 实体 Space 成员门：space-bound 例程非成员不可见——owner
        # 子树命中（上级/被移出成员）不绕门；root/内部调用不限域。
        from .ai_management import _as_viewer
        from .space_guard import entity_space_member_ok

        real = _as_viewer(viewer)
        if real is None:
            return True
        return entity_space_member_ok(
            real.principal, routine.get("space_id"), is_root=real.is_root)

    def _require_routine(routine_id: str, viewer: Any) -> Dict[str, Any]:
        routine = _store().get_routine(routine_id)
        owners = _owners_for(viewer)
        if routine is None or (
            owners is not None and routine.get("owner_account_id") not in owners
        ) or not _routine_space_ok(viewer, routine):
            raise HTTPException(
                status_code=404,
                detail={"code": "routine_not_found", "message": f"例程不存在：{routine_id}"},
            )
        return routine

    def _require_root(viewer: Any) -> str:
        return require_root_principal(viewer, "只有 Owner 能管理例程")

    @router.post("", status_code=201)
    def create_routine(payload: RoutineCreateRequest, request: Request,
                       viewer: Any = Depends(write_dependency),
                       idempotency_key: Optional[str] = Header(
                           None, alias="Idempotency-Key")) -> Dict[str, Any]:
        """建例程（Idempotency-Key 同键同体只建一条，回放原例程）。"""
        return idempotent_response(
            _principal(viewer), idempotency_key, "POST", "/v1/routines",
            payload.model_dump(), 201,
            lambda: _create_routine_once(payload, request, viewer))

    def _create_routine_once(payload: RoutineCreateRequest, request: Request,
                             viewer: Any) -> Dict[str, Any]:
        owner = _require_root(viewer)
        space_id = _validated_space_id(payload.space_id, owner)
        if space_id and (payload.agent_bot or "").strip():
            # 显式归属与执行员工所属 Space 不一致时拒绝，不建跨 Space 例程。
            from src.company_space import resolve_bot_space

            bound = resolve_bot_space((payload.agent_bot or "").strip())
            if bound and bound != space_id:
                raise HTTPException(
                    status_code=422,
                    detail={"code": "space_agent_mismatch",
                            "message": "执行员工不属于该 Space"},
                )
        trigger_type = (payload.trigger_type or "").strip()
        if trigger_type not in ALLOWED_TRIGGERS:
            if trigger_type in ("new_email", "new_message", "calendar_event"):
                raise HTTPException(
                    status_code=422,
                    detail={
                        "code": "trigger_not_ready",
                        "message": f"触发器「{trigger_type}」还没接，现在只有定时、webhook、邮件和日历四种",
                    },
                )
            raise HTTPException(
                status_code=422,
                detail={"code": "bad_trigger", "message": f"没有这种触发器：{trigger_type}"},
            )
        action_kind = (payload.action_kind or "").strip()
        if action_kind not in ALLOWED_ACTIONS:
            raise HTTPException(
                status_code=422,
                detail={"code": "bad_action", "message": f"没有这种例程动作：{action_kind}"},
            )
        schedule = (payload.schedule or "").strip()
        timezone_name = (payload.timezone or "Asia/Shanghai").strip()
        # v1.0 301：费用上限与结算周期（所有触发类型通用；范围由模型层 ge/le 拦）。
        from src.tasks.routines import COST_PERIODS

        cost_period = (payload.cost_period or "day").strip().lower()
        if cost_period not in COST_PERIODS:
            raise HTTPException(
                status_code=422,
                detail={"code": "bad_cost_period", "message": "结算周期只能是 day / week / month"},
            )
        # 能力阶段：自然语言时间优先于 cron 串（“每天早上 8 点”→ 0 8 * * *）。
        schedule_description = ""
        schedule_text = (payload.schedule_text or "").strip()
        if trigger_type == TRIGGER_SCHEDULE and schedule_text:
            try:
                parsed = parse_natural_schedule(
                    schedule_text, space_id=space_id)
            except NaturalScheduleUnavailable as exc:
                raise HTTPException(
                    status_code=503,
                    detail={"code": exc.code, "message": str(exc)},
                )
            except ValueError as exc:
                raise HTTPException(
                    status_code=422,
                    detail={"code": "bad_schedule_text", "message": str(exc)},
                )
            schedule = parsed["cron"]
            schedule_description = parsed["description"]
        plan_steps: List[Dict[str, Any]] = []
        trigger_config: Dict[str, Any] = {}
        try:
            if trigger_type == TRIGGER_SCHEDULE:
                CronSchedule(schedule)
                resolve_timezone(timezone_name)
                validate_window(payload.window_start)
                validate_window(payload.window_end)
            if trigger_type in (TRIGGER_EMAIL, TRIGGER_CALENDAR):
                trigger_config = validate_trigger_config(
                    trigger_type, payload.trigger_config or {}
                )
            if action_kind == ACTION_CHAT_MESSAGE and not (payload.action_text or "").strip():
                raise RoutineError(422, "empty_action", "发消息的例程要先写一句话")
            if action_kind == ACTION_WEB_RESEARCH and not (payload.action_text or "").strip():
                raise RoutineError(422, "empty_action", "定时查询的例程要先写查询词")
            if action_kind == ACTION_AGENT_GOAL and not (payload.action_text or "").strip():
                raise RoutineError(422, "empty_action", "让贾维斯干活的例程要先写目标描述")
            if action_kind == ACTION_CREATE_PLAN:
                plan_steps = validate_plan_steps(payload.plan_steps)
                # mascot-live 写入方：agent_bot 能确证成员工 ID 时先
                # 写入 plan_steps 空位；此刻确证不了不报错（员工可能
                # 后建），到点建计划时 RoutineRunner 再确证一次。
                from src.tasks.routines import (
                    resolve_agent_bot_id,
                    stamp_plan_steps_bot_id,
                )

                stamp_plan_steps_bot_id(plan_steps, resolve_agent_bot_id(
                    payload.agent_bot, owner))
                if not (payload.plan_title or "").strip():
                    raise RoutineError(422, "empty_plan_title", "建计划的例程要先写计划标题")
        except RoutineError as exc:
            raise _http_error(exc)
        # R6 Fix-C (R6-7): 同名例程提示 -- 同一账号下已有同名例程且本次
        # 未带确认时，409 请客户端弹「已有同名例程，是否仍要新建？」
        # 确认框；点取消即停在这里（什么都没建），点确认带
        # confirm_duplicate=true 再调一次才建第二条。
        name = (payload.name or "").strip()
        existing = _store().find_routines_by_name(name, owner)
        if existing and not payload.confirm_duplicate:
            first = existing[0]
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "duplicate_routine_name",
                    "message": "已有同名例程，是否仍要新建？",
                    "existing_routine_id": str(first.get("routine_id") or ""),
                    "existing_routine_name": str(first.get("name") or ""),
                    "existing_count": len(existing),
                },
            )
        webhook_secret = generate_webhook_secret() if trigger_type == TRIGGER_WEBHOOK else ""
        try:
            routine = _store().create_routine(
                name=payload.name.strip(),
                owner_account_id=owner,
                created_by=owner,
                trigger_type=trigger_type,
                schedule=schedule,
                timezone_name=timezone_name,
                action_kind=action_kind,
                action_text=(payload.action_text or "").strip(),
                plan_title=(payload.plan_title or "").strip(),
                plan_goal=(payload.plan_goal or "").strip(),
                plan_steps=plan_steps,
                webhook_secret=webhook_secret,
                agent_bot=(payload.agent_bot or "").strip(),
                trigger_config=trigger_config,
                window_start=(payload.window_start or DEFAULT_WINDOW_START),
                window_end=(payload.window_end or DEFAULT_WINDOW_END),
                auto_run=bool(payload.auto_run),
                cost_limit=payload.cost_limit,
                cost_period=cost_period,
                space_id=space_id,
            )
            if payload.e6:
                from src.tasks.routines import validate_e6
                routine = _store().update_routine(
                    routine["routine_id"], e6_json=json.dumps(validate_e6(payload.e6), ensure_ascii=False))
        except RoutineError as exc:
            raise _http_error(exc)
        _audit(
            "routine.created",
            principal_id=owner,
            outcome="success",
            details={
                "routine_id": routine["routine_id"],
                "trigger_type": trigger_type,
                # R6 Fix-C (R6-7): 用户在同名确认框点确认后建的第二条，留痕。
                "duplicate_confirmed": bool(payload.confirm_duplicate and existing),
            },
            correlation_id=str(routine["routine_id"]),
        )
        # 能力阶段：定时例程建好即排触发作业（无托管排程器时启动播种补排）。
        if trigger_type == TRIGGER_SCHEDULE:
            _sync_routine_fire(request, routine)
        # webhook 密钥只在创建时返回一次：之后再也查不到，丢了就重建例程。
        body: Dict[str, Any] = {"routine": routine}
        if schedule_description:
            body["schedule_description"] = schedule_description
        if webhook_secret:
            body["webhook_secret"] = webhook_secret
            body["webhook_url"] = f"/v1/routines/{routine['routine_id']}/webhook"
        return body

    @router.get("")
    def list_routines(space_id: Optional[str] = None,
                      viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        # Space 隔离：带 space_id 只列该 Space 的例程（先验成员，
        # 非成员中性 404）；不带时 space-bound 例程仍过实体成员门
        # （owner 子树命中不绕门），全局例程沿 owner 口径。
        validated = _validated_space_id(space_id, _principal(viewer))
        routines = [r for r in _store().list_routines(
            owners=_owners_for(viewer), limit=200, space_id=validated)
            if _routine_space_ok(viewer, r)]
        for _r in routines:  # E6 507 spend view per routine
            try:
                _r["spend"] = routine_spend(_store(), _r)
            except Exception:
                _r["spend"] = None
        body: Dict[str, Any] = {"routines": routines, "paused_all": _store().get_paused_all()}
        # S3-2：有邮件触发器时如实带上接通状态（未接通就写未接通，
        # 不假装在监听）；没有邮件例程时不加这个字段。
        if any(r.get("trigger_type") == TRIGGER_EMAIL for r in routines):
            body["email_trigger_status"] = email_trigger_status()
        return body

    @router.get("/trigger-status")
    def trigger_status(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        """S3-2 触发器接通状态面：邮件转述 email_rules 真实状态；
        日历走本机 CalendarStore + 本地排程器轮询，恒为本机可用。"""
        _require_root(viewer)
        return {
            "email": email_trigger_status(),
            "calendar": {
                "trigger": TRIGGER_CALENDAR,
                "listening": True,
                "note": "日历触发走本机日历库 + 本地排程器周期轮询（jarvis.routines.triggers）。",
            },
        }

    @router.get("/summary")
    def routines_summary(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        owners = _owners_for(viewer)
        routines = [r for r in _store().list_routines(owners=owners, limit=500)
                    if _routine_space_ok(viewer, r)]

        def _failure_visible(failure: Dict[str, Any]) -> bool:
            routine = _store().get_routine(
                str(failure.get("routine_id") or ""))
            return routine is not None and _routine_space_ok(viewer, routine)

        failures = [f for f in _store().recent_failures(
            owners=owners, since=time.time() - 24 * 3600, limit=200
        ) if _failure_visible(f)]
        return {
            "total": len(routines),
            "enabled": sum(1 for item in routines if item.get("enabled")),
            "auto_paused": sum(1 for item in routines if item.get("auto_paused")),
            "failed_24h": len(failures),
            "paused_all": _store().get_paused_all(),
        }

    @router.get("/settings")
    def get_settings(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_root(viewer)
        return {"paused_all": _store().get_paused_all()}

    @router.post("/settings/pause-all")
    def set_pause_all(payload: PauseAllRequest, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        owner = _require_root(viewer)
        paused = _store().set_paused_all(bool(payload.paused))
        _audit(
            "routine.pause_all",
            principal_id=owner,
            outcome="success",
            details={"paused": paused},
            correlation_id="routines",
        )
        return {"paused_all": paused}

    @router.get("/{routine_id}")
    def get_routine(routine_id: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        routine = _require_routine(routine_id, viewer)
        runs = _store().list_runs(routine_id, limit=20)
        # v1.0 301：本期花费视图（上限/已用/是否超限；无价时如实标未知）。
        return {
            "routine": routine,
            "runs": runs,
            "spend": routine_spend(_store(), routine),
        }

    @router.get("/{routine_id}/runs")
    def list_runs(routine_id: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_routine(routine_id, viewer)
        return {"runs": _store().list_runs(routine_id, limit=100)}

    @router.patch("/{routine_id}")
    def update_routine(routine_id: str, payload: RoutineUpdateRequest,
                       request: Request,
                       viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        """改名 / 改时间 / 改窗口 / 改手动自动：改名真的存库；改时间只对
        定时例程有效，新时间过 cron 校验，下次到点按新时间从现在重算；
        开关、失败计数、运行记录、错过规则都不动。改时间/窗口/手动自动
        后同步重排触发作业。"""
        owner = _require_root(viewer)
        current = _require_routine(routine_id, viewer)
        # 改名断引用：改名成已有同名此前绕过新建同名确认门，
        # 同名两条并存无确认留痕。与新建同口径 409（排除自身，
        # 改回自己现名不拦），confirm_duplicate=true 确认后放行。
        new_name = (payload.name or "").strip()
        if (
            new_name
            and new_name != str(current.get("name") or "").strip()
            and not payload.confirm_duplicate
        ):
            existing = [
                item for item in _store().find_routines_by_name(new_name, owner)
                if str(item.get("routine_id") or "") != routine_id
            ]
            if existing:
                first = existing[0]
                raise HTTPException(
                    status_code=409,
                    detail={
                        "code": "duplicate_routine_name",
                        "message": "已有同名例程，是否仍要改名？",
                        "existing_routine_id": str(
                            first.get("routine_id") or ""),
                        "existing_routine_name": str(first.get("name") or ""),
                        "existing_count": len(existing),
                    },
                )
        if (
            payload.name is None
            and payload.schedule is None
            and payload.schedule_text is None
            and payload.timezone is None
            and payload.window_start is None
            and payload.window_end is None
            and payload.auto_run is None
            and "cost_limit" not in payload.model_fields_set
            and payload.cost_period is None
            and payload.e6 is None
            and payload.action_text is None
            and payload.agent_bot is None
            and "space_id" not in payload.model_fields_set
        ):
            raise HTTPException(
                status_code=422,
                detail={"code": "nothing_to_update", "message": "没传要改的东西：名字、时间、窗口、手动自动或费用上限至少传一个"},
            )
        schedule = payload.schedule
        schedule_description = ""
        if payload.schedule_text is not None and (payload.schedule_text or "").strip():
            try:
                parsed = parse_natural_schedule(
                    payload.schedule_text,
                    space_id=current.get("space_id"))
            except NaturalScheduleUnavailable as exc:
                raise HTTPException(
                    status_code=503,
                    detail={"code": exc.code, "message": str(exc)},
                )
            except ValueError as exc:
                raise HTTPException(
                    status_code=422,
                    detail={"code": "bad_schedule_text", "message": str(exc)},
                )
            schedule = parsed["cron"]
            schedule_description = parsed["description"]
        try:
            # v1.0 301：cost_limit 用 model_fields_set 区分「未传」与
            # 「显式 null = 清上限」；cost_period 只传了才改。
            cap_kwargs: Dict[str, Any] = {}
            if "cost_limit" in payload.model_fields_set:
                cap_kwargs["cost_limit"] = payload.cost_limit
            if payload.cost_period is not None:
                cap_kwargs["cost_period"] = payload.cost_period
            if payload.e6 is not None:
                from src.tasks.routines import validate_e6, e6_of
                _cur = _store().get_routine(routine_id) or {}
                _merged = dict(e6_of(_cur))
                _merged.update(validate_e6(payload.e6))
                _store().update_routine(routine_id, e6_json=json.dumps(_merged, ensure_ascii=False))
            # Space 归属编辑：传了才动；非空先验成员，执行员工与
            # 归属不一致拒绝（与创建同口径，不建跨 Space 例程）。
            space_kwargs: Dict[str, Any] = {}
            if "space_id" in payload.model_fields_set:
                new_space = _validated_space_id(payload.space_id, owner)
                agent = (payload.agent_bot if payload.agent_bot is not None
                         else str(current.get("agent_bot") or "")).strip()
                if new_space and agent:
                    from src.company_space import resolve_bot_space

                    bound = resolve_bot_space(agent)
                    if bound and bound != new_space:
                        raise HTTPException(
                            status_code=422,
                            detail={"code": "space_agent_mismatch",
                                    "message": "执行员工不属于该 Space"},
                        )
                space_kwargs["space_id"] = new_space
            updated = _store().update_routine_details(
                routine_id,
                name=payload.name,
                schedule=schedule,
                timezone_name=payload.timezone,
                window_start=payload.window_start,
                window_end=payload.window_end,
                auto_run=payload.auto_run,
                action_text=payload.action_text,
                agent_bot=payload.agent_bot,
                **space_kwargs,
                **cap_kwargs,
            )
        except RoutineError as exc:
            raise _http_error(exc)
        _audit(
            "routine.updated",
            principal_id=owner,
            outcome="success",
            details={
                "routine_id": routine_id,
                "changed": [
                    field
                    for field, value in (
                        ("name", payload.name),
                        ("schedule", payload.schedule),
                        ("schedule_text", payload.schedule_text),
                        ("timezone", payload.timezone),
                        ("window_start", payload.window_start),
                        ("window_end", payload.window_end),
                        ("auto_run", payload.auto_run),
                        (
                            "cost_limit",
                            payload.cost_limit
                            if "cost_limit" in payload.model_fields_set
                            else None,
                        ),
                        ("cost_period", payload.cost_period),
                    )
                    if value is not None
                ],
            },
            correlation_id=routine_id,
        )
        # 能力阶段：改时间/窗口/手动自动后同步重排触发作业。
        if updated.get("trigger_type") == TRIGGER_SCHEDULE and (
            schedule is not None
            or payload.timezone is not None
            or payload.window_start is not None
            or payload.window_end is not None
            or payload.auto_run is not None
        ):
            _sync_routine_fire(request, updated)
        body: Dict[str, Any] = {"routine": updated}
        if schedule_description:
            body["schedule_description"] = schedule_description
        return body

    @router.post("/{routine_id}/enable")
    def enable_routine(routine_id: str, request: Request,
                       viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        owner = _require_root(viewer)
        _require_routine(routine_id, viewer)
        try:
            # 重新打开 = Hughes 看过了：失败计数与自动暂停一起清零，运行记录还在。
            updated = _store().update_routine(
                routine_id, enabled=1, auto_paused=0, consecutive_failures=0
            )
        except RoutineError as exc:
            raise _http_error(exc)
        _audit(
            "routine.enabled",
            principal_id=owner,
            outcome="success",
            details={"routine_id": routine_id},
            correlation_id=routine_id,
        )
        # 能力阶段：重新打开后即排触发作业（无托管排程器时启动播种补排）。
        if updated.get("trigger_type") == TRIGGER_SCHEDULE:
            _sync_routine_fire(request, updated)
        return {"routine": updated}

    @router.post("/{routine_id}/disable")
    def disable_routine(routine_id: str, request: Request,
                        viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        owner = _require_root(viewer)
        _require_routine(routine_id, viewer)
        try:
            updated = _store().update_routine(routine_id, enabled=0)
        except RoutineError as exc:
            raise _http_error(exc)
        _audit(
            "routine.disabled",
            principal_id=owner,
            outcome="success",
            details={"routine_id": routine_id},
            correlation_id=routine_id,
        )
        # 能力阶段：停用即取消待触发作业（触发作业本身也会因 enabled=0 跳过）。
        _sync_routine_fire(request, updated, cancel_only=True)
        return {"routine": updated}

    @router.post("/{routine_id}/run")
    def run_routine_now(routine_id: str, first_run_approved: bool = False,
                        viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        # first_run_approved：示教例程首跑必审的批准开关（S3-2 TEACH）。
        # 机主在例程页点「批准首跑」时带上；不带时首跑只记待审记录。
        _require_root(viewer)
        routine = _require_routine(routine_id, viewer)
        if not routine.get("enabled"):
            raise HTTPException(
                status_code=409,
                detail={"code": "routine_disabled", "message": "例程已停用，先打开再手动运行"},
            )
        if _store().get_paused_all():
            raise HTTPException(
                status_code=409,
                detail={"code": "routines_paused_all", "message": "全部例程已暂停，先恢复再手动运行"},
            )
        record = RoutineRunner(_store()).run_once(
            routine, trigger="manual", first_run_approved=bool(first_run_approved)
        )
        return {"run": record, "routine": _store().get_routine(routine_id)}

    @router.delete("/{routine_id}")
    def delete_routine(routine_id: str, request: Request,
                       viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        owner = _require_root(viewer)
        _require_routine(routine_id, viewer)
        try:
            _store().delete_routine(routine_id)
        except RoutineError as exc:
            raise _http_error(exc)
        _audit(
            "routine.deleted",
            principal_id=owner,
            outcome="success",
            details={"routine_id": routine_id},
            correlation_id=routine_id,
        )
        # 能力阶段：删例程即取消其待触发作业（触发作业本身遇已删例程会断链）。
        _cancel_routine_fire(request, routine_id)
        return {"deleted": True, "routine_id": routine_id}

    @router.post("/{routine_id}/skip-next")
    def skip_next(routine_id: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        """E6 501: skip the next scheduled fire once."""
        owner = _require_root(viewer)
        routine = _require_routine(routine_id, viewer)
        from src.tasks.routines import e6_of
        merged = dict(e6_of(routine))
        merged["skip_next"] = True
        updated = _store().update_routine(routine_id, e6_json=json.dumps(merged, ensure_ascii=False))
        _audit("routine.skip_next", principal_id=owner, outcome="success",
               details={"routine_id": routine_id}, correlation_id=routine_id)
        return {"routine": updated, "skip_next": True}

    @router.get("/{routine_id}/share")
    def share_routine(routine_id: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        """E6 510: export a shareable definition (no secrets/owner)."""
        _require_root(viewer)
        r = _require_routine(routine_id, viewer)
        keys = ("name", "trigger_type", "schedule", "timezone", "action_kind", "action_text",
                "agent_bot", "window_start", "window_end", "auto_run", "cost_limit", "cost_period", "e6")
        return {"share": {"kind": "jarvis.routine.share.v1",
                          **{k: r.get(k) for k in keys}}}

    @router.post("/import-share", status_code=201)
    def import_share(payload: RoutineImportShareRequest, request: Request = None,
                     viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        """E6 510: import a shared routine definition as a new routine."""
        _require_root(viewer)
        share = payload.share if payload.share else dict(payload.model_extra or {})
        if not isinstance(share, dict) or not isinstance(share.get("name"), str) \
                or not share["name"].strip():
            raise HTTPException(status_code=422, detail={"code": "bad_share", "message": "分享内容缺名字"})

        def _text(key: str, default: str = "") -> str:
            value = share.get(key)
            if value is None:
                return default
            if not isinstance(value, str):
                raise HTTPException(
                    status_code=422,
                    detail={"code": "bad_share", "message": f"分享内容 {key} 必须是文字"})
            return value

        auto_run = share.get("auto_run", True)
        if not isinstance(auto_run, bool):
            # bool("false") 此前读成自动执行，分享导入不许假值旗标。
            raise HTTPException(
                status_code=422,
                detail={"code": "bad_share", "message": "分享内容 auto_run 必须是 true/false"})
        try:
            create = RoutineCreateRequest(
                name=share["name"][:200],
                trigger_type=_text("trigger_type", "schedule"),
                schedule=_text("schedule"),
                timezone=_text("timezone", "Asia/Shanghai"),
                action_kind=_text("action_kind", "chat_message"),
                action_text=_text("action_text"),
                agent_bot=_text("agent_bot"),
                window_start=_text("window_start", DEFAULT_WINDOW_START),
                window_end=_text("window_end", DEFAULT_WINDOW_END),
                auto_run=auto_run,
                cost_limit=share.get("cost_limit"),
                cost_period=_text("cost_period", "day"),
                confirm_duplicate=True,
                e6=share.get("e6") if isinstance(share.get("e6"), dict) else {},
                space_id=payload.space_id,
            )
        except ValidationError:
            raise HTTPException(
                status_code=422,
                detail={"code": "bad_share", "message": "分享内容不合法"}) from None
        return create_routine(create, request, viewer)

    @router.post("/{routine_id}/webhook/revoke")
    def revoke_webhook(routine_id: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        """吊销 webhook 密钥（P3）：旧密钥立即失效，此后调用都 401。"""
        owner = _require_root(viewer)
        _require_routine(routine_id, viewer)
        try:
            routine = _store().revoke_webhook_secret(routine_id)
        except RoutineError as exc:
            raise _http_error(exc)
        _audit(
            "routine.webhook_revoked",
            principal_id=owner,
            outcome="success",
            details={"routine_id": routine_id},
            correlation_id=routine_id,
        )
        return {"revoked": True, "routine": routine}

    @router.post("/{routine_id}/webhook/rotate")
    def rotate_webhook(routine_id: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        """轮换 webhook 密钥（P3）：新密钥只返回一次明文，旧密钥立即失效。"""
        owner = _require_root(viewer)
        _require_routine(routine_id, viewer)
        try:
            result = _store().rotate_webhook_secret(routine_id)
        except RoutineError as exc:
            raise _http_error(exc)
        _audit(
            "routine.webhook_rotated",
            principal_id=owner,
            outcome="success",
            details={"routine_id": routine_id},
            correlation_id=routine_id,
        )
        return {
            "rotated": True,
            "routine": result["routine"],
            "webhook_secret": result["webhook_secret"],
        }

    @router.post("/{routine_id}/webhook")
    def webhook_trigger(
        routine_id: str,
        x_routine_secret: Optional[str] = Header(default=None),
        payload: Optional[Dict[str, Any]] = Body(default=None),
    ) -> Dict[str, Any]:
        """webhook 触发：不走人类登录，只认密钥。密钥错了 401 并记审计。

        payload 只作触发信号、不传入例程执行（webhook-check-b 如实
        标注 payload_received/payload_forwarded，绝不假装已投递
        内容）；404 不回吐未判定 routine_id，审计只认判定后 id。
        """
        routine = _store().get_routine(routine_id)
        if routine is None:
            raise HTTPException(
                status_code=404,
                detail={"code": "routine_not_found", "message": "例程不存在"},
            )
        judged_id = routine.get("routine_id")
        if type(judged_id) is not str or not judged_id:
            raise HTTPException(
                status_code=404,
                detail={"code": "routine_not_found", "message": "例程不存在"},
            )
        secret = (x_routine_secret or "").strip()
        if len(secret) > 512 or not secret or not _store().verify_webhook_secret(judged_id, secret):
            _audit(
                "routine.webhook_denied",
                principal_id="webhook",
                outcome="deny",
                details={"routine_id": judged_id},
                correlation_id=judged_id,
            )
            raise HTTPException(
                status_code=401,
                detail={"code": "bad_webhook_secret", "message": "webhook 密钥不对"},
            )
        if routine.get("enabled") is not True:
            raise HTTPException(
                status_code=409,
                detail={"code": "routine_disabled", "message": "例程已停用，webhook 不触发"},
            )
        payload_note = {"payload_received": payload is not None,
                        "payload_forwarded": False}
        if _store().get_paused_all():
            record = _store().record_run(
                routine_id=judged_id,
                trigger="webhook",
                reason="webhook 调用（已跳过：全局暂停）",
                status="skipped",
                result_text="到点但全局暂停，没执行，不补跑。",
                started_at=time.time(),
                ended_at=time.time(),
            )
            return {"run": record, **payload_note}
        record = RoutineRunner(_store()).run_once(
            routine, trigger="webhook", reason="webhook 调用"
        )
        return {"run": record, **payload_note}

    return router
