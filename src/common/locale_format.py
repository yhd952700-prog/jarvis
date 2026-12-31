"""Localized date/number display via Babel (BSD-3-Clause).

Single exit point: locale-aware display formatting (full dates,
currency, decimals) delegates to the mature ``babel`` library
(BSD-3-Clause, Copyright (c) 2013-2026 by the Babel Team) instead
of hand-written locale tables. Verified by real install/run
2026-12-29 (2.19.0, isolated venv: zh_CN full date, CNY/USD/HKD
currency). Relative time/size stays with ``human_format``
(humanize), language/currency-code judgement stays with
``locale_value``, amount boundaries stay with ``money_amount``;
this module only formats for display. Fail-closed: missing
library, garbage input, unknown locale or unknown currency ->
None, never a fabricated string.
"""
from __future__ import annotations

import datetime
import math
from decimal import Decimal
from typing import Optional, Union

Number = Union[int, float, Decimal]


def _valid_locale(locale: object) -> bool:
    if not isinstance(locale, str) or not locale.strip():
        return False
    try:
        from babel import Locale

        Locale.parse(locale.strip())
    except Exception:
        return False
    return True


def _valid_number(value: object) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
        return False
    try:
        return math.isfinite(float(value))
    except OverflowError:
        return False


def format_date_local(day: object, locale: object) -> Optional[str]:
    """date -> localized full date, e.g. '2026年12月29日星期二'."""
    if not isinstance(day, datetime.date) or isinstance(day, datetime.datetime):
        return None
    if not _valid_locale(locale):
        return None
    try:
        from babel.dates import format_date

        return format_date(day, format="full", locale=locale.strip())
    except Exception:
        return None


def format_currency_local(
    amount: object, currency: object, locale: object
) -> Optional[str]:
    """amount + ISO currency -> localized money, e.g. '¥1,234.50'."""
    if not _valid_number(amount) or not _valid_locale(locale):
        return None
    if not isinstance(currency, str) or len(currency.strip()) != 3:
        return None
    code = currency.strip().upper()
    try:
        from babel import Locale
        from babel.numbers import format_currency

        if code not in Locale.parse(locale.strip()).currencies:
            return None
        return format_currency(amount, code, locale=locale.strip())
    except Exception:
        return None


def format_decimal_local(value: object, locale: object) -> Optional[str]:
    """number -> localized grouping, e.g. '1,234,567.89'."""
    if not _valid_number(value) or not _valid_locale(locale):
        return None
    try:
        from babel.numbers import format_decimal

        return format_decimal(value, locale=locale.strip())
    except Exception:
        return None
