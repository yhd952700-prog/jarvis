"""Bearer-check-h: common weak words, numpad/diagonal walks."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.common.token_value import shared_secret_or_none


def test_common_weak_word_padded_refused():
    for value in ("baseball12345678", "soccer1234567890",
                  "charlie123456789", "jessica123456789",
                  "pepper1234567890", "pokemon123456789",
                  "diamond123456789", "ginger1234567890"):
        assert shared_secret_or_none(value) is None, value


def test_season_year_padded_refused():
    for value in ("summer2024abcdxx", "winter2024abcdxx",
                  "spring2025abcdxx", "autumn2024abcdxx"):
        assert shared_secret_or_none(value) is None, value


def test_numpad_walks_refused():
    for value in ("7418529637418529", "1472583691472583",
                  "7894561237894561"):
        assert shared_secret_or_none(value) is None, value


def test_diagonal_keyboard_walks_refused():
    for value in ("1qazxsw23edcvfr4", "zaq1xsw2cde34vfr"):
        assert shared_secret_or_none(value) is None, value


def test_skip_letter_sequence_refused():
    for value in ("acegikmoqsuwy135", "bdfhjlnprtvxz135"):
        assert shared_secret_or_none(value) is None, value


def test_random_secrets_keep():
    for value in ("Xk9mQ2vR8zLp4Nw7", "Tr0ub4dor&3xK9mQ",
                  "correcthorsebatterystaple",
                  "summerbreezeovertheharbor",
                  "caf\u00e9Xk9mQ2vR8zLp4"):
        assert shared_secret_or_none(value) == value, value
