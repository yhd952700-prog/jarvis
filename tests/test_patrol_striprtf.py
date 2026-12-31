from src.common.rtf_text import rtf_to_plain_text


def test_basic_and_chinese():
    assert rtf_to_plain_text(r"{\rtf1\ansi Hello \b World\b0\par Second line}") == "Hello World\nSecond line"
    assert rtf_to_plain_text(r"{\rtf1\ansi \u20013?\u25991? test}") == "中文 test"


def test_bytes_input():
    data = rb"{\rtf1\ansi Bytes\par ok}"
    assert rtf_to_plain_text(data) == "Bytes\nok"


def test_fail_closed():
    assert rtf_to_plain_text(None) is None
    assert rtf_to_plain_text(123) is None
    assert rtf_to_plain_text(object()) is None
    assert rtf_to_plain_text("not rtf at all") is None
    assert rtf_to_plain_text("") is None
