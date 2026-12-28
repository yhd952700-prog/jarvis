"""preset-check-d guards: namespace/windows/encoded preset ids,
case-shadow duplicates, custom split-secret/shadow keys."""
from src.common.preset_value import (
    custom_preset_item_or_none, mcp_preset_or_none,
    preset_id_or_none, subscription_fields_or_none,
    supported_providers_or_none)

TOK = "A" * 24


def _mcp(**over):
    base = dict(id="x", name="x", title="X", description="",
                transport="stdio", command="uvx", args=[], env=None,
                requires_credential=False, credential_env="",
                credential_ref="")
    base.update(over)
    return mcp_preset_or_none(base)


def _sub(**over):
    kw = dict(pid="chatgpt", display_name="ChatGPT",
              status="pending_official", authorization_url="",
              token_url="", scopes=[], extra_authorize_params={},
              note="", protocol="oauth", default_base_url="")
    kw.update(over)
    return subscription_fields_or_none(**kw)


def test_preset_id_namespace_windows_encoded_refused():
    for bad in ("agent:alice", "human/alice", "agent.alice",
                "CON", "con.txt", "nul", "alice%3aads",
                "alice.", "CON:ads"):
        assert preset_id_or_none(bad) is None, bad
    for good in ("filesystem", "llama3:8b", "chrome-devtools",
                 "café", "100%"):
        assert preset_id_or_none(good) is not None, good


def test_mcp_env_case_shadow_duplicate_refused():
    assert _mcp(env={"PATH": "a", "path": "b"}) is None
    assert _mcp(env={"PATH": "a", "HOME": "b"}) is not None


def test_subscription_case_shadow_and_encoded_params():
    out = _sub(scopes=["openid", "OPENID"])
    assert out["scopes"] == ("openid",)
    assert _sub(extra_authorize_params={
        "prompt": "consent", "PROMPT": "login"}) is None
    assert _sub(extra_authorize_params={"state%5f": "x"}) is None
    assert _sub(extra_authorize_params={"prompt": "consent"}) is not None


def test_supported_case_shadow_deduped():
    assert supported_providers_or_none(
        ["openai", "OPENAI"]) == ["openai"]


def test_custom_namespace_split_secret_shadow_key():
    assert custom_preset_item_or_none(
        {"id": "agent:alice", "label": "A"}) is None
    assert custom_preset_item_or_none(
        {"id": "a", "hint": "s.k-" + TOK}) is None
    assert custom_preset_item_or_none(
        {"id": "a", "ｉｄ": "b"}) is None
    assert custom_preset_item_or_none(
        {"id": "acme", "label": "Acme",
         "base_url": "https://x.example"}) is not None
