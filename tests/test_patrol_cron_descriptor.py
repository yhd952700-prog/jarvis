from src.common.cron_describe import describe_cron, supported_locales


def test_describe_zh_and_en():
    assert describe_cron("0 8 * * *") == "在 08:00"
    assert describe_cron("*/15 * * * *") == "每 15 分钟"
    assert describe_cron("0 9 * * 1-5") == "在 09:00, 星期一 到 星期五"
    assert describe_cron("0 9 * * 0", "en_US") == "At 09:00, only on Sunday"
    assert describe_cron("0 9 * * 7", "en_US") == "At 09:00, only on Sunday"
    assert "zh_CN" in supported_locales()
    assert "en_US" in supported_locales()


def test_fail_closed_invalid_expression():
    # cron-descriptor alone would describe minute 61; the
    # existing cron shape authority must refuse it first.
    assert describe_cron("61 * * * *") is None
    assert describe_cron("0 25 * * *") is None
    assert describe_cron("@daily") is None
    assert describe_cron("0 8 * *") is None
    assert describe_cron("bad") is None
    assert describe_cron("") is None


def test_fail_closed_bad_input_and_locale():
    assert describe_cron(None) is None
    assert describe_cron(123) is None
    assert describe_cron(b"0 8 * * *") is None
    assert describe_cron("0 8 * * *", "xx_XX") is None
    assert describe_cron("0 8 * * *", None) is None
    assert describe_cron("0 " * 600 + "* * * *") is None
