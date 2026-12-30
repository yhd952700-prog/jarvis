from src.common.chinese_numerals import arabic_to_chinese, chinese_to_arabic


def test_arabic_to_chinese_modes():
    assert arabic_to_chinese(1234567) == "一百二十三万四千五百六十七"
    assert arabic_to_chinese("1234.56") == "一千二百三十四点五六"
    assert arabic_to_chinese(100, "up") == "壹佰"
    assert (
        arabic_to_chinese("1234567.89", "rmb")
        == "壹佰贰拾叁万肆仟伍佰陆拾柒元捌角玖分"
    )
    assert arabic_to_chinese(0, "rmb") == "零元整"
    assert arabic_to_chinese(-5) == "负五"


def test_chinese_to_arabic():
    assert chinese_to_arabic("一百二十三万四千五百六十七") == 1234567
    assert chinese_to_arabic("壹佰贰拾叁元肆角伍分") == 123.45
    assert chinese_to_arabic("一点五") == 1.5
    assert chinese_to_arabic("负五") == -5


def test_garbage_fail_closed():
    for bad in ("", "abc", "1e5", " 42 ", "1,000", None, True, 1.5, 10**16):
        assert arabic_to_chinese(bad) is None
    assert arabic_to_chinese("1234.567", "rmb") is None
    assert arabic_to_chinese(5, "bogus") is None
    for bad in ("", "abc", "123", "一万万", None, 123, "一" * 65):
        assert chinese_to_arabic(bad) is None
