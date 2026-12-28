"""bearer-check-e: weak-secret residual shapes (probe-proven).

Prefix junk / separators / leet hid weak words and keyboard runs
past the shared-secret floor; period->32 tilings passed too.
"""
from src.common.token_value import shared_secret_or_none

UNIT39 = "xk9mq2vr8nl5tz7wp4jd6hf3s1g0bcyueaiovnq"


def test_weak_word_prefix_and_digit_frame_refused():
    for bad in ("xxxpassword1234567", "2024password2024x",
                "xxletmein123456789", "99admin99admin99x"):
        assert shared_secret_or_none(bad) is None, bad


def test_common_weak_words_refused():
    for bad in ("welcome1234567890", "iloveyou12345678",
                "sunshine12345678", "jarvis12345678901",
                "monkey12345678901", "dragon12345678901"):
        assert shared_secret_or_none(bad) is None, bad


def test_separator_keyboard_run_refused():
    for bad in ("qwerty-uiop-asdf-gh", "qwerty.uiop.asdf.gh",
                "abcd-efgh-ijkl-mnop"):
        assert shared_secret_or_none(bad) is None, bad


def test_leet_separator_repeat_refused():
    for bad in ("p@ssw0rd-p@ssw0rd-x", "p@55w0rd.p@55w0rd.9"):
        assert shared_secret_or_none(bad) is None, bad


def test_long_period_tiling_refused_and_controls_pass():
    assert shared_secret_or_none(UNIT39 * 2) is None
    assert shared_secret_or_none("Xk9$mQ2!vR8#nL5&") is not None
    assert shared_secret_or_none("a-strong-scrape-token-123") is not None
    assert shared_secret_or_none("correcthorsebatterystaple") is not None
