"""Discovery-check f: shadow/invisible/consistency residuals."""
from src.common.discovery_value import (
    display_name_or_none, host_class_or_none, model_id_or_none,
    numeric_host_ok, protocol_or_empty, string_set_or_empty,
    upstream_text_or_empty)

TOK = "A" * 24


def test_fullwidth_is_same_identity_not_shadow():
    assert protocol_or_empty("ｏｐｅｎａｉ") == "openai"
    assert display_name_or_none("ＧＰＴ-５") == "GPT-5"
    assert model_id_or_none("ｇｐｔ-５") == "gpt-5"
    assert string_set_or_empty(["ｃｈａｔ", "chat"]) == {"chat"}


def test_mixed_homoglyph_and_fillers_rejected():
    assert protocol_or_empty("opena\u0456") == ""
    assert protocol_or_empty("openai\u2800") == ""
    assert display_name_or_none("GPT\u3164") == None
    assert display_name_or_none("\u2800\u2800") == None
    assert model_id_or_none("gpt-\u0455") == None
    assert model_id_or_none("gpt\u2800") == None
    assert string_set_or_empty(["ch\u0430t", "chat\u2800"]) == set()
    # Pure non-Latin names keep.
    assert display_name_or_none("Москва") == "Москва"


def test_no_substance_and_reserved_model_rejected():
    assert protocol_or_empty("!!!") == ""
    assert display_name_or_none("!!!") == None
    assert model_id_or_none("!!!") == None
    assert string_set_or_empty(["!!!"]) == set()
    assert model_id_or_none("global_legacy") == None
    assert model_id_or_none("role:admin") == None
    assert display_name_or_none("★") == "★"


def test_separator_split_secret_rejected():
    assert display_name_or_none(f"sk-|{TOK}") == None
    assert display_name_or_none(f"s.k.-{TOK}") == None
    assert model_id_or_none(f"sk_-{TOK}") == None
    assert string_set_or_empty([f"sk:|{TOK}"]) == set()
    assert display_name_or_none("docs/guide: intro") == "docs/guide: intro"


def test_upstream_fillers_drop_and_host_shadow_fails_closed():
    assert upstream_text_or_empty("sk-\u2800" + TOK) == "sk-" + TOK
    assert upstream_text_or_empty("sk-\u3164" + TOK) == "sk-" + TOK
    assert host_class_or_none("http://l\u043ecalhost/v1") == "private"
    assert host_class_or_none("http://local\u200bhost/v1") == "private"
    assert host_class_or_none("http://localhost\u2800/v1") == "private"
    assert host_class_or_none("http://localhost/v1") == "loopback"
    assert numeric_host_ok("９９９.９９９.９９９.９９９") is False
    assert numeric_host_ok("１２７.０.０.１") is True
