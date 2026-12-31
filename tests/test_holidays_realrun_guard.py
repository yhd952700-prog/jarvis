from src.common.holiday_calendar import holiday_name, holidays_in_year


def test_cn_hk_us_holidays():
    assert holiday_name("CN", "2026-02-17") == "春节"
    assert holiday_name("CN", "2026-01-01") == "元旦"
    assert holiday_name("HK", "2026-01-01") == "一月一日"
    assert holiday_name("US", "2026-07-04") == "Independence Day"
    assert holiday_name("CN", "2026-03-03") is None


def test_year_listing():
    rows = holidays_in_year("US", 2026)
    assert rows is not None
    assert ("2026-07-04", "Independence Day") in rows
    assert rows == sorted(rows)


def test_garbage_fail_closed():
    assert holiday_name("ZZ", "2026-01-01") is None
    assert holiday_name("CN", "not-a-date") is None
    assert holiday_name(None, "2026-01-01") is None
    assert holiday_name("CN", None) is None
    assert holidays_in_year("ZZ", 2026) is None
    assert holidays_in_year("CN", "x") is None
