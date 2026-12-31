"""Patrol takeover105: validators IBAN/card single-exit guard."""
from src.common.payment_id import is_valid_card_number, is_valid_iban


def test_iban_valid_and_human_format():
    assert is_valid_iban("GB82WEST12345698765432") is True
    assert is_valid_iban("GB82 WEST 1234 5698 7654 32") is True
    assert is_valid_iban("de89 3704 0044 0532 0130 00") is True


def test_card_valid_and_human_format():
    assert is_valid_card_number("4111111111111111") is True
    assert is_valid_card_number("4111 1111 1111 1111") is True
    assert is_valid_card_number("378282246310005") is True


def test_garbage_fail_closed():
    for bad in (None, 123, True, b"GB82WEST12345698765432", "", "   ",
                "GB82WEST12345698765433", "XX00", "x" * 200):
        assert is_valid_iban(bad) is False
    for bad in (None, 123, True, b"4111111111111111", "", "   ",
                "4111111111111112", "1234", "x" * 200):
        assert is_valid_card_number(bad) is False
