"""Guards: Chinese-to-pinyin via pypinyin single exit (patrol-r)."""
from src.common.pinyin_convert import pinyin_initials, to_pinyin


def test_to_pinyin_chinese_and_polyphone():
    assert to_pinyin("贾维斯工作台") == "jia wei si gong zuo tai"
    assert to_pinyin("重庆银行") == "chong qing yin hang"
    assert to_pinyin("中文", tones=True) == "zhōng wén"


def test_initials_and_mixed():
    assert pinyin_initials("贾维斯工作台") == "jwsgzt"
    assert to_pinyin("hello世界123") == "hello shi jie 123"


def test_blind_random_and_garbage():
    import random

    rng = random.Random(20261229)
    chars = [rng.choice("中文拼音测试贾维斯") for _ in range(5)]
    out = to_pinyin("".join(chars))
    assert out is not None and len(out.split()) == 5
    assert to_pinyin(None) is None
    assert to_pinyin(True) is None
    assert to_pinyin("") == ""
    assert pinyin_initials(None) is None
    assert pinyin_initials("") == ""
