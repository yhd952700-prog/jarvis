from src.common.language_tag import language_tag_info


def test_language_tag_standardizes_and_splits():
    info = language_tag_info("ZH_hans_cn")
    assert info is not None
    assert info["standardized"] == "zh-Hans-CN"
    assert info["language"] == "zh"
    assert info["script"] == "Hans"
    assert info["territory"] == "CN"
    assert info["variants"] == []
    assert info["extensions"] == []
    assert info["private_use"] is False


def test_language_tag_legacy_and_variants():
    assert language_tag_info("i-klingon")["standardized"] == "tlh"
    assert language_tag_info("iw")["language"] == "he"
    info = language_tag_info("de-CH-1901")
    assert info["variants"] == ["1901"]
    info = language_tag_info("en-US-u-ca-buddhist")
    assert info["extensions"] == ["u-ca-buddhist"]
    info = language_tag_info("x-twain")
    assert info["standardized"] == "x-twain"
    assert info["private_use"] is True
    assert info["language"] is None
    info = language_tag_info("und-Latn")
    assert info["language"] is None
    assert info["script"] == "Latn"


def test_language_tag_fail_closed():
    assert language_tag_info("") is None
    assert language_tag_info("not a tag!!") is None
    assert language_tag_info("en--US") is None
    assert language_tag_info("123") is None
    assert language_tag_info("a" * 65) is None
    assert language_tag_info(None) is None
    assert language_tag_info(12345) is None
    assert language_tag_info(b"en-US") is None
