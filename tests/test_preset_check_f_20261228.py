"""preset-check-f guards: residual new shapes (2026-12-28)."""
from src.common.catalog_value import shadow_known_key
from src.common.preset_value import (
    custom_preset_item_or_none, mcp_preset_or_none,
    preset_id_or_none, preset_table_facts_or_none,
    subscription_fields_or_none, supported_providers_or_none)

QP_SECRET = "=73k-" + "a" * 24


def _sub(**kw):
    args = dict(
        pid="chatgpt", display_name="ChatGPT",
        status="official_oauth",
        authorization_url="https://example.com/auth",
        token_url="https://example.com/token", scopes=["openid"],
        extra_authorize_params={}, note="", protocol="oauth",
        default_base_url="https://api.example.com/v1")
    args.update(kw)
    return subscription_fields_or_none(**args)


def _mcp(**kw):
    args = dict(id="fs", name="fs", title="FS", description="d",
                transport="stdio", command="npx", args=[], env=None,
                requires_credential=False, credential_env="",
                credential_ref="")
    args.update(kw)
    return mcp_preset_or_none(args)


def test_injection_separator_identity_refused():
    for bad in ("alice;bob", "alice|bob", "alice,bob",
                "alice?bob", "alice#bob"):
        assert preset_id_or_none(bad) is None
    assert supported_providers_or_none(["openai;evil"]) is None
    assert supported_providers_or_none("openai|evil") is None
    assert _sub(scopes=["openid;admin"]) is None
    assert _mcp(credential_env="API_KEY;evil",
                requires_credential=True) is None
    assert _mcp(env={"A;B": "x"}) is None
    # legitimate spellings keep
    assert preset_id_or_none("llama3:8b") == "llama3:8b"
    assert preset_id_or_none("AT&T") == "AT&T"
    assert preset_id_or_none("mary-ann") == "mary-ann"
    assert supported_providers_or_none(["openai"]) == ["openai"]


def test_encoded_shadow_known_key_refused():
    for key in ("&#97;pi_key", "%61pi_key", r"\u0061pi_key",
                "=61pi_key", "api&#95;key"):
        assert shadow_known_key(key, ("id", "api_key")), key
        assert custom_preset_item_or_none(
            {"id": "x", key: "y"}) is None
        assert preset_table_facts_or_none(
            {"p": {key: "y"}}, []) is None
    # exact api_key still crosses for the TS core to refuse
    assert custom_preset_item_or_none(
        {"id": "x", "api_key": "y"}) is not None
    assert custom_preset_item_or_none(
        {"id": "x", "note": "y"}) is not None


def test_sensitive_synonym_key_refused():
    for key in ("database_url", "connection_string"):
        assert custom_preset_item_or_none(
            {"id": "x", key: "y"}) is None
        assert preset_table_facts_or_none(
            {"p": {key: "y"}}, []) is None
        assert _sub(extra_authorize_params={key: "y"}) is None
    assert _sub(extra_authorize_params={
        "resource": "https://api.openai.com/v1"}) is not None
    assert custom_preset_item_or_none(
        {"id": "x", "token_count": "3"}) is not None


def test_qp_secret_never_rides():
    assert _sub(extra_authorize_params={
        "resource": QP_SECRET}) is None
    assert custom_preset_item_or_none(
        {"id": "x", "label": "X", "hint": QP_SECRET}) is None
    providers, _ = preset_table_facts_or_none(
        {"p": {"id": "x", "model": QP_SECRET}}, [])
    assert providers[0]["model"] is None
    assert custom_preset_item_or_none(
        {"id": "x", "label": "X", "hint": "a=20b prose"}) is not None


def test_encoded_vocabulary_reads_true_word():
    judged = _sub(status="official&#95;oauth",
                  protocol="o&#97;uth",
                  scopes=["open&#105;d", "openid"])
    assert judged is not None
    assert judged["status"] == "official_oauth"
    assert judged["protocol"] == "oauth"
    assert judged["scopes"] == ("openid",)
    assert _mcp(transport="std&#105;o")["transport"] == "stdio"
    assert _sub(status="official&#95;evil") is None


def test_legitimate_preset_surfaces_keep():
    assert _mcp() is not None
    assert _mcp(env={"PATH": "x"}, credential_env="API_KEY",
                requires_credential=True) is not None
    assert _sub() is not None
    providers, compat = preset_table_facts_or_none(
        {"openai": {"id": "openai", "model": "llama3:8b",
                    "base_url": "https://api.example.com/v1"}}, [])
    assert providers[0]["model"] == "llama3:8b"
