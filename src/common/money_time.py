"""时区与货币规则层适配器（技术20 T20，2026-12-23）。

裁定 B+C：平台 zoneinfo（标准库）+ IANA tzdb（公有领域）；
Babel（BSD-3）只在第二语言立项时与 i18n 一并 E；Dinero.js F；
实时汇率数据源 H 须 Hughes 批准。规则先行不引重库：
存储一律 UTC 时刻 + IANA 时区名，绝不存本地裸时间；金额一律
整数最小单位 + ISO 4217 币种码，绝不用浮点；汇率只接受带
来源与时刻的快照，过期/无来源一律拒绝（fail-closed）。

双引擎 316A：币种指数、金额校验/格式、时刻接受、时区展示
接受、汇率换算半偶舍入判定唯一权威在 TS 核心
sidecar/src/money-time-judgement.ts（IPC money.time，
global_legacy 信封），本模块只提取 typed facts（布尔、
epoch us、币种码、minor/rate 十进制串）——时刻/时区原文与
汇率来源不进 IPC。ISO 解析、zoneinfo 转换、Decimal 解析留
Python；核心不可用 fail-closed 抛错，绝不本地伪造判定。
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


def _judge(method: str, params: dict) -> dict:
    from src.dual_engine import money_time_judgement as contract
    from src.dual_engine.money_time_judgement import (
        MoneyTimeRefusalError,
    )

    try:
        return contract.judge(method, contract.GLOBAL_SPACE, params)
    except MoneyTimeRefusalError as exc:
        raise ValueError(str(exc)) from exc


def _epoch_us(value: datetime) -> int:
    delta = value.astimezone(timezone.utc) - _EPOCH
    return (delta.days * 86400 + delta.seconds) * 1000000 \
        + delta.microseconds


@dataclass(frozen=True)
class Money:
    minor: int
    currency: str

    def __post_init__(self) -> None:
        is_int = isinstance(self.minor, int) \
            and not isinstance(self.minor, bool)
        verdict = _judge("validate_money", {
            "minor_is_int": is_int,
            "minor": str(self.minor) if is_int else "0",
            "currency": self.currency
            if isinstance(self.currency, str) else "",
        })
        object.__setattr__(self, "_formatted",
                           verdict["formatted"])

    def format(self) -> str:
        return self._formatted


def _probe_utc(text) -> tuple[str, int | None]:
    """ISO 解析探针：只报状态与 epoch us，接受判定在 TS。"""
    if not isinstance(text, str) or not text.strip():
        return "required", None
    raw = text.strip()
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return "bad", None
    if dt.tzinfo is None:
        return "naive", None
    return "ok", _epoch_us(dt)


def parse_utc(text: str) -> datetime:
    """只接受带 Z 或显式偏移的时刻；裸本地时间拒绝。"""
    state, epoch_us = _probe_utc(text)
    try:
        verdict = _judge("parse_utc", {
            "state": state, "epoch_us": epoch_us})
    except ValueError as exc:
        # 旧口径错误文案带原文（原文不进 IPC，本地补回）
        if state == "bad":
            raise ValueError(f"bad timestamp: {text!r}") from exc
        raise
    return _EPOCH + timedelta(
        microseconds=int(verdict["epoch_us"]))


def format_in_zone(dt_utc: datetime, zone_name: str) -> str:
    has_tz = dt_utc.tzinfo is not None
    zone = None
    local_text = ""
    if has_tz:
        try:
            zone = ZoneInfo(zone_name)
        except (ZoneInfoNotFoundError, ValueError, TypeError):
            zone = None
        if zone is not None:
            local_text = dt_utc.astimezone(zone).strftime(
                "%Y-%m-%d %H:%M:%S")
    try:
        verdict = _judge("format_zone", {
            "has_tz": has_tz,
            "zone_known": zone is not None,
            "local_text": local_text,
            "zone_name": zone_name
            if isinstance(zone_name, str) else "",
        })
    except ValueError as exc:
        if has_tz and zone is None:
            raise ValueError(
                f"unknown IANA zone: {zone_name!r}") from exc
        raise
    return verdict["formatted"]


def _probe_rate(value) -> tuple[bool, str]:
    """Rate probe: exact types only, typed fact for TS.

    A float rate was accepted despite the no-float-money
    rule, ``Decimal(str(...))`` coerced junk containers,
    and a huge int crashed on the int->str digit limit
    (exchange-sweep 2026-12-26). Only str/int/Decimal
    (never bool/float) are exact rate facts.
    """
    if isinstance(value, bool) or not isinstance(
            value, (str, int, Decimal)):
        return False, ""
    if isinstance(value, int):
        if abs(value) > 10 ** 18:
            return False, ""
        text = str(value)
    elif isinstance(value, Decimal):
        if not value.is_finite():
            return False, ""
        text = str(value)
    else:
        text = value.strip()
        if not text or "_" in text:
            return False, ""
    if len(text) > 64:
        return False, ""
    try:
        rate = Decimal(text)
    except InvalidOperation:
        return False, ""
    if not rate.is_finite():
        return False, ""
    return True, str(rate)


def convert_money(money: Money, to_currency: str, snapshot: dict, *,
                  now_utc: str, max_age_seconds: int) -> Money:
    """按汇率快照换算；快照须带来源+时刻且未过期，否则拒绝。"""
    # Non-dict snapshot crashed AttributeError; non-text
    # source/from/to/as_of passed by str() coercion. Probe
    # reports empty facts and the TS core refuses.
    snap = snapshot if isinstance(snapshot, dict) else {}
    as_of = snap.get("as_of_utc")
    as_of_state, as_of_us = _probe_utc(
        as_of if isinstance(as_of, str) else "")
    now_state, now_us = _probe_utc(now_utc)
    rate_ok, rate_text = _probe_rate(snap.get("rate"))
    source = snap.get("source")
    snap_from = snap.get("from")
    snap_to = snap.get("to")
    try:
        verdict = _judge("convert", {
            "minor": str(money.minor),
            "from_currency": money.currency,
            "to_currency": to_currency
            if isinstance(to_currency, str) else "",
            "snapshot_from": snap_from
            if isinstance(snap_from, str) else "",
            "snapshot_to": snap_to
            if isinstance(snap_to, str) else "",
            "has_source": isinstance(source, str)
            and bool(source.strip()),
            "as_of_state": as_of_state, "as_of_us": as_of_us,
            "now_state": now_state, "now_us": now_us,
            "max_age_seconds": max_age_seconds
            if isinstance(max_age_seconds, int)
            and not isinstance(max_age_seconds, bool) else -1,
            "rate_parse_ok": rate_ok, "rate": rate_text,
        })
    except ValueError as exc:
        if str(exc) == "bad timestamp":
            bad = snap.get("as_of_utc") \
                if as_of_state == "bad" else now_utc
            raise ValueError(
                f"bad timestamp: {str(bad or '')!r}") from exc
        raise
    return Money(minor=int(verdict["minor"]),
                 currency=verdict["currency"])
