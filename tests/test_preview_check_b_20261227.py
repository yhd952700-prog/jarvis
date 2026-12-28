"""preview-check-b: shadow/invisible/secret residual shapes."""
from src.common import preview_value as pv

S = "sk-" + "A" * 32


def test_label_secret_shadow_invisible():
    assert pv.label_or_empty(S) == ""
    assert pv.label_or_empty("sk- " + "A" * 32) == ""
    assert pv.label_or_empty("sk-|" + "A" * 32) == ""
    assert pv.label_or_empty("s.k.-" + "A" * 32) == ""
    assert pv.label_or_empty("ok\ufdd0x") == ""
    assert pv.label_or_empty("ok\u2800x") == ""
    assert pv.label_or_empty("ok\u2028x") == ""
    assert pv.label_or_empty("ok\u202ex") == ""
    assert pv.label_or_empty("!!!") == ""
    assert pv.label_or_empty("Ａｌｉｃｅ") == "Alice"
    assert pv.label_or_empty("a\u00a0\u00a0b") == "a b"
    assert pv.label_or_empty("café ★") == "café ★"
    assert pv.label_or_empty("Москва") == "Москва"


def test_secret_input_kept_for_key_caller():
    assert pv.secret_input_or_empty(S, 4096) == S
    assert pv.secret_input_or_empty("  " + S + " ", 4096) == S
    assert pv.secret_input_or_empty(["x"], 4096) == ""
    assert pv.secret_input_or_empty("a\u2028b", 4096) == ""


def test_entry_alias_secret_invisible():
    assert pv.entry_or_none(S + ".html") is None
    assert pv.entry_or_none("CON.html") is None
    assert pv.entry_or_none("index.html:evil") is None
    assert pv.entry_or_none("index.html.") is None
    assert pv.entry_or_none("in\ufdd0dex.html") is None
    assert pv.entry_or_none("index.html") == "index.html"
    assert pv.entry_or_none("docs/guide.html") == "docs/guide.html"
    assert pv.entry_or_none(r"C:\work\site") == r"C:\work\site"


def test_handle_shadow_secret():
    assert pv.handle_or_none("ｐｖ-1") == "pv-1"
    assert pv.handle_or_none("pv-\u0430") is None
    assert pv.handle_or_none("!!!") is None
    assert pv.handle_or_none(S) is None
    assert pv.handle_or_none("abc123") == "abc123"


def test_url_path_secret_not_echoed():
    assert pv.safe_base_url_echo(
        "https://api.example.com/" + S) is None
    assert pv.safe_base_url_echo(
        "https://api.example.com/sk%2D" + "A" * 32) is None
    assert pv.safe_base_url_echo(
        "https://api.example.com/sk-/" + "A" * 32) is None
    assert pv.safe_base_url_echo(
        "https://api.example.com/v1\ufdd0") is None
    assert pv.safe_base_url_echo(
        "https://api.example.com/v1") == "https://api.example.com/v1"


def test_idle_and_count_exact():
    assert pv.idle_input_or_none(10 ** 400) is None
    assert pv.idle_input_or_none("-0.0") == 0.0
    assert str(pv.idle_input_or_none("-0.0")) == "0.0"
    assert pv.idle_input_or_none("60") == 60.0

    class EvilInt(int):
        def __le__(self, other):
            raise AssertionError("hook ran")

    assert pv.message_chars_or_zero(EvilInt(5)) == 0
    assert pv.message_chars_or_zero(5) == 5
