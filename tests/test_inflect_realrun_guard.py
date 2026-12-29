"""Guard: english_inflect delegates to real inflect (MIT), fail-closed."""
import pytest

pytest.importorskip("inflect")

from src.common.english_inflect import (
    number_words,
    plural_noun,
    singular_noun,
)


def test_plural_real_library():
    assert plural_noun("child") == "children"
    assert plural_noun("box") == "boxes"
    assert plural_noun("person", 2) == "people"
    assert plural_noun("person", 1) == "person"
    assert singular_noun("children") == "child"


def test_number_words_real_library():
    assert number_words(2026) == "two thousand and twenty-six"
    assert number_words(0) == "zero"


def test_garbage_none():
    assert plural_noun("") is None
    assert plural_noun(None) is None
    assert plural_noun(42) is None
    assert singular_noun("") is None
    assert number_words("2026") is None
    assert number_words(True) is None
    assert number_words(None) is None
