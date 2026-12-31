from src.common.plus_code import decode_plus_code, encode_plus_code


def test_encode_known_locations():
    assert encode_plus_code(47.365590, 8.524997) == "8FVC9G8F+6X"
    assert encode_plus_code(22.5431, 114.0577) == "7PJPG3V5+63"


def test_decode_round_trip_center():
    center = decode_plus_code("8FW4V75V+8F6")
    assert center is not None
    lat, lng = center
    assert abs(lat - 48.8582875) < 1e-9
    assert abs(lng - 2.293640625) < 1e-9
    code = encode_plus_code(22.5431, 114.0577)
    back = decode_plus_code(code)
    assert back is not None
    assert abs(back[0] - 22.5431) < 0.001
    assert abs(back[1] - 114.0577) < 0.001


def test_garbage_fail_closed():
    for bad in [(91, 0), (-91, 0), (0, 181), (0, -181),
                (float("nan"), 0), (0, float("inf")),
                (True, 0), (None, 0), ("22.5", 114.0)]:
        assert encode_plus_code(*bad) is None
    for bad in ["bogus", "", None, 123, "V75V+8F6"]:
        assert decode_plus_code(bad) is None
