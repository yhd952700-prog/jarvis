"""Patrol takeover104: dateparser natural-language date single-exit guard."""
from datetime import datetime, timedelta, timezone

from src.common.date_natural import parse_natural_date

BASE = datetime(2026, 12, 30, 12, 0)


def test_parses_relative_and_chinese():
    assert parse_natural_date("tomorrow", base=BASE) == datetime(2026, 12, 31, 12, 0)
    assert parse_natural_date("3 days ago", base=BASE) == datetime(2026, 12, 27, 12, 0)
    assert parse_natural_date("明天", base=BASE) == datetime(2026, 12, 31, 12, 0)
    assert parse_natural_date("2026年12月31日", base=BASE) == datetime(2026, 12, 31, 0, 0)


def test_aware_base_tz_preserved():
    aware = datetime(2026, 12, 30, 12, 0, tzinfo=timezone(timedelta(hours=-8)))
    out = parse_natural_date("tomorrow", base=aware)
    assert out == datetime(2026, 12, 31, 12, 0, tzinfo=timezone(timedelta(hours=-8)))


def test_garbage_fail_closed():
    assert parse_natural_date(None, base=BASE) is None
    assert parse_natural_date(123, base=BASE) is None
    assert parse_natural_date(True, base=BASE) is None
    assert parse_natural_date(b"tomorrow", base=BASE) is None
    assert parse_natural_date("", base=BASE) is None
    assert parse_natural_date("   ", base=BASE) is None
    assert parse_natural_date("garbage xyz", base=BASE) is None
    assert parse_natural_date("2026-13-45", base=BASE) is None
    assert parse_natural_date("x" * 500, base=BASE) is None
    assert parse_natural_date("tomorrow", base=None) is None
    assert parse_natural_date("tomorrow", base="2026-12-30") is None
