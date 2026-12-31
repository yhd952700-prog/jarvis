from src.common.chinese_script import convert_chinese_script


def test_simplified_to_traditional():
    assert convert_chinese_script("简体中文转换测试，头发干燥") == (
        "簡體中文轉換測試，頭髮乾燥"
    )
    assert convert_chinese_script("软件鼠标", "s2twp") == "軟體滑鼠"


def test_traditional_to_simplified():
    assert convert_chinese_script("繁體中文轉換測試", "t2s") == "繁体中文转换测试"
    assert convert_chinese_script("abc 123", "t2s") == "abc 123"


def test_garbage_fail_closed():
    for bad in ("", None, 123, True, "字" * 100_001):
        assert convert_chinese_script(bad) is None
    assert convert_chinese_script("简体", "bogus") is None
    assert convert_chinese_script("简体", None) is None
