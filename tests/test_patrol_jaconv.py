from src.common.kana_text import (
    hiragana_to_katakana,
    kana_to_romaji,
    katakana_to_hiragana,
    to_fullwidth,
    to_halfwidth,
)


def test_kana_conversion():
    assert hiragana_to_katakana("こんにちは") == "コンニチハ"
    assert katakana_to_hiragana("コンニチハ") == "こんにちは"
    assert kana_to_romaji("こんにちは") == "konnichiha"
    assert kana_to_romaji("ありがとう") == "arigatou"


def test_width_conversion():
    assert to_halfwidth("ＡＢＣ１２３コンニチハ") == "ABC123ｺﾝﾆﾁﾊ"
    assert to_fullwidth("ABC123ｺﾝﾆﾁﾊ") == "ＡＢＣ１２３コンニチハ"
    assert to_fullwidth(to_halfwidth("テスト")) == "テスト"


def test_fail_closed():
    assert hiragana_to_katakana(None) is None
    assert katakana_to_hiragana(123) is None
    assert kana_to_romaji(b"abc") is None
    assert to_halfwidth("あ" * 100001) is None
    assert to_fullwidth(object()) is None
