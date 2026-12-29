"""Bearer-check-g: reversed/column runs, homoglyph weak words."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.common.token_value import shared_secret_or_none


def test_reversed_runs_refused():
    for value in ("zyxwvutsrqponmlk", "9876543210987654",
                  "poiuytrewqasdfgh", "lkjhgfdsa1234567",
                  "fedcba9876543210"):
        assert shared_secret_or_none(value) is None, value


def test_keyboard_column_walks_refused():
    for value in ("1qaz2wsx3edc4rfv", "qazwsxedcrfvtgby",
                  "!QAZ@WSX#EDC$RFV"):
        assert shared_secret_or_none(value) is None, value


def test_homoglyph_and_fullwidth_weak_word_refused():
    for value in ("p\u0430ssword12345678",
                  "\uff50\uff41\uff53\uff53\uff57\uff4f\uff52\uff44"
                  "12345678",
                  "\U0001d429\U0001d41a\U0001d42c\U0001d42c"
                  "\U0001d430\U0001d428\U0001d42b\U0001d41d"
                  "12345678"):
        assert shared_secret_or_none(value) is None, value


def test_reversed_weak_word_refused():
    assert shared_secret_or_none("drowssap12345678") is None
    assert shared_secret_or_none("drowssapdrowssap") is None


def test_hex_sequence_refused():
    assert shared_secret_or_none("0123456789abcdef") is None


def test_random_secrets_keep():
    for value in ("Xk9mQ2vR8zLp4Nw7", "Tr0ub4dor&3xK9mQ",
                  "correcthorsebatterystaple",
                  "caf\u00e9Xk9mQ2vR8zLp4"):
        assert shared_secret_or_none(value) == value, value
