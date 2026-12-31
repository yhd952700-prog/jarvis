from src.common.phonetic_code import phonetic_code


def test_soundex_matches_homophones():
    assert phonetic_code("Robert") == "R163"
    assert phonetic_code("Rupert") == "R163"
    assert phonetic_code("Ashcraft") == "A261"


def test_algorithms():
    assert phonetic_code("school", "metaphone") == "SXL"
    assert phonetic_code("Smith", "nysiis") == "SNAT"
    assert phonetic_code("Catherine", "mrc") == "CTHRN"


def test_fail_closed():
    assert phonetic_code("") is None
    assert phonetic_code(None) is None
    assert phonetic_code("123") is None
    assert phonetic_code("Robert", "bogus") is None
    assert phonetic_code("x" * 10_000) is None
