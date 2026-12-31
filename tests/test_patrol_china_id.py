"""Patrol takeover99: id-validator China ID single-exit guard."""
from src.common.china_id import china_id_info, is_valid_china_id

# Public textbook example ID (GB 11643 sample), not a real person.
SAMPLE = "11010519491231002X"


def test_valid_sample_and_info():
    assert is_valid_china_id(SAMPLE) is True
    assert is_valid_china_id(SAMPLE.lower()) is True
    assert is_valid_china_id("  " + SAMPLE + " ") is True
    info = china_id_info(SAMPLE)
    assert info is not None
    assert info["address"] == "北京市市辖区朝阳区"
    assert info["birthday_code"] == "1949-12-31"
    assert info["sex"] == "female"
    assert info["length"] == 18
    assert SAMPLE not in str(info.values())


def test_invalid_ids_false():
    assert is_valid_china_id("110105194912310021") is False
    assert is_valid_china_id("99999919491231002X") is False
    assert is_valid_china_id("11010519491331002X") is False
    assert is_valid_china_id("123") is False
    assert is_valid_china_id("") is False
    assert china_id_info("110105194912310021") is None


def test_garbage_fail_closed():
    assert is_valid_china_id(None) is None
    assert is_valid_china_id(11010519491231002) is None
    assert is_valid_china_id(True) is None
    assert china_id_info(None) is None
    assert china_id_info(123) is None
