from src.common.filename_sanitize import safe_filename


def test_reserved_and_illegal_chars():
    assert safe_filename("CON.txt") == "CON_.txt"
    assert safe_filename("报告:2026/12?.md") == "报告202612.md"
    assert safe_filename('a<b>c|d"e.txt') == "abcde.txt"


def test_chinese_and_trailing():
    assert safe_filename("贾维斯 工作台.html") == "贾维斯 工作台.html"
    assert safe_filename("name...  ") == "name"


def test_garbage_fail_closed():
    assert safe_filename("") is None
    assert safe_filename("...") is None
    assert safe_filename(None) is None
    assert safe_filename(123) is None
