import pytest
from plugins.encryption_classic.encryption_classic_plugin import EncryptionClassicPlugin
from plugins.hash.hash_plugin import HashPlugin
from plugins.palindrome.palindrome_plugin import PalindromePlugin
from plugins.vigenere.vigenere_plugin import VigenerePlugin


def _mk(cls):
    p = cls(); p.initialize(); p.activate(); return p


@pytest.fixture()
def pal():
    return _mk(PalindromePlugin)


@pytest.fixture()
def otp():
    return _mk(EncryptionClassicPlugin)


@pytest.fixture()
def h():
    return _mk(HashPlugin)


@pytest.fixture()
def vig():
    return _mk(VigenerePlugin)


def test_caps(pal, otp, h, vig):
    for fn in [
        lambda: pal.generate_palindrome(100001),
        lambda: pal.generate_palindrome(0),
        lambda: pal.generate_palindrome("x"),
        lambda: pal.generate_palindrome(True),
        lambda: pal.phrase_palindrome(-1),
        lambda: pal.phrase_palindrome("x"),
        lambda: pal.phrase_palindrome(True),
        lambda: otp.one_time_pad_generate_key(100001),
        lambda: otp.one_time_pad_generate_key(-5),
        lambda: otp.one_time_pad_generate_key("x"),
        lambda: otp.one_time_pad_generate_key(True),
        lambda: h.generate_salt(10001),
        lambda: h.generate_salt(0),
        lambda: h.generate_salt(-5),
        lambda: h.generate_salt("x"),
        lambda: h.generate_salt(True),
        lambda: h.salted_hash("x", salt_length=10001),
        lambda: h.salted_hash("x", salt_length=0),
        lambda: h.salted_hash("x", iterations=1000001),
        lambda: h.salted_hash("x", iterations=0),
        lambda: h.salted_hash("x", iterations="x"),
        lambda: h.pbkdf2("x", iterations=10000001),
        lambda: h.pbkdf2("x", iterations=0),
        lambda: h.pbkdf2("x", dk_length=1025),
        lambda: h.pbkdf2("x", dk_length=0),
        lambda: vig.generate_key(100001),
        lambda: vig.generate_key(0),
        lambda: vig.generate_key("x"),
        lambda: vig.generate_key(True),
        lambda: vig.frequency_analysis("abc", 10001),
        lambda: vig.frequency_analysis("abc", 0),
        lambda: vig.frequency_analysis("abc", -1),
        lambda: vig.frequency_analysis("abc", "x"),
        lambda: vig.frequency_analysis(123, 3),
        lambda: vig.frequency_analysis("x" * 1000001, 3),
    ]:
        with pytest.raises(ValueError):
            fn()
    bad = HashPlugin()
    assert bad.initialize({"default_salt_length": "x"}) is False
    bad2 = HashPlugin()
    assert bad2.initialize({"default_salt_length": 10001}) is False


def test_benign(pal, otp, h, vig):
    w = pal.generate_palindrome(9)
    assert len(w) == 9 and w == w[::-1]
    assert len(pal.generate_palindrome(10, style="number")) == 10
    assert len(pal.phrase_palindrome(3)) == 3
    assert pal.phrase_palindrome(0) == []
    assert len(pal.phrase_palindrome(100000)) == len(pal.PALINDROME_PHRASES)
    assert len(otp.one_time_pad_generate_key(16)) == 16
    assert otp.one_time_pad_generate_key(0) == ""
    assert len(h.generate_salt()) == 32
    assert len(h.generate_salt(8)) == 16
    assert h.salted_hash("x", iterations=2)["iterations"] == "2"
    assert len(h.pbkdf2("x", iterations=1000, dk_length=16)["hash"]) == 32
    assert len(vig.generate_key()) == 8
    assert len(vig.generate_key(1)) == 1
    fa = vig.frequency_analysis("abcabc", 3)
    assert fa.key_length == 3 and len(fa.positions) == 3
