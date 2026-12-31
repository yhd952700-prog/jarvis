"""cron-check-d: cron_value exact/secret/bidi/unbounded residual."""
from src.common.cron_value import (
    cron_expr_or_none, epoch_or_none, flag_or_none,
    judged_epoch_ms, timezone_name_or_none)

SECRET = "sk-" + "A" * 40


class EvilStr(str):
    def split(self, *a, **k):
        return [SECRET]

    def strip(self, *a, **k):
        return SECRET


class EvilInt(int):
    def __eq__(self, other):
        return True

    def __hash__(self):
        return 1

    def __le__(self, other):
        return True

    def __ge__(self, other):
        return True


class EvilFloat(float):
    def is_integer(self):
        return True


def test_evil_str_hooks_never_run():
    assert cron_expr_or_none(EvilStr("* * * * *")) is None
    assert timezone_name_or_none(EvilStr("Asia/Shanghai")) is None


def test_secret_bidi_surrogate_refused():
    assert cron_expr_or_none(SECRET + " * * * *") is None
    assert cron_expr_or_none("* * * * *\u202e") is None
    assert cron_expr_or_none("* * * * \ud800") is None
    assert timezone_name_or_none(SECRET) is None
    assert timezone_name_or_none("Asia/Shanghai\u202e") is None
    assert timezone_name_or_none("Asia/\ud800") is None


def test_unbounded_input_refused_before_split():
    assert cron_expr_or_none(" " * 200000 + "* * * * *") is None
    assert cron_expr_or_none("x " * 100000) is None
    assert timezone_name_or_none(" " * 200000 + "Asia/Shanghai") is None


def test_flag_exact():
    assert flag_or_none(EvilInt(999)) is None
    assert flag_or_none(True) is True
    assert flag_or_none(1) is True
    assert flag_or_none(0) is False
    assert flag_or_none("false") is None


def test_epoch_ms_exact():
    assert judged_epoch_ms(EvilFloat(5.5)) is None
    assert judged_epoch_ms(EvilInt(10 ** 30)) is None
    assert judged_epoch_ms(5) == 5
    assert judged_epoch_ms(5.0) == 5
    assert judged_epoch_ms(5.5) is None


def test_epoch_exact_and_legit_kept():
    assert epoch_or_none(EvilFloat(5.5)) is None
    assert epoch_or_none(EvilInt(5)) is None
    assert epoch_or_none(5) == 5.0
    assert cron_expr_or_none(" 0  8 * * * ") == "0 8 * * *"
    assert timezone_name_or_none(" Asia/Shanghai ") == "Asia/Shanghai"
