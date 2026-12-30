from src.common.short_id import short_id_decode, short_id_encode


def test_encode_decode_round_trip():
    assert short_id_encode([1, 2, 3]) == "86Rf07"
    assert short_id_decode("86Rf07") == [1, 2, 3]
    assert short_id_decode(short_id_encode([0])) == [0]
    assert short_id_decode(short_id_encode([42], min_length=10)) == [42]
    assert len(short_id_encode([42], min_length=10)) == 10


def test_large_numbers_round_trip():
    nums = [2**53 - 1, 123456789]
    assert short_id_decode(short_id_encode(nums)) == nums


def test_fail_closed():
    assert short_id_encode([]) is None
    assert short_id_encode(None) is None
    assert short_id_encode([-1]) is None
    assert short_id_encode([1.5]) is None
    assert short_id_encode([True]) is None
    assert short_id_encode(["1"]) is None
    assert short_id_encode([1], min_length=-1) is None
    assert short_id_encode([1], min_length=1000) is None
    assert short_id_decode("") is None
    assert short_id_decode(None) is None
    assert short_id_decode("has space") is None
    assert short_id_decode("!!!") is None
