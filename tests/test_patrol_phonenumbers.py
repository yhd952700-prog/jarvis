"""Guard: phonenumbers direct use via single exit, fail-closed."""
from src.common.phone_number import parse_phone_number


def test_valid_international_and_regional():
    r = parse_phone_number("+852 2123 4567")
    assert r == {"e164": "+85221234567", "region": "HK", "type": "fixed_line"}
    r = parse_phone_number("21234567", "HK")
    assert r["e164"] == "+85221234567"
    r = parse_phone_number("+1 415 555 2671")
    assert r["e164"] == "+14155552671" and r["region"] == "US"


def test_invalid_fail_closed():
    for raw, region in [
        ("+852 123", None), ("abc", None), ("", None),
        ("+999 123456", None), ("12345", "US"), (None, None),
        (12345, None), ("+852 2123 4567", "XX"), ("21234567", None),
        ("+852 2123 4567 ext 9", None), ("x" * 40, None),
    ]:
        assert parse_phone_number(raw, region) is None, (raw, region)
