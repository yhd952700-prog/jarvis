"""Payment-check-b guards: shadow/invisible/evil shapes."""
from enum import Enum

from src.common import payment_value as p


class _Status(Enum):
    PAID = "paid"
    OPEN = "open"


class _EvilStr(str):
    def strip(self, *a):
        raise RuntimeError("hook")

    def lower(self, *a):
        raise RuntimeError("hook")


class _EvilInt(int):
    def __abs__(self):
        raise RuntimeError("hook")


class _EvilDict(dict):
    def get(self, *a):
        raise RuntimeError("hook")


def test_evil_hooks_never_run():
    assert p.text_or_empty(_EvilStr("x")) == ""
    assert p.status_or_default(_Status, _EvilStr("paid"), _Status.OPEN) is _Status.OPEN
    assert p.signed_amount_or_zero(_EvilInt(-5)) == 0
    assert p.nested_data_list(_EvilDict(data=[{}])) == []
    assert p.metadata_or_empty({_EvilStr("k"): "v"}) == {}


def test_shadow_spellings_one_identity():
    assert p.status_or_default(_Status, "ｐａｉｄ", _Status.OPEN) is _Status.PAID
    assert p.id_or_empty("ｃｕｓ＿１２３") == "cus_123"
    assert p.id_or_empty("cus\u00a0123") == ""
    assert p.str_list_or_empty(["ａ", "a"]) == ["a"]


def test_invisible_and_secret_text_rejected():
    assert p.text_or_empty("desc\u202eevil") == ""
    assert p.text_or_empty("sk_" + "live_" + "abcdefghijklmnopqrstuvwx") == ""
    assert p.text_or_empty("café ★ ok") == "café ★ ok"


def test_metadata_shadow_duplicate_and_bidi():
    out = p.metadata_or_empty({"ａpi_key": "v", "api_key": "w", "x": "\u202e y", "ok": "1"})
    assert out == {"ok": "1"} or out == {"api_key": "v", "ok": "1"}
    assert "ａpi_key" not in out and "x" not in out


def test_amounts_exact_types():
    assert p.minor_amount_or_zero(True) == 0
    assert p.minor_amount_or_zero(10 ** 40) == 0
    assert p.signed_amount_or_zero(-5) == -5
