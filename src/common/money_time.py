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

import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from src.common.policy_value import epoch_us

_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)

# money-check 2026-12-27: exact bounded probes only.
# An int subclass __str__ formatted minor=1 as 999.00,
# a huge minor crashed int->str, secret/huge text was
# echoed in errors, and evil snapshot/money objects
# converted as if genuine.
_MAX_MINOR = 10 ** 36
_CURRENCY_TEXT = re.compile(r"^[A-Z]{3}$")
_ZONE_TEXT = re.compile(r"^[A-Za-z0-9_+\-/]{1,64}$")
_FORMATTED = re.compile(r"^([A-Z]{3}) (-?)(\d+)(?:\.(\d+))?$")


def _minor_ok(value) -> bool:
    return type(value) is int and abs(value) <= _MAX_MINOR


def _currency_fact(value) -> str:
    return value if type(value) is str and _CURRENCY_TEXT.match(value) else ""


def _formatted_ok(formatted, minor, currency) -> bool:
    if type(formatted) is not str or len(formatted) > 64:
        return False
    m = _FORMATTED.match(formatted)
    if not m or m.group(1) != currency:
        return False
    if (m.group(2) == "-") != (minor < 0):
        return False
    digits = (m.group(3) + (m.group(4) or "")).lstrip("0") or "0"
    return digits == (str(abs(minor)).lstrip("0") or "0")


def _echo(value) -> str:
    """Bounded safe error echo; secret/huge text neutral."""
    if type(value) is str and len(value) <= 64:
        from .session_value import secret_shaped_text
        if not secret_shaped_text(value) and all(
                32 <= ord(ch) < 127 for ch in value):
            return repr(value)
    return "'<redacted>'"


def _judge(method: str, params: dict) -> dict:
    from src.dual_engine import money_time_judgement as contract
    from src.dual_engine.money_time_judgement import (
        MoneyTimeRefusalError,
    )

    try:
        return contract.judge(method, contract.GLOBAL_SPACE, params)
    except MoneyTimeRefusalError as exc:
        raise ValueError(str(exc)) from exc


_epoch_us = epoch_us


@dataclass(frozen=True)
class Money:
    minor: int
    currency: str

    def __post_init__(self) -> None:
        is_int = _minor_ok(self.minor)
        currency = _currency_fact(self.currency)
        verdict = _judge("validate_money", {
            "minor_is_int": is_int,
            "minor": str(self.minor) if is_int else "0",
            "currency": currency,
        })
        formatted = verdict.get("formatted") \
            if type(verdict) is dict else None
        if not _formatted_ok(formatted, self.minor, currency):
            raise ValueError("money verdict mismatch")
        object.__setattr__(self, "_formatted", formatted)

    def format(self) -> str:
        # Tampered frozen fields must not present the
        # cached format of a different amount.
        if not _minor_ok(self.minor) \
                or not _currency_fact(self.currency) \
                or not _formatted_ok(
                    getattr(self, "_formatted", None),
                    self.minor, self.currency):
            raise ValueError("money verdict mismatch")
        return self._formatted


def _probe_utc(text) -> tuple[str, int | None]:
    """ISO 解析探针：只报状态与 epoch us，接受判定在 TS。"""
    if type(text) is not str or len(text) > 64 or not text.strip():
        return "required" if type(text) is str and not text.strip() \
            and len(text) <= 64 else "bad", None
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
            raise ValueError(f"bad timestamp: {_echo(text)}") from exc
        raise
    judged_us = verdict.get("epoch_us") \
        if type(verdict) is dict else None
    if type(judged_us) is not int or judged_us != epoch_us:
        raise ValueError("timestamp verdict mismatch")
    return _EPOCH + timedelta(microseconds=judged_us)


def format_in_zone(dt_utc: datetime, zone_name: str) -> str:
    has_tz = type(dt_utc) is datetime and dt_utc.tzinfo is not None
    zone = None
    local_text = ""
    zone_fact = zone_name if type(zone_name) is str \
        and _ZONE_TEXT.match(zone_name) else ""
    if has_tz and zone_fact:
        try:
            zone = ZoneInfo(zone_fact)
        except (ZoneInfoNotFoundError, ValueError, TypeError):
            zone = None
        if zone is not None:
            try:
                local_text = dt_utc.astimezone(zone).strftime(
                    "%Y-%m-%d %H:%M:%S")
            except OverflowError:
                # Extreme stamp shifted out of the
                # representable range by the zone (a26).
                raise ValueError(
                    "timestamp out of range in zone") from None
    try:
        verdict = _judge("format_zone", {
            "has_tz": has_tz,
            "zone_known": zone is not None,
            "local_text": local_text,
            "zone_name": zone_fact,
        })
    except ValueError as exc:
        if has_tz and zone is None:
            raise ValueError(
                f"unknown IANA zone: {_echo(zone_name)}") from exc
        raise
    formatted = verdict.get("formatted") \
        if type(verdict) is dict else None
    if formatted != f"{local_text} {zone_fact}":
        raise ValueError("zone verdict mismatch")
    return formatted


