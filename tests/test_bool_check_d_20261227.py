"""bool-check-d guards: capital homoglyph / split / leet /
filler / numeric spellings of a judged switch word."""

from src.common import env_parse as ep
from src.common.bool_value import parse_bool, parse_bool_or_none


def test_capital_homoglyph_and_filler_false_never_reads_on():
    for word in ("F\u0410LSE", "n\u039f", "TRU\u0415",
                 "false\u2800", "false\u3164", "false\ufffc",
                 "false\uffa0", "d\u0131sable", "n\u0585"):
        expected = True if word.startswith("TRU") else False
        assert parse_bool_or_none(word) is expected, repr(word)
        assert parse_bool(word, not expected) is expected


def test_split_and_leet_false_never_reads_on():
    for word in ("f alse", "f\u00a0alse", "f.a.l.s.e",
                 "f-a-l-s-e", "f_a_l_s_e", "f/a/l/s/e",
                 "fals3", "0ff", "disab1ed", "t r u e", "tru3"):
        expected = word in ("t r u e", "tru3")
        assert parse_bool_or_none(word) is expected, repr(word)
        assert parse_bool(word, not expected) is expected


def test_numeric_spellings_read_as_numbers():
    for word in ("0.0", "00", "-0", "0e3", "\u0660"):
        assert parse_bool_or_none(word) is False, repr(word)
        assert parse_bool(word, True) is False
    for word in ("1.0", "+1", "01", "1e0", "\u0661"):
        assert parse_bool_or_none(word) is True, repr(word)
    # Not 0/1, and separator compaction must not forge 1.
    for word in ("2", "0.5", "-1", "-0.5", "10"):
        assert parse_bool_or_none(word) is None, repr(word)


def test_garbage_and_negation_stay_invalid():
    for word in ("banana", "falsex", "!false", "not false",
                 "fals", "offf"):
        assert parse_bool_or_none(word) is None, repr(word)
    assert ep.truthy_in("F\u0410LSE", {"false"}) is True
    assert ep.truthy_in("f alse", ep.OFF_VALUES) is True
    assert ep.truthy_in("banana", ep.OFF_VALUES) is False


def test_env_flag_split_false_and_warn_no_raw_echo(monkeypatch, caplog):
    monkeypatch.setenv("ZZ_BOOL_D", "f alse")
    assert ep.env_flag("ZZ_BOOL_D", True) is False
    monkeypatch.setenv("ZZ_BOOL_D", "0.0")
    assert ep.env_flag("ZZ_BOOL_D", True) is False
    monkeypatch.setenv("ZZ_BOOL_D", "sk-probe-secret-value")
    import logging
    with caplog.at_level(logging.WARNING):
        assert ep.env_int(
            "ZZ_BOOL_D", 7,
            warn_logger=logging.getLogger("bool_d")) == 7
    assert "sk-probe-secret-value" not in caplog.text


def test_huge_padding_scan_bounded():
    assert parse_bool_or_none(" " * 2_000_000 + "false") is None
    assert parse_bool_or_none("false" + " " * 70000) is False
