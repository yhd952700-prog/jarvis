"""生活簇 HTTP 面（2026-12-23）：src/life 六薄切片的网关入口。

旅行台账、购物手动比价、家庭预算、健康提醒、学习卡、关怀提醒。
存量权威不重造：预算只读 finance_ledger 唯一账本（本面不记账）、
健康汇总仍归 health_summary、提醒呈现归既有提醒权威。

Space 隔离 fail-closed：每端点必带 space_id，服务端验成员
（space_guard.require_space_context 单权威，非成员中性 404）；
写端点另须写角色。健康端点 Owner 专属：非 Owner 主体（含 Bot
主体与普通成员）一律 403，Bot 不可读恒守（挂载时 main.py 另加
人类主权闸门，Bot 令牌进不来）；kind 白名单拒诊断。
booking_placed/order_placed/auto_scraped/bot_readable/
sent_externally 恒 False：不预订、不下单、不爬电商、不外发。
"""
from __future__ import annotations

from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from pydantic import BaseModel, Field

from ..company_space import SPACE_WRITE_ROLES
from ..life import care, health_remind, household, shopping, study, trips
from ..life._common import LifeError
from .account_context import (
    AccountContext,
    require_account_principal,
    require_write_account_principal,
)
from .idempotency import idempotent_response
from .space_guard import require_space_context

router = APIRouter(prefix="/v1/life", tags=["life"])


