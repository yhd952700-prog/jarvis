from src.common.duration_parse import parse_duration_seconds


def test_human_durations():
    assert parse_duration_seconds("1h30m") == 5400
    assert parse_duration_seconds("2 days") == 172800
    assert parse_duration_seconds("90min") == 5400
    assert parse_duration_seconds("1:30:00") == 5400
    assert parse_duration_seconds("45s") == 45


def test_garbage_fail_closed():
    assert parse_duration_seconds("garbage") is None
    assert parse_duration_seconds("") is None
    assert parse_duration_seconds(None) is None
    assert parse_duration_seconds(True) is None
    assert parse_duration_seconds(3600) is None


def test_negative_rejected():
    assert parse_duration_seconds("-5m") is None
