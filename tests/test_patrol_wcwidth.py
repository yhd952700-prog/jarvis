from src.common.display_width import char_width, text_width


def test_display_width_real():
    assert text_width("中文a") == 5
    assert char_width("中") == 2
    assert char_width("́") == 0
    assert text_width("") == 0


def test_display_width_fail_closed():
    assert text_width("a\x07b") is None
    assert text_width(None) is None
    assert text_width("\ud800") is None
    assert char_width("ab") is None
    assert char_width("") is None