def _call(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except LifeError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


def _read_gate(ctx: AccountContext, space_id: str) -> str:
    require_space_context(ctx, space_id)
    return space_id


def _write_gate(ctx: AccountContext, space_id: str) -> str:
    require_space_context(ctx, space_id, SPACE_WRITE_ROLES)
    return space_id


def _owner_gate(ctx: AccountContext, space_id: str,
                write: bool = False) -> str:
    """健康面：先验 Space 成员（非成员中性 404），再验 Owner 本人。

    Bot 主体与普通成员即使是 Space 成员也拒绝——健康数据 Bot
    不可读、成员不可读，只有 Owner 本人。
    """
    require_space_context(
        ctx, space_id, SPACE_WRITE_ROLES if write else None)
    if not ctx.is_owner:
        raise HTTPException(
            status_code=403,
            detail="健康提醒仅 Owner 本人可访问，Bot/成员不可读")
    return space_id


class SpaceIn(BaseModel):
    space_id: str = Field(min_length=1, max_length=128)


def _today(value: Optional[str]) -> str:
    return value or date.today().isoformat()


# ---------------------------------------------------------------- 旅行

class TripIn(SpaceIn):
    title: str = Field(min_length=1, max_length=200)
    start: str = Field(min_length=10, max_length=10)
    end: str = Field(min_length=10, max_length=10)
    destination: str = Field(default="", max_length=100)


class TripItemIn(SpaceIn):
    kind: str = Field(min_length=1, max_length=20)
    title: str = Field(min_length=1, max_length=200)
    start: str = Field(min_length=10, max_length=32)
    end: str = Field(min_length=10, max_length=32)
    cost: str = Field(default="0", max_length=32)
    currency: str = Field(default="CNY", min_length=3, max_length=3)
    booked_ref: str = Field(default="", max_length=100)


@router.get("/trips")
def list_trips(space_id: str = Query(min_length=1, max_length=128),
               ctx: AccountContext = Depends(require_account_principal)):
    return _call(trips.list_trips, space_id=_read_gate(ctx, space_id))


@router.post("/trips", status_code=201)
def create_trip(body: TripIn,
                ctx: AccountContext = Depends(
                    require_write_account_principal),
                idempotency_key: Optional[str] = Header(
                    None, alias="Idempotency-Key")):
    """建旅行（Idempotency-Key 同键同体只建一份，回放原旅行）。"""
    space = _write_gate(ctx, body.space_id)

    def _do():
        return {"trip": _call(trips.create_trip, space_id=space,
                              title=body.title, start=body.start,
                              end=body.end,
                              destination=body.destination),
                "booking_placed": False}

    return idempotent_response(
        ctx.principal, idempotency_key, "POST", "/v1/life/trips",
        body.model_dump(mode="json"), 201, _do)


@router.post("/trips/{trip_id}/items", status_code=201)
def add_trip_item(trip_id: str, body: TripItemIn,
                  ctx: AccountContext = Depends(
                      require_write_account_principal),
                  idempotency_key: Optional[str] = Header(
                      None, alias="Idempotency-Key")):
    """加旅行项（Idempotency-Key 同键同体只加一项，费用不重复计）。"""
    space = _write_gate(ctx, body.space_id)

    def _do():
        return {"item": _call(trips.add_item, space_id=space,
                              trip_id=trip_id, kind=body.kind,
                              title=body.title, start=body.start,
                              end=body.end, cost=body.cost,
                              currency=body.currency,
                              booked_ref=body.booked_ref),
                "booking_placed": False}

    return idempotent_response(
        ctx.principal, idempotency_key, "POST",
        f"/v1/life/trips/{trip_id}/items",
        body.model_dump(mode="json"), 201, _do)


@router.get("/trips/{trip_id}/summary")
def trip_summary(trip_id: str,
                 space_id: str = Query(min_length=1, max_length=128),
                 ctx: AccountContext = Depends(
                     require_account_principal)):
    space = _read_gate(ctx, space_id)
    return _call(trips.trip_summary, space_id=space, trip_id=trip_id)


# ------------------------------------------------------------ 购物比价

class LifeOfferIn(SpaceIn):
    item: str = Field(min_length=1, max_length=200)
    merchant: str = Field(min_length=1, max_length=200)
    price: str = Field(min_length=1, max_length=32)
    shipping: str = Field(default="0", max_length=32)
    qty: int = Field(default=1, ge=1, le=100000)
    currency: str = Field(default="CNY", min_length=3, max_length=3)
    source: str = Field(min_length=1, max_length=200)
    recorded_at: str = Field(min_length=10, max_length=10)


@router.post("/shopping/offers", status_code=201)
def add_offer(body: LifeOfferIn,
              ctx: AccountContext = Depends(
                  require_write_account_principal)):
    """只收人工录入报价（来源+日期必填）；无爬电商路径。"""
    space = _write_gate(ctx, body.space_id)
    return {"offer": _call(shopping.add_offer, space_id=space,
                           item=body.item, merchant=body.merchant,
                           price=body.price, shipping=body.shipping,
                           qty=body.qty, currency=body.currency,
                           source=body.source,
                           recorded_at=body.recorded_at),
            "auto_scraped": False, "order_placed": False}


@router.get("/shopping/compare")
def compare_offers(item: str = Query(min_length=1, max_length=200),
                   space_id: str = Query(min_length=1, max_length=128),
                   currency: str = Query(default="CNY", min_length=3,
                                         max_length=3),
                   today: Optional[str] = Query(default=None,
                                                max_length=10),
                   ctx: AccountContext = Depends(
                       require_account_principal)):
    space = _read_gate(ctx, space_id)
    return _call(shopping.compare, space_id=space, item=item,
                 currency=currency, today=_today(today))


# ------------------------------------------------------------ 家庭预算

class BudgetIn(SpaceIn):
    account: str = Field(min_length=1, max_length=200)
    month: str = Field(min_length=7, max_length=7)
    cap: str = Field(min_length=1, max_length=32)


@router.post("/household/budget", status_code=201)
def set_budget(body: BudgetIn,
               ctx: AccountContext = Depends(
                   require_write_account_principal)):
    """只设预算上限；实际数读 finance_ledger 唯一账本，不另建账。"""
    space = _write_gate(ctx, body.space_id)
    return {"budget": _call(household.set_budget, space_id=space,
                            account=body.account, month=body.month,
                            cap=body.cap)}


@router.get("/household/report")
def household_report(month: str = Query(min_length=7, max_length=7),
                     space_id: str = Query(min_length=1, max_length=128),
                     ctx: AccountContext = Depends(
                         require_account_principal)):
    space = _read_gate(ctx, space_id)
    return _call(household.monthly_report, space_id=space, month=month)


# ------------------------------------------------- 健康提醒（Owner 专属）

class HealthScheduleIn(SpaceIn):
    label: str = Field(min_length=1, max_length=200)
    kind: str = Field(min_length=1, max_length=20)
    times: List[str] = Field(min_length=1, max_length=24)
    weekdays: Optional[List[int]] = Field(default=None, max_length=7)


class HealthAckIn(SpaceIn):
    schedule_id: str = Field(min_length=1, max_length=64)
    day: str = Field(min_length=10, max_length=10)
    time: str = Field(min_length=5, max_length=5)


@router.get("/health/schedules")
def list_health_schedules(
        space_id: str = Query(min_length=1, max_length=128),
        ctx: AccountContext = Depends(require_account_principal)):
    space = _owner_gate(ctx, space_id)
    return _call(health_remind.list_schedules, space_id=space)


@router.post("/health/schedules", status_code=201)
def add_health_schedule(body: HealthScheduleIn,
                        ctx: AccountContext = Depends(
                            require_write_account_principal)):
    """kind 白名单（medication/checkup/habit）；不诊断、不给用药建议。"""
    space = _owner_gate(ctx, body.space_id, write=True)
    return {"schedule": _call(health_remind.add_schedule, space_id=space,
                              label=body.label, kind=body.kind,
                              times=body.times, weekdays=body.weekdays),
            "bot_readable": False, "sent_externally": False}


@router.get("/health/due")
def health_due(space_id: str = Query(min_length=1, max_length=128),
               day: Optional[str] = Query(default=None, max_length=10),
               ctx: AccountContext = Depends(require_account_principal)):
    space = _owner_gate(ctx, space_id)
    return _call(health_remind.due_on, space_id=space, day=_today(day))


@router.post("/health/ack")
def health_ack(body: HealthAckIn,
               ctx: AccountContext = Depends(
                   require_write_account_principal)):
    space = _owner_gate(ctx, body.space_id, write=True)
    return {"ack": _call(health_remind.ack, space_id=space,
                         schedule_id=body.schedule_id, day=body.day,
                         time=body.time),
            "bot_readable": False, "sent_externally": False}


@router.delete("/health")
def delete_health(space_id: str = Query(min_length=1, max_length=128),
                  ctx: AccountContext = Depends(
                      require_write_account_principal)):
    space = _owner_gate(ctx, space_id, write=True)
    return {"deleted": _call(health_remind.delete_all, space_id=space),
            "bot_readable": False}


# ---------------------------------------------------------------- 学习

class CardIn(SpaceIn):
    deck: str = Field(min_length=1, max_length=100)
    front: str = Field(min_length=1, max_length=1000)
    back: str = Field(min_length=1, max_length=1000)
    today: Optional[str] = Field(default=None, max_length=10)


class GradeIn(SpaceIn):
    quality: int = Field(ge=0, le=5)
    today: Optional[str] = Field(default=None, max_length=10)


@router.post("/study/cards", status_code=201)
def add_card(body: CardIn,
             ctx: AccountContext = Depends(
                 require_write_account_principal),
             idempotency_key: Optional[str] = Header(
                 None, alias="Idempotency-Key")):
    """加学习卡（Idempotency-Key 同键同体只加一张，回放原卡）。"""
    space = _write_gate(ctx, body.space_id)

    def _do():
        return {"card": _call(study.add_card, space_id=space,
                              deck=body.deck, front=body.front,
                              back=body.back,
                              today=_today(body.today))}

    return idempotent_response(
        ctx.principal, idempotency_key, "POST", "/v1/life/study/cards",
        body.model_dump(mode="json"), 201, _do)


@router.get("/study/due")
def study_due(space_id: str = Query(min_length=1, max_length=128),
              today: Optional[str] = Query(default=None, max_length=10),
              ctx: AccountContext = Depends(require_account_principal)):
    space = _read_gate(ctx, space_id)
    cards = _call(study.due_queue, space_id=space, today=_today(today))
    return {"cards": cards, "count": len(cards)}


@router.post("/study/cards/{card_id}/grade")
def grade_card(card_id: str, body: GradeIn,
               ctx: AccountContext = Depends(
                   require_write_account_principal)):
    space = _write_gate(ctx, body.space_id)
    return {"card": _call(study.grade, space_id=space, card_id=card_id,
                          quality=body.quality, today=_today(body.today))}


# ---------------------------------------------------------------- 关怀

class PersonIn(SpaceIn):
    name: str = Field(min_length=1, max_length=100)
    relation: str = Field(default="", max_length=50)
    birthday: str = Field(default="", max_length=10)
    anniversary: str = Field(default="", max_length=10)
    last_contacted: str = Field(default="", max_length=10)
    stale_days: int = Field(default=90, ge=1, le=3650)
    min_interval_days: int = Field(default=14, ge=0, le=3650)


class TodayIn(SpaceIn):
    today: Optional[str] = Field(default=None, max_length=10)


@router.get("/care/people")
def list_care_people(space_id: str = Query(min_length=1, max_length=128),
                     ctx: AccountContext = Depends(
                         require_account_principal)):
    space = _read_gate(ctx, space_id)
    return _call(care.list_people, space_id=space)


@router.post("/care/people", status_code=201)
def add_care_person(body: PersonIn,
                    ctx: AccountContext = Depends(
                        require_write_account_principal),
                    idempotency_key: Optional[str] = Header(
                        None, alias="Idempotency-Key")):
    """加关怀人（Idempotency-Key 同键同体只加一位，回放原记录）。"""
    space = _write_gate(ctx, body.space_id)

    def _do():
        return {"person": _call(care.add_person, space_id=space,
                                name=body.name, relation=body.relation,
                                birthday=body.birthday,
                                anniversary=body.anniversary,
                                last_contacted=body.last_contacted,
                                stale_days=body.stale_days,
                                min_interval_days=body.min_interval_days),
                "sent_externally": False}

    return idempotent_response(
        ctx.principal, idempotency_key, "POST", "/v1/life/care/people",
        body.model_dump(mode="json"), 201, _do)


@router.get("/care/due")
def care_due(space_id: str = Query(min_length=1, max_length=128),
             today: Optional[str] = Query(default=None, max_length=10),
             lead_days: int = Query(default=7, ge=0, le=365),
             ctx: AccountContext = Depends(require_account_principal)):
    space = _read_gate(ctx, space_id)
    return _call(care.due, space_id=space, today=_today(today),
                 lead_days=lead_days)


@router.post("/care/people/{person_id}/reminded")
def care_reminded(person_id: str, body: TodayIn,
                  ctx: AccountContext = Depends(
                      require_write_account_principal)):
    space = _write_gate(ctx, body.space_id)
    return {"person": _call(care.mark_reminded, space_id=space,
                            person_id=person_id, today=_today(body.today)),
            "sent_externally": False}


@router.post("/care/people/{person_id}/contacted")
def care_contacted(person_id: str, body: TodayIn,
                   ctx: AccountContext = Depends(
                       require_write_account_principal)):
    space = _write_gate(ctx, body.space_id)
    return {"person": _call(care.mark_contacted, space_id=space,
                            person_id=person_id, today=_today(body.today)),
            "sent_externally": False}
