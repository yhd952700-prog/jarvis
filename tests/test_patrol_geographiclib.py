import math

from src.common.geo_distance import (
    destination_point,
    geodesic_bearing_deg,
    geodesic_distance_m,
)

BEIJING = (39.9042, 116.4074)
SHANGHAI = (31.2304, 121.4737)


def test_distance_known_pairs():
    d = geodesic_distance_m(*BEIJING, *SHANGHAI)
    assert d is not None and abs(d - 1065846.489) < 1.0
    # 赤道一度经度 WGS84 约 111319.491 m
    assert abs(geodesic_distance_m(0, 0, 0, 1) - 111319.491) < 0.01
    assert geodesic_distance_m(22.5, 114.0, 22.5, 114.0) == 0.0
    # 对称
    assert geodesic_distance_m(*SHANGHAI, *BEIJING) == d


def test_bearing_and_destination_roundtrip():
    b = geodesic_bearing_deg(*BEIJING, *SHANGHAI)
    assert b is not None and abs(b - 152.97423) < 1e-4
    assert geodesic_bearing_deg(0, 0, 0, 1) == 90.0
    # 同点无方位，不许把库的 180 当真方位交差
    assert geodesic_bearing_deg(22.5, 114.0, 22.5, 114.0) is None
    dest = destination_point(*BEIJING, 90.0, 1000.0)
    assert dest is not None
    assert abs(geodesic_distance_m(*BEIJING, *dest) - 1000.0) < 0.01
    assert destination_point(*BEIJING, 0.0, 0.0) == BEIJING


def test_fail_closed_bad_input():
    assert geodesic_distance_m(91, 0, 0, 0) is None
    assert geodesic_distance_m(0, 181, 0, 0) is None
    assert geodesic_distance_m("39.9", 116.4, 0, 0) is None
    assert geodesic_distance_m(True, 0, 0, 0) is None
    assert geodesic_distance_m(math.nan, 0, 0, 0) is None
    assert geodesic_distance_m(math.inf, 0, 0, 0) is None
    assert geodesic_bearing_deg(0, 0, None, 0) is None
    assert destination_point(0, 0, math.nan, 100.0) is None
    assert destination_point(0, 0, 90.0, -1.0) is None
    assert destination_point(0, 0, 90.0, "100") is None
