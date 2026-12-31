"""ci-guard-value-cluster8: @/$ leet letters read true word.

shadow_word/provider/credential shadow keys translated leet
after squashing stripped ``@``/``$``, so ``un@ssigned`` /
``@uthor`` / ``$ecret`` never read their true word beside
the digit-leet spellings that already did.
"""
from src.common.catalog_value import _leet_reserved_refused, label_or_none
from src.common.credential_value import _shadow_key as credential_key
from src.common.principal_names import reserved_principal_identity
from src.common.provider_value import _shadow_key as provider_key
from src.common.retention_value import reserved_word_is, shadow_word


def test_at_dollar_leet_reads_true_word():
    assert shadow_word("un@ssigned") == "unassigned"
    assert shadow_word("glob@l") == "global"
    assert shadow_word("$ecret") == "secret"
    assert shadow_word("p@$$word") == "password"
    # Encoded/fullwidth spellings fold the same way.
    assert shadow_word("un%40ssigned") == "unassigned"
    assert shadow_word("un&#64;ssigned") == "unassigned"
    assert shadow_word("＠uthor") == "author"
    assert shadow_word("４uthor") == "author"
    assert shadow_word("h31d") == "held"


def test_reserved_faces_refuse_at_dollar_leet():
    assert reserved_word_is("h3ld", "held")
    assert _leet_reserved_refused("un@ssigned")
    assert _leet_reserved_refused("glob@l_legacy")
    assert reserved_principal_identity("un@ssigned")
    assert reserved_principal_identity("global_leg@cy")
    assert label_or_none("un@ssigned") is None


def test_shadow_key_faces_agree():
    assert provider_key("@uthor") == provider_key("author")
    assert provider_key("$ecret") == provider_key("secret")
    assert credential_key("@uthor") == credential_key("author")
    assert credential_key("p@ssword") == credential_key("password")


def test_benign_keeps():
    assert shadow_word("alice") == "alice"
    assert shadow_word("held") == "held"
    assert not reserved_principal_identity("alice")
    assert not reserved_principal_identity("alice-42")
    assert label_or_none("alice") == "alice"
    assert provider_key("author") == "author"
    assert provider_key("tokencount") == "tokencount"
