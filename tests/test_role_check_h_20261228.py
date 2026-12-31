"""Role-check-h: wrapped/leet role words + shadow keys.

Wrapped/leet/dot-slash collaboration roles (【chief】/ch13f/
c.hief) read unknown beside the shadow spelling that folded
true -- a wrapped chief was invisible to demotion.  Namespace/
wrapped/leet shadow keys (account:collaboration_role /
【collaboration_role】 / c0llaboration_role) were ignored, so
an explicit member let the legacy is_chief flag grant chief.
Space adm1n/v13wer (1-as-i) read unknown beside own3r.
"""
from src.common.role_value import (
    bot_collaboration_role, config_collaboration_role,
    config_role_specified, is_chief_config,
    parse_collaboration_role)
from src.company_space.roles import parse_space_role


def test_wrapped_leet_collaboration_role_reads_true():
    for word in ("【chief】", "[chief]", "《chief》", "「chief」",
                 "ch13f", "ch1ef", "c.hief", "ch/ief", "chief。",
                 "chief•"):
        assert parse_collaboration_role(word, default=None) == "chief", word
    assert parse_collaboration_role("l34d", default=None) == "lead"
    assert parse_collaboration_role("m3mber", default=None) == "member"
    assert parse_collaboration_role("【observer】", default=None) == "member"
    assert parse_collaboration_role("0bserver", default=None) == "member"
    # Garbage / spaced / namespace spellings stay invalid.
    for word in ("superuser", "chief member", "ch ief",
                 "account:chief", "human密chief", "nu11"):
        assert parse_collaboration_role(word, default=None) is None, word
    assert parse_collaboration_role("chief", default=None) == "chief"


def test_shadow_collaboration_key_wins_over_legacy_flag():
    for key in ("account:collaboration_role",
                "human密collaboration_role",
                "【collaboration_role】", "collaboration_role#",
                "@collaboration_role", "c0llaboration_role"):
        config = {"identity": {key: "member", "is_chief": True}}
        assert config_collaboration_role(config) == "member", key
        assert is_chief_config(config) is False, key
        assert config_role_specified(config) is True, key
    # Duplicate shadow declaration beside exact conflicts closed.
    dup = {"identity": {"collaboration_role": "member",
                        "account:collaboration_role": "chief"}}
    assert config_collaboration_role(dup) == ""
    assert is_chief_config(dup) is False
    # Lone shadow is_chief is the same flag; exact legacy keeps.
    assert is_chief_config({"identity": {"【is_chief】": True}}) is True
    assert is_chief_config({"identity": {"is_ch13f": True}}) is True
    assert is_chief_config({"identity": {"is_chief": True}}) is True


def test_shadow_identity_and_advanced_keys_same_field():
    for key in ("account:identity", "【identity】", "identity#",
                "@identity", "1dentity", "human密identity"):
        config = {key: {"collaboration_role": "chief"}}
        assert config_collaboration_role(config) == "chief", key
        dup = {"identity": {"collaboration_role": "member"},
               key: {"collaboration_role": "chief"}}
        assert is_chief_config(dup) is False, key
    for key in ("account:advanced_config", "【advanced_config】",
                "advanced_config#", "advanc3d_config"):
        bot = {key: {"identity": {"collaboration_role": "chief"}}}
        assert bot_collaboration_role(bot) == "chief", key


def test_space_role_one_as_i_leet_reads_true():
    assert parse_space_role("adm1n") == "admin"
    assert parse_space_role("v13wer") == "viewer"
    assert parse_space_role("own3r") == "owner"
    assert parse_space_role("superuser") is None
    assert parse_space_role("account:owner") is None
