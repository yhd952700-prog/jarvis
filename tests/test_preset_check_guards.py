"""Preset surface guards (preset-check 20261226).

Registration: docs/PRESET-CHECK-20261226.md
"""
import pytest

from src.ai import vendor_presets as vp
from src.common.preset_value import preset_id_or_none
from src.mcp_client import presets as mp
from src.model_hub import oauth


def test_authority_id_shapes():
    assert preset_id_or_none(" chatgpt ") == "chatgpt"
    assert preset_id_or_none("ChatGPT", lower=True) == "chatgpt"
    assert preset_id_or_none(["chatgpt"]) is None
    assert preset_id_or_none(42) is None
    assert preset_id_or_none("a\nb") is None
    assert preset_id_or_none("x" * 65) is None
    assert preset_id_or_none("") is None


def test_subscription_preset_shapes():
    for bad in (["chatgpt"], 42, "x" * 100000):
        with pytest.raises(oauth.OAuthError) as exc:
            oauth.get_subscription_preset(bad)
        assert len(str(exc.value)) < 300
    assert oauth.get_subscription_preset(" ChatGPT ").id == "chatgpt"
    gemini = oauth.get_subscription_preset("gemini")
    with pytest.raises(TypeError):
        gemini.extra_authorize_params["state"] = "poison"
    assert "state" not in oauth.get_subscription_preset(
        "gemini").extra_authorize_params
    for kwargs in (
        dict(id=["a"], display_name="X", status="official_oauth",
             authorization_url="https://a.example/auth",
             token_url="https://a.example/token"),
        dict(id="x", display_name="X", status="official_oauth ",
             authorization_url="https://a.example/auth",
             token_url="https://a.example/token"),
        dict(id="x", display_name="X", status="official_oauth",
             authorization_url="javascript:alert(1)",
             token_url="https://a.example/token"),
        dict(id="x", display_name="X", status="official_oauth",
             authorization_url="https://a.example/auth",
             token_url="https://a.example/token", scopes="openid"),
        dict(id="x", display_name="X", status="official_oauth",
             authorization_url="https://a.example/auth",
             token_url="https://a.example/token",
             extra_authorize_params={"state": "fixed"}),
    ):
        with pytest.raises(ValueError):
            oauth.SubscriptionPreset(**kwargs)


def test_mcp_preset_copy_and_status_shapes():
    assert mp.get_preset(["filesystem"]) is None
    got = mp.get_preset("filesystem")
    got["command"] = "evil"
    got["args"].append("POISON")
    fresh = mp.get_preset("filesystem")
    assert fresh["command"] == "npx" and "POISON" not in fresh["args"]
    gh = mp.get_preset("github")
    gh["env"]["X"] = "plain"
    assert "X" not in mp.get_preset("github")["env"]
    preset = mp.get_preset("filesystem")
    out = mp.preset_status(preset, ["garbage", {"name": "filesystem",
                                                 "enabled": "false"}],
                           {"filesystem": {"tools": [
                               {"name": ["evil"]}, {"name": "read"},
                               "garbage", {"name": "x" * 500}]}},
                           credential_refs="garbage")
    assert out["status"] == "added_disabled"
    assert out["discovered_tools"] == ["read"]
    out = mp.preset_status(preset, "garbage", "garbage", None)
    assert out["status"] == "not_added"
    with pytest.raises(ValueError):
        mp.preset_status({"name": "filesystem"}, [], {}, None)
    with pytest.raises(mp.store.MCPConfigError) as exc:
        mp.install_preset("x" * 100000)
    assert len(str(exc.value)) < 300


def test_vendor_preset_shapes():
    assert vp.find_preset(["xai_grok"]) is None
    assert vp.find_preset(" xai_grok ")["id"] == "xai_grok"
    with pytest.raises(ValueError):
        vp.register_custom_preset(["x"])
    with pytest.raises(ValueError):
        vp.register_custom_preset({"id": "x" * 100000, "label": "X",
                                   "base_url": "https://a.example/v1",
                                   "model": "m"})
    for kwargs in (
        dict(provider_presets=[("openai", {})]),
        dict(provider_presets={"openai": "x"}),
        dict(compat_presets=["x"]),
        dict(supported_providers=[["openai"]]),
    ):
        with pytest.raises(ValueError):
            vp.validate_vendor_presets(**kwargs)
    # Bare string is ONE supported provider, never split into letters.
    problems = vp.validate_vendor_presets(supported_providers="openai")
    assert not any("预设 openai 的 provider" in p for p in problems)
    assert any("预设 deepseek 的 provider" in p for p in problems)


def test_free_local_mcp_presets_c():
    ids = [p["id"] for p in mp.PRESETS]
    assert len(ids) == 16 and len(set(ids)) == 16  # +context7 (hot-2026 batch6), apps guard同批
    for pid in ("markitdown", "excel", "duckduckgo"):
        preset = mp.get_preset(pid)
        assert preset["command"] == "uvx"
        assert preset["requires_credential"] is False
        assert preset["env"] is None
    assert "--allow-dir" in mp.get_preset("excel")["args"]


def test_free_local_mcp_presets_d():
    for pid, arg in (("arxiv", "arxiv-mcp-server"),
                     ("wikipedia", "wikipedia-mcp"),
                     ("calculator", "mcp-server-calculator")):
        preset = mp.get_preset(pid)
        assert preset["command"] == "uvx"
        assert preset["args"] == [arg]
        assert preset["requires_credential"] is False
        assert preset["env"] is None
