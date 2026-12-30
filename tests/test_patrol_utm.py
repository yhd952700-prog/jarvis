from src.common.utm_convert import latlon_to_utm, utm_to_latlon


def test_round_trip_north_and_south():
    for lat, lon in [(31.2304, 121.4737), (-33.8688, 151.2093), (0.0, 0.0)]:
        out = latlon_to_utm(lat, lon)
        assert out is not None
        easting, northing, zone, letter = out
        back = utm_to_latlon(easting, northing, zone, letter)
        assert back is not None
        assert abs(back[0] - lat) < 1e-6
        assert abs(back[1] - lon) < 1e-6


def test_known_zone():
    out = latlon_to_utm(31.2304, 121.4737)
    assert out is not None and out[2] == 51 and out[3] == "R"


def test_fail_closed():
    assert latlon_to_utm(91, 0) is None
    assert latlon_to_utm(0, 181) is None
    assert latlon_to_utm("31", 121) is None
    assert latlon_to_utm(True, 0) is None
    assert latlon_to_utm(float("nan"), 0) is None
    assert latlon_to_utm(float("inf"), 0) is None
    assert utm_to_latlon(0, 0, 51, "R") is None
    assert utm_to_latlon(500000, 10000000, 51, "R") is None
    assert utm_to_latlon(500000, 5000000, 61, "R") is None
    assert utm_to_latlon(500000, 5000000, 51, "I") is None
    assert utm_to_latlon(500000, 5000000, 51, "r") is None
    assert utm_to_latlon(500000, 5000000, True, "R") is None
