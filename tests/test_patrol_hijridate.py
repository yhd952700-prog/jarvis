from src.common.hijri_calendar import gregorian_to_hijri, hijri_to_gregorian


def test_round_trip():
    for ymd in [(2025, 12, 30), (1924, 8, 1), (2077, 11, 16), (2000, 1, 1)]:
        out = gregorian_to_hijri(*ymd)
        assert out is not None
        assert hijri_to_gregorian(*out) == ymd


def test_known_date():
    assert gregorian_to_hijri(2025, 12, 30) == (1447, 7, 10)
    assert hijri_to_gregorian(1447, 7, 10) == (2025, 12, 30)


def test_fail_closed():
    assert gregorian_to_hijri(1800, 1, 1) is None
    assert gregorian_to_hijri(2077, 11, 17) is None
    assert gregorian_to_hijri(2025, 13, 1) is None
    assert gregorian_to_hijri(2025, 2, 30) is None
    assert gregorian_to_hijri("2025", 12, 30) is None
    assert gregorian_to_hijri(True, 12, 30) is None
    assert hijri_to_gregorian(1501, 1, 1) is None
    assert hijri_to_gregorian(1342, 12, 29) is None
    assert hijri_to_gregorian(1447, 13, 1) is None
    assert hijri_to_gregorian(1447, 7, 31) is None
    assert hijri_to_gregorian(1447.0, 7, 10) is None
    assert hijri_to_gregorian(True, 7, 10) is None
