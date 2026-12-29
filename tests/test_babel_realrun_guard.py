import datetime

from src.common.locale_format import (
    format_currency_local,
    format_date_local,
    format_decimal_local,
)


def test_localized_dates():
    d = datetime.date(2026, 12, 29)
    assert format_date_local(d, "zh_CN") == "2026年12月29日星期二"
    assert format_date_local(d, "en_US") == "Tuesday, December 29, 2026"


def test_localized_currency_and_decimal():
    assert format_currency_local(1234.5, "CNY", "zh_CN") == "¥1,234.50"
    assert format_currency_local(1234.5, "USD", "en_US") == "$1,234.50"
    assert format_decimal_local(1234567.89, "en_US") == "1,234,567.89"


def test_garbage_fail_closed():
    assert format_date_local("2026-12-29", "zh_CN") is None
    assert format_date_local(datetime.date(2026, 12, 29), "xx_YY") is None
    assert format_currency_local(True, "USD", "en_US") is None
    assert format_currency_local("1234", "USD", "en_US") is None
    assert format_currency_local(10, "ZZZ", "en_US") is None
    assert format_decimal_local(None, "en_US") is None
    assert format_decimal_local(float("nan"), "en_US") is None
