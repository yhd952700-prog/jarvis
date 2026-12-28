"""locale-check-b 2026-12-28 guards.

Residual: duplicate/out-of-order language-tag subtags rode as a
second identity; OCR lang kept a local regex second judgement
(shadow spellings garbage, duplicates/reserved passed); Dropbox
locale/country and Zendesk locale rode raw text (junk, fullwidth
second identity, secret/bidi) instead of the locale authority.
"""
from src.ai.tools.oss_tools import ocr_tesseract
from src.common.locale_value import language_tag_or_none
from src.integrations.dropbox_adapter import DropboxUser
from src.integrations.zendesk_adapter import ZendeskAdapter


def test_tag_duplicate_and_disordered_subtags_refuse():
    for tag in ("zh-CN-CN", "en-US-US", "zh-Hans-Hans",
                "zh-CN-Hans", "zh-Hant-Hans", "de-CH-1901-1901",
                "es-419-419", "en-us-US"):
        assert language_tag_or_none(tag) is None, tag
    for tag, want in (("zh-Hans-CN", "zh-Hans-CN"),
                      ("de-CH-1901", "de-CH-1901"),
                      ("es-419", "es-419"),
                      ("zh-cmn-Hans-CN", "zh-cmn-Hans-CN"),
                      ("en-US-posix", "en-US-posix")):
        assert language_tag_or_none(tag) == want, tag


def test_ocr_lang_one_judgement():
    # Shadow spellings are the same code, not garbage: they pass
    # the language gate (then honestly report tesseract missing
    # or fail on the file, never "语言代码不合法").
    for lang in ("eng", "ENG", " eng ", "ｅｎｇ",
                 "eng+chi_sim", "ＥＮＧ＋ＣＨＩ＿ＳＩＭ"):
        out = ocr_tesseract("/tmp/nope.png", lang)
        assert "语言代码不合法" not in str(out), lang
    for lang in ("eng+eng", "chi_sim+chi_sim", "nul", "und",
                 "en", "eng+", "e\u200bng", 123, None,
                 "+".join(["eng"] * 30)):
        out = ocr_tesseract("/tmp/nope.png", lang)
        assert "语言代码不合法" in str(out), lang


def test_dropbox_locale_country_delegate_authority():
    u = DropboxUser(locale="ｅｎ－ＵＳ", country="ｕｓ")
    assert u.locale == "en-US" and u.country == "US"
    u = DropboxUser(locale="zh_hans_cn", country="cn")
    assert u.locale == "zh-Hans-CN" and u.country == "CN"
    for loc in ("junk locale!!", "sk-secret123456", "en\u202e-US",
                {"x": 1}, 123, None, ""):
        assert DropboxUser(locale=loc).locale == "", loc
    for ctry in ("USA", "U1", "sk-secret123", {"x": 1}, 12, ""):
        assert DropboxUser(country=ctry).country == "", ctry


def test_zendesk_locale_delegates_authority():
    z = object.__new__(ZendeskAdapter)
    assert z._parse_user({"locale": "ｅｎ－ＵＳ"}).locale == "en-US"
    assert z._parse_user({"locale": "zh_hans_cn"}).locale == \
        "zh-Hans-CN"
    for loc in ("sk-secret123456", "en\u202e", "junk locale!!",
                {"x": 1}, 123, None, ""):
        assert z._parse_user({"locale": loc}).locale == "", loc
