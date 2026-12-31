from src.common.zh_segment import segment_zh, zh_keywords


def test_segment_zh_real_words():
    out = segment_zh("南京市长江大桥")
    assert out is not None and "南京市" in out and "长江大桥" in out
    out2 = segment_zh("智能员工平台帮主人干活")
    assert out2 is not None and "智能" in out2 and "员工" in out2
    kw = zh_keywords("贾维斯是智能员工平台，贾维斯帮主人干活，员工平台提高效率", 5)
    assert kw is not None and 1 <= len(kw) <= 5 and "员工" in kw


def test_segment_zh_fail_closed():
    # Upstream passes lone surrogates through and scans unbounded
    # text; the exit must refuse both, never fabricate tokens.
    assert segment_zh("\ud800abc") is None
    assert segment_zh("测" * 20001) is None
    assert segment_zh("") is None
    assert segment_zh("   ") is None
    assert segment_zh(None) is None
    assert segment_zh(123) is None
    assert zh_keywords("", 5) is None
    assert zh_keywords("智能员工平台", 0) is None
    assert zh_keywords("智能员工平台", 101) is None
    assert zh_keywords("智能员工平台", True) is None
