from src.common.sun_times import moon_phase, sun_times


def test_sun_times_tijuana_winter():
    s = sun_times(32.5149, -117.0382, "2026-12-29", "America/Tijuana")
    assert s is not None
    assert s["sunrise"].startswith("2026-12-29T06:49")
    assert s["sunset"].startswith("2026-12-29T16:51")
    assert s["dawn"] < s["sunrise"] < s["noon"] < s["sunset"] < s["dusk"]


def test_moon_phase_range():
    p = moon_phase("2026-12-29")
    assert p is not None and 0.0 <= p < 28.0
    assert abs(p - 19.71) < 0.1


def test_fail_closed():
    assert sun_times(999.0, 0.0, "2026-12-29", "America/Tijuana") is None
    assert sun_times(0.0, 0.0, "not-a-date", "America/Tijuana") is None
    assert sun_times(0.0, 0.0, "2026-12-29", "No/Such_Zone") is None
    assert moon_phase("not-a-date") is None


def test_mismatched_timezone_still_ordered():
    s = sun_times(19.299, -111.769, "2026-11-22", "UTC")
    assert s is not None
    assert s["dawn"] < s["sunrise"] < s["noon"] < s["sunset"] < s["dusk"]
