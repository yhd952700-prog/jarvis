"""Patrol takeover96: borax lunar calendar single-exit guard."""
from src.common.lunar_calendar import lunar_to_solar, solar_to_lunar


def test_solar_to_lunar_known_dates():
    got = solar_to_lunar(1996, 6, 11)
    assert got is not None
    assert (got["year"], got["month"], got["day"], got["leap"]) == (1996, 4, 26, False)
    assert got["animal"] == "鼠"
    got = solar_to_lunar(2026, 12, 30)
    assert (got["year"], got["month"], got["day"]) == (2026, 11, 22)


def test_lunar_to_solar_round_trip_and_leap():
    assert lunar_to_solar(1996, 4, 26) == (1996, 6, 11)
    assert lunar_to_solar(2025, 6, 1, leap=True) == (2025, 7, 25)


def test_garbage_fail_closed():
    assert solar_to_lunar(2026, 13, 1) is None
    assert solar_to_lunar(2026, 2, 30) is None
    assert solar_to_lunar(1899, 12, 31) is None
    assert solar_to_lunar("2026", 1, 1) is None
    assert solar_to_lunar(True, 1, 1) is None
    assert lunar_to_solar(2026, 12, 30) is None
    assert lunar_to_solar(2026, 6, 1, leap=True) is None
    assert lunar_to_solar(2026, 13, 1) is None
