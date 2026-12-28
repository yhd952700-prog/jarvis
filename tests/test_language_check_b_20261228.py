"""language-check-b 20261228 guards.

Box user language and Stripe preferred_locales rode raw text
beside the locale authority: junk/"null"/fullwidth/underscore
spellings presented as languages, shadow duplicates
("en"/"EN") coexisted. Delegate locale_value sole authority.
"""
from src.common.locale_value import language_tags_or_empty
from src.integrations.box_adapter import BoxUser
from src.integrations.stripe_adapter import StripeAdapter


def test_box_language_delegates_locale_authority():
    assert BoxUser(language="en").language == "en"
    assert BoxUser(language="EN").language == "en"
    assert BoxUser(language="ｅｎ").language == "en"
    assert BoxUser(language="zh_CN").language == "zh-CN"
    assert BoxUser(language="zh-Hans-CN").language == "zh-Hans-CN"
    for junk in ("not a language!!", "null", "none", "x" * 40,
                 123, True, ["en"], "", None):
        assert BoxUser(language=junk).language == "en", junk


def test_language_tags_list_normalized_deduped_bounded():
    assert language_tags_or_empty(
        ["en", "EN", "ｅｎ", "zh_CN", "fr-FR", "en"]) == [
            "en", "zh-CN", "fr-FR"]
    assert language_tags_or_empty(
        ["not a language!!", "null", "x" * 100, 123, True,
         None]) == []
    assert language_tags_or_empty("en") == []
    assert language_tags_or_empty(None) == []
    many = ["en"] * 5000 + ["fr"]
    assert language_tags_or_empty(many) == ["en"]


def test_stripe_preferred_locales_delegate():
    adapter = StripeAdapter.__new__(StripeAdapter)
    customer = adapter._parse_customer({
        "id": "cus_1",
        "preferred_locales": [
            "en", "EN", "ｅｎ", "zh_CN", "not a language!!",
            "null", "en", "fr-FR"]})
    assert customer.preferred_locales == ["en", "zh-CN", "fr-FR"]
    customer = adapter._parse_customer({
        "id": "cus_1", "preferred_locales": "en"})
    assert customer.preferred_locales == []
