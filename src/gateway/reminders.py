"""提醒 HTTP API（5-10 主动提醒一期）。

提醒本身早已存在，不是在这里新造的：

* 存储：``ReminderStore``（SQLite ``reminders.db``，重启不丢）；
* 调度：``LocalScheduler``（SQLite ``local_scheduler.db``，同一份库，
  不是进程内内存态 —— 建提醒只入队不 ``run()`` 的断链已由
  ``scheduler_host`` 在网关进程内托管修好）；
* 投递：到点走托盘气泡 + 控制台出站队列（``reminder_notify``），
  错过的合并成摘要。

此前唯一的入口是聊天里的提醒工具与 ``python -m src.reminders`` 命令行，
操作台里看不到、建不了。本模块只补 HTTP 这一层：列表、创建、取消、
待确认投递（到点弹通知用）、确认、历史 —— 不另起调度器、不另起存储，
提醒仍是同一份 SQLite。

端点（全部走人类主权闸门，``principal`` 只取自令牌）：

* ``GET /v1/reminders`` —— 列表（含下次响的时间 ``run_at_local``）；
* ``POST /v1/reminders`` —— 创建：``{"text": "明天下午3点提醒我开会"}``
  （自然语言，与聊天工具同一解析器）或
  ``{"title": "开会", "run_at_local": "2026-11-13T15:00", "repeat": "once"}``
  （表单）；时间说不清时 422 + 追问，不猜；
* ``DELETE /v1/reminders/{reminder_id}`` —— 取消；
* ``GET /v1/reminders/pending`` —— 最近一条未确认的已响提醒（没有时
  ``{"pending": null}``），操作台每 30 秒轮询它，到点就弹通知；
* ``POST /v1/reminders/deliveries/{delivery_id}/ack`` —— 点「知道了」；
* ``GET /v1/reminders/deliveries?kind=history|missed`` —— 响过/错过的记录。

定时触发归 APScheduler、任务账本归 ``LocalScheduler``（2026-12-19
触发候选分片 B，Hughes 令等触发成熟代码装入）：APScheduler 只在
LocalScheduler 内做等间隔 tick 唤醒（内存 jobstore 一个 tick job，
不存提醒真相），SQLite 持久化 + 指数退避 + 死信仍是单一账本，
不是两套调度器抢同一批提醒；cron 计算仍归 croniter。
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from pydantic import BaseModel

from src._time import utc_now
from ..common.filter_value import enum_filter
from ..tasks.reminder_time import NeedsClarification, ReminderTimeUnavailable
from ..tasks.reminders import ReminderService, get_reminder_service
from .a2a import get_account_settings
from .idempotency import idempotent_response
from .policy import require_human_principal


def _account_tz(principal: str):
    """账号时区（设置里存的 IANA 名，默认 America/Tijuana）。

    提醒解析必须按这个时区读“明天早上 8 点”，而不是按上海硬编码
    （走查 F14）。名字非法/缺 tzdata 时返回 None，让服务层退回本机时区。
    """
    try:
        from zoneinfo import ZoneInfo

        name = str(get_account_settings(principal).get("timezone") or "").strip()
        return ZoneInfo(name) if name else None
    except Exception:  # noqa: BLE001 - 时区名非法时退回服务默认
        return None


router = APIRouter(prefix="/v1/reminders", tags=["reminders"])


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


class CreateReminderRequest(BaseModel):
    """两种创建方式二选一：自然语言 text，或表单 title + run_at_local。"""

    text: Optional[str] = None
    title: Optional[str] = None
    run_at_local: Optional[str] = None
    repeat: str = "once"
    lead_minutes: Optional[int] = None
    # 队列生产者接线: 显式 Space 归属(服务端验 membership; 不带=全局)
    space_id: Optional[str] = None


class UpdateReminderRequest(BaseModel):
    """两种改法二选一：自然语言 text，或表单 title/run_at_local/repeat。"""

    text: Optional[str] = None
    title: Optional[str] = None
    run_at_local: Optional[str] = None
    repeat: Optional[str] = None
    lead_minutes: Optional[int] = None


class AckRequest(BaseModel):
    ack_status: str = "seen"


class CloseDeliveryRequest(BaseModel):
    """提醒闭环（B 组）：做完了 / 再提醒我 / 不用了。

    没点就不算完：done 标记完成，snooze 按已有逻辑重排（默认 10 分钟），
    dismiss 只标记“不用了”、不再追问。复用已有提醒存储与服务方法，
    不另起状态机；错过的提醒不能 snooze（服务层原样返回 noop）。
    """

    action: str = "done"
    minutes: Optional[int] = None


def _service(request: Request) -> ReminderService:
    """提醒服务：优先用网关进程内托管的那份排程器（与触发同一连接）。"""
    host = getattr(request.app.state, "local_scheduler_host", None)
    scheduler = getattr(host, "scheduler", None) if host is not None else None
    if scheduler is not None:
        return get_reminder_service(scheduler=scheduler)
    return get_reminder_service()


def _is_root_principal(principal: str) -> bool:
    from .space_guard import principal_is_root

    return principal_is_root(principal)


def _allowed_space_ids(principal: str):
    """计数/投递列表的允许 Space 清单：root=None 不限域；成员=
    本人 membership 清单；判定故障 fail-closed 只剩无 Space 提醒。"""
    if _is_root_principal(principal):
        return None
    try:
        from src.company_space import get_company_space_store

        return [str(m.get("space_id") or "")
                for m in get_company_space_store().list_memberships(principal)]
    except Exception:  # noqa: BLE001 - fail-closed
        return []


def _reminder_space_ok(principal: str, record: Optional[Dict[str, Any]]) -> bool:
    from .space_guard import entity_space_member_ok

    if not record:
        return True
    return entity_space_member_ok(
        principal, record.get("space_id"),
        is_root=_is_root_principal(principal))


def _require_reminder_visible(service: ReminderService, principal: str,
                              reminder_id: str) -> None:
    """space-bound 提醒非成员中性 404（与不存在同形），零副作用：
    必须在任何改/删/确认动作之前调用。"""
    record = service.store.get(reminder_id, user_id=principal)
    if record is not None and not _reminder_space_ok(principal, record):
        raise HTTPException(
            status_code=404,
            detail={"code": "REMINDER_NOT_FOUND", "message": "没有这个提醒。"},
        )


def _require_delivery_visible(service: ReminderService, principal: str,
                              delivery_id: int) -> None:
    delivery = service.store.get_delivery(delivery_id, principal)
    if delivery is None:
        return
    record = service.store.get(
        str(delivery.get("reminder_id") or ""), user_id=principal)
    if record is not None and not _reminder_space_ok(principal, record):
        raise HTTPException(
            status_code=404,
            detail={"code": "REMINDER_DELIVERY_NOT_FOUND",
                    "message": "这条提醒已经确认过，或不存在。"},
        )


def _enrich(service: ReminderService, user_id: str, delivery: Dict[str, Any]) -> Dict[str, Any]:
    """投递记录本身不带标题，从提醒表里补；提醒已删时如实标注。"""
    item = dict(delivery)
    record = service.store.get(str(delivery.get("reminder_id") or ""), user_id=user_id)
    item["title"] = str(record["title"]) if record else "（已删除的提醒）"
    return item


@router.get("", response_model=None)
def list_reminders(
    request: Request,
    include_cancelled: bool = Query(default=False),
    principal: str = Depends(require_human_principal),
) -> Dict[str, Any]:
    service = _service(request)
    return {
        "reminders": [r for r in service.list(
            principal,
            include_cancelled=include_cancelled,
            tz=_account_tz(principal),
        ) if _reminder_space_ok(principal, r)],
    }


@router.post("", status_code=201, response_model=None)
def create_reminder(
    request: Request,
    body: CreateReminderRequest,
    principal: str = Depends(require_human_principal),
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
) -> Dict[str, Any]:
    """建提醒（Idempotency-Key 同键同体只建一条，回放原提醒）。"""
    return idempotent_response(
        principal, idempotency_key, "POST", "/v1/reminders",
        body.model_dump(), 201,
        lambda: _create_reminder_once(request, body, principal))


def _create_reminder_once(request: Request, body: CreateReminderRequest,
                          principal: str) -> Dict[str, Any]:
    service = _service(request)
    space_id = _validated_space_id(body.space_id, principal)
    text = (body.text or "").strip()
    title = (body.title or "").strip()
    try:
        if text:
            created = service.create(principal, text, tz=_account_tz(principal),
                                     space_id=space_id)
        elif title and (body.run_at_local or "").strip():
            created = service.create_explicit(
                principal,
                title=title,
                run_at_local=body.run_at_local or "",
                repeat=body.repeat,
                lead_minutes=body.lead_minutes or 0,
                tz=_account_tz(principal),
                space_id=space_id,
            )
        else:
            raise HTTPException(
                status_code=422,
                detail={
                    "code": "REMINDER_MISSING_INPUT",
                    "message": "请说一句提醒（例如“明天下午3点提醒我开会”），"
                    "或填标题和时间。",
                },
            )
    except ReminderTimeUnavailable as exc:
        raise HTTPException(
            status_code=503,
            detail={"code": exc.code, "message": str(exc)},
        ) from exc
    except NeedsClarification as exc:
        raise HTTPException(
            status_code=422,
            detail={"code": "REMINDER_NEEDS_CLARIFICATION", "message": exc.question},
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail={"code": "REMINDER_INVALID", "message": str(exc)},
        ) from exc
    return {"reminder": created}


@router.patch("/{reminder_id}", response_model=None)
def update_reminder(
    request: Request,
    reminder_id: str,
    body: UpdateReminderRequest,
    principal: str = Depends(require_human_principal),
) -> Dict[str, Any]:
    """改一条提醒的时间和/或内容（不用删了重建）。

    * ``text``：自然语言重说一遍（与创建同一解析器）；
    * ``title`` / ``run_at_local`` / ``repeat``：表单式，只改给出的字段。
    已响过/已取消的提醒不能改（服务层如实返回 noop），不存在的 404。
    """
    service = _service(request)
    _require_reminder_visible(service, principal, reminder_id)
    text = (body.text or "").strip()
    try:
        if text:
            result = service.update(principal, reminder_id, text, tz=_account_tz(principal))
        elif (
            body.title is not None
            or body.run_at_local is not None
            or body.repeat is not None
            or body.lead_minutes is not None
        ):
            result = service.update_explicit(
                principal,
                reminder_id,
                title=body.title,
                run_at_local=body.run_at_local,
                repeat=body.repeat,
                lead_minutes=body.lead_minutes,
                tz=_account_tz(principal),
            )
        else:
            raise HTTPException(
                status_code=422,
                detail={
                    "code": "REMINDER_MISSING_INPUT",
                    "message": "请说一句提醒，或填要改的标题、时间。",
                },
            )
    except ReminderTimeUnavailable as exc:
        raise HTTPException(
            status_code=503,
            detail={"code": exc.code, "message": str(exc)},
        ) from exc
    except NeedsClarification as exc:
        raise HTTPException(
            status_code=422,
            detail={"code": "REMINDER_NEEDS_CLARIFICATION", "message": exc.question},
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail={"code": "REMINDER_INVALID", "message": str(exc)},
        ) from exc
    if result.get("status") == "not_found":
        raise HTTPException(
            status_code=404,
            detail={"code": "REMINDER_NOT_FOUND", "message": "没有这个提醒。"},
        )
    if result.get("status") == "noop":
        raise HTTPException(
            status_code=409,
            detail={"code": "REMINDER_NOT_EDITABLE", "message": str(result.get("message") or "这条提醒现在不能改。")},
        )
    return result


@router.delete("/{reminder_id}", response_model=None)
def cancel_reminder(
    request: Request,
    reminder_id: str,
    principal: str = Depends(require_human_principal),
) -> Dict[str, Any]:
    service = _service(request)
    _require_reminder_visible(service, principal, reminder_id)
    result = service.cancel(principal, reminder_id)
    if result.get("status") == "not_found":
        raise HTTPException(
            status_code=404,
            detail={"code": "REMINDER_NOT_FOUND", "message": "没有这个提醒。"},
        )
    return result


@router.get("/pending", response_model=None)
def pending_reminder(
    request: Request,
    principal: str = Depends(require_human_principal),
) -> Dict[str, Any]:
    """最近一条未确认的已响提醒；没有时 pending 为 null（不是空对象）。

    F1：原 ``{"pending": ...}`` 形状保持不变，附加 ``counts`` 真值计数
    （待确认投递数 + 未到期提醒数，均由 store 现算，见
    ``ReminderStore.count_pending_ack`` / ``count_upcoming``）。
    """
    service = _service(request)
    allowed = _allowed_space_ids(principal)
    counts = {
        "pending_ack": service.store.count_pending_ack(
            principal, space_ids=allowed),
        "upcoming": service.store.count_upcoming(
            principal, space_ids=allowed),
    }
    delivery = service.store.latest_pending_ack(
        principal, space_ids=allowed)
    if delivery is None:
        return {"pending": None, "counts": counts}
    return {"pending": _enrich(service, principal, delivery), "counts": counts}


@router.post("/deliveries/{delivery_id}/ack", response_model=None)
def ack_delivery(
    request: Request,
    delivery_id: int,
    body: AckRequest,
    principal: str = Depends(require_human_principal),
) -> Dict[str, Any]:
    service = _service(request)
    _require_delivery_visible(service, principal, delivery_id)
    acked = service.store.ack_delivery(
        delivery_id, principal, body.ack_status, utc_now().isoformat()
    )
    if not acked:
        raise HTTPException(
            status_code=404,
            detail={"code": "REMINDER_DELIVERY_NOT_FOUND",
                    "message": "这条提醒已经确认过，或不存在。"},
        )
    return {"acked": True, "delivery_id": delivery_id}


@router.post("/deliveries/{delivery_id}/close", response_model=None)
def close_delivery(
    request: Request,
    delivery_id: int,
    body: CloseDeliveryRequest,
    principal: str = Depends(require_human_principal),
) -> Dict[str, Any]:
    """闭环一条已响提醒：done / snooze / dismiss（三选一）。

    ``ack`` 只记“知道了”，这里才是“这事完了”：done 走服务层完成，
    snooze 走服务层重排，dismiss 记 ack_status='dismissed'。
    已处理过的投递返回 404（与 ack 同口径）；错过的提醒 snooze 时
    服务层返回 noop，本端点如实透传，不谎称已重排。
    """
    action = str(body.action or "").strip().lower()
    if action not in ("done", "snooze", "dismiss"):
        raise HTTPException(
            status_code=422,
            detail={"code": "REMINDER_INVALID_CLOSE_ACTION",
                    "message": "action 只能是 done、snooze 或 dismiss。"},
        )
    service = _service(request)
    _require_delivery_visible(service, principal, delivery_id)
    if action == "done":
        result = service.done(principal, delivery_id=delivery_id)
        if result.get("status") in ("not_found", "noop"):
            # 已处理过（或汇总条目不能单独标记）：与 ack 同口径，404，不谎称又关了一次。
            raise HTTPException(
                status_code=404,
                detail={"code": "REMINDER_DELIVERY_NOT_FOUND",
                        "message": result.get("message") or "这条提醒已经确认过，或不存在。"},
            )
        closed = result.get("status") not in ("error",)
        return {"closed": bool(closed), "action": "done", "result": result}
    if action == "snooze":
        result = service.snooze(principal, delivery_id=delivery_id, minutes=body.minutes)
        if result.get("status") == "not_found":
            raise HTTPException(
                status_code=404,
                detail={"code": "REMINDER_DELIVERY_NOT_FOUND",
                        "message": "这条提醒已经确认过，或不存在。"},
            )
        closed = result.get("status") not in ("noop", "error")
        return {"closed": bool(closed), "action": "snooze", "result": result}
    acked = service.store.ack_delivery(
        delivery_id, principal, "dismissed", utc_now().isoformat()
    )
    if not acked:
        raise HTTPException(
            status_code=404,
            detail={"code": "REMINDER_DELIVERY_NOT_FOUND",
                    "message": "这条提醒已经确认过，或不存在。"},
        )
    return {"closed": True, "action": "dismiss", "result": {"status": "dismissed"}}


@router.get("/deliveries", response_model=None)
def list_deliveries(
    request: Request,
    kind: str = Query(default="history"),
    limit: int = Query(default=100, ge=1, le=500),
    principal: str = Depends(require_human_principal),
) -> Dict[str, Any]:
    service = _service(request)
    allowed = _allowed_space_ids(principal)
    try:
        kind = enum_filter(kind, ("history", "missed")) or "history"
    except ValueError:
        raise HTTPException(
            status_code=422,
            detail={"code": "REMINDER_INVALID_KIND",
                    "message": "kind 只能是 history 或 missed。"},
        )
    if kind == "missed":
        items = service.store.list_missed(
            principal, limit=limit, space_ids=allowed)
    else:
        items = service.store.list_history(
            principal, limit=limit, space_ids=allowed)
    return {
        "deliveries": [_enrich(service, principal, item) for item in items],
    }


__all__ = ["router"]