def _probe_rate(value) -> tuple[bool, str]:
    """Rate probe: exact types only, typed fact for TS.

    A float rate was accepted despite the no-float-money
    rule, ``Decimal(str(...))`` coerced junk containers,
    and a huge int crashed on the int->str digit limit
    (exchange-sweep 2026-12-26). Only str/int/Decimal
    (never bool/float) are exact rate facts. Exact
    types and bounded exponent (money-check
    2026-12-27): subclasses and Decimal 1e999999
    passed the probe.
    """
    if type(value) not in (str, int, Decimal):
        return False, ""
    if type(value) is int:
        if abs(value) > 10 ** 18:
            return False, ""
        text = str(value)
    elif type(value) is Decimal:
        if not value.is_finite() \
                or len(value.as_tuple().digits) > 64 \
                or abs(value.adjusted()) > 30:
            return False, ""
        text = str(value)
    else:
        if len(value) > 64:
            return False, ""
        text = value.strip()
        if not text or "_" in text or not text.isascii():
            return False, ""
    if len(text) > 64:
        return False, ""
    try:
        rate = Decimal(text)
    except InvalidOperation:
        return False, ""
    if not rate.is_finite() or abs(rate.adjusted()) > 30:
        return False, ""
    return True, str(rate)


def convert_money(money: Money, to_currency: str, snapshot: dict, *,
                  now_utc: str, max_age_seconds: int) -> Money:
    """按汇率快照换算；快照须带来源+时刻且未过期，否则拒绝。"""
    # Exact shapes only (money-check 2026-12-27): an
    # evil dict snapshot / duck money object converted
    # as genuine, and a secret-shaped source counted
    # as provenance.
    if type(money) is not Money or not _minor_ok(money.minor) \
            or not _currency_fact(money.currency):
        raise ValueError("money required")
    money.format()
    snap = snapshot if type(snapshot) is dict else {}
    as_of = snap.get("as_of_utc")
    as_of_state, as_of_us = _probe_utc(as_of)
    now_state, now_us = _probe_utc(now_utc)
    rate_ok, rate_text = _probe_rate(snap.get("rate"))
    # Bounded plain-text provenance only
    # (exchange-check 2026-12-27): bidi/control/
    # surrogate or huge-padded source counted.
    from .exchange_value import fx_source_ok
    has_source = fx_source_ok(snap.get("source"))
    snap_from = _currency_fact(snap.get("from"))
    snap_to = _currency_fact(snap.get("to"))
    try:
        verdict = _judge("convert", {
            "minor": str(money.minor),
            "from_currency": money.currency,
            "to_currency": _currency_fact(to_currency),
            "snapshot_from": snap_from,
            "snapshot_to": snap_to,
            "has_source": has_source,
            "as_of_state": as_of_state, "as_of_us": as_of_us,
            "now_state": now_state, "now_us": now_us,
            "max_age_seconds": max_age_seconds
            if type(max_age_seconds) is int else -1,
            "rate_parse_ok": rate_ok, "rate": rate_text,
        })
    except ValueError as exc:
        if str(exc) == "bad timestamp":
            bad = as_of if as_of_state == "bad" else now_utc
            raise ValueError(
                f"bad timestamp: {_echo(bad)}") from exc
        raise
    if type(verdict) is not dict:
        raise ValueError("convert verdict mismatch")
    minor_text = verdict.get("minor")
    currency = verdict.get("currency")
    if type(minor_text) is not str or len(minor_text) > 40 \
            or not re.fullmatch(r"-?\d+", minor_text) \
            or currency != _currency_fact(to_currency) \
            or not currency:
        raise ValueError("convert verdict mismatch")
    converted = Money(minor=int(minor_text), currency=currency)
    if not _formatted_ok(verdict.get("formatted"),
                         converted.minor, converted.currency):
        raise ValueError("convert verdict mismatch")
    return converted
