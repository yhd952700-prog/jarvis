"""时区与货币规则层（技术20 T20，2026-12-23）。

裁定 B+C：平台 zoneinfo（标准库）+ IANA tzdb（公有领域）；
Babel（BSD-3）只在第二语言立项时与 i18n 一并 E；Dinero.js F；
实时汇率数据源 H 须 Hughes 批准。规则先行不引重库：
存储一律 UTC 时刻 + IANA 时区名，绝不存本地裸时间；金额一律
整数最小单位 + ISO 4217 币种码，绝不用浮点；汇率只接受带
来源与时刻的快照，过期/无来源一律拒绝（fail-closed）。
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import ROUND_HALF_EVEN, Decimal, InvalidOperation
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

# ISO 4217 小数位（常用币种子集；未知币种拒绝，不猜指数）
_CURRENCY_EXPONENT = {
    "USD": 2, "CNY": 2, "EUR": 2, "GBP": 2, "HKD": 2, "SGD": 2,
    "MYR": 2, "AUD": 2, "CAD": 2, "CHF": 2, "INR": 2, "THB": 2,
    "JPY": 0, "KRW": 0, "VND": 0, "IDR": 0,
    "KWD": 3, "BHD": 3, "OMR": 3,
}


@dataclass(frozen=True)
class Money:
    minor: int
    currency: str

    def __post_init__(self) -> None:
        if not isinstance(self.minor, int) or isinstance(self.minor, bool):
            raise ValueError("minor must be int (no float money)")
        if self.currency not in _CURRENCY_EXPONENT:
            raise ValueError(f"unknown currency: {self.currency!r}")

    def format(self) -> str:
        exp = _CURRENCY_EXPONENT[self.currency]
        sign = "-" if self.minor < 0 else ""
        digits = str(abs(self.minor)).rjust(exp + 1, "0")
        if exp == 0:
            return f"{self.currency} {sign}{digits}"
        return f"{self.currency} {sign}{digits[:-exp]}.{digits[-exp:]}"


def parse_utc(text: str) -> datetime:
    """只接受带 Z 或显式偏移的时刻；裸本地时间拒绝。"""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("timestamp required")
    raw = text.strip()
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"bad timestamp: {text!r}") from exc
    if dt.tzinfo is None:
        raise ValueError("naive local time rejected; store UTC")
    return dt.astimezone(timezone.utc)


def format_in_zone(dt_utc: datetime, zone_name: str) -> str:
    if dt_utc.tzinfo is None:
        raise ValueError("naive datetime rejected")
    try:
        zone = ZoneInfo(zone_name)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ValueError(f"unknown IANA zone: {zone_name!r}") from exc
    local = dt_utc.astimezone(zone)
    return local.strftime("%Y-%m-%d %H:%M:%S") + f" {zone_name}"


def convert_money(money: Money, to_currency: str, snapshot: dict, *,
                  now_utc: str, max_age_seconds: int) -> Money:
    """按汇率快照换算；快照须带来源+时刻且未过期，否则拒绝。"""
    if to_currency not in _CURRENCY_EXPONENT:
        raise ValueError(f"unknown currency: {to_currency!r}")
    if snapshot.get("from") != money.currency or snapshot.get("to") != to_currency:
        raise ValueError("snapshot currency pair mismatch")
    if not str(snapshot.get("source") or "").strip():
        raise ValueError("fx snapshot source required")
    as_of = parse_utc(str(snapshot.get("as_of_utc") or ""))
    now = parse_utc(now_utc)
    age = (now - as_of).total_seconds()
    if age < 0 or age > max_age_seconds:
        raise ValueError("fx snapshot stale or from future")
    try:
        rate = Decimal(str(snapshot.get("rate")))
    except InvalidOperation as exc:
        raise ValueError("bad fx rate") from exc
    if rate <= 0:
        raise ValueError("fx rate must be positive")
    exp_from = _CURRENCY_EXPONENT[money.currency]
    exp_to = _CURRENCY_EXPONENT[to_currency]
    major = Decimal(money.minor) / (Decimal(10) ** exp_from)
    minor_to = (major * rate * (Decimal(10) ** exp_to)).quantize(
        Decimal(1), rounding=ROUND_HALF_EVEN)
    return Money(minor=int(minor_to), currency=to_currency)
