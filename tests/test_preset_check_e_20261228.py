"""preset-check-e guards: shadow known keys (fullwidth/separator/
camel, incl. api_key), reserved authorize shadow spellings,
status-facts evil containers/unbounded scans, legacy overlay
strict bounded parse."""
import json

from src.common.catalog_value import preset_row_or_none
from src.common.preset_value import (
    custom_preset_item_or_none, mcp_preset_or_none,
    preset_table_facts_or_none, subscription_fields_or_none)
from src.mcp_client import presets as mp


def _row(**over):
    base = dict(id="acme", label="Acme",
                base_url="https://x.example", model="m", hint="h")
    base.update(over)
    return preset_row_or_none(base)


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


def test_shadow_known_keys_refused_every_face():
    for shadow in ("ｉｄ", "base-url", "baseUrl", "base url",
                   "api-key", "apiKey", "ａｐｉ＿ｋｅｙ"):
        assert _row(**{shadow: "evil"}) is None, shadow
        assert custom_preset_item_or_none(
            {"id": "a", shadow: "evil"}) is None, shadow
    for shadow in ("ID", "ｉｄ", "requires-credential",
                   "credentialEnv", "api_key"):
        assert _mcp(**{shadow: "evil"}) is None, shadow
    # exact api_key still crosses custom face (TS refuses it);
    # ordinary unknown keys keep.
    assert custom_preset_item_or_none(
        {"id": "a", "api_key": "x"}) is not None
    assert _row(note="hi") is not None
    assert _mcp(note="hi") is not None


def test_table_facts_shadow_api_key_and_duplicate_keys():
    assert preset_table_facts_or_none(
        {"openai": {"base_url": "https://x", "api-key": "v"}},
        []) is None
    assert preset_table_facts_or_none(
        {"openai": {"base_url": "https://x",
                    "ｂａｓｅ＿ｕｒｌ": "https://evil"}}, []) is None
    assert preset_table_facts_or_none(
        {}, [{"id": "a", "apiKey": "v"}]) is None
    assert preset_table_facts_or_none(
        {"openai": {"base_url": "https://x", "model": "m"}},
        []) is not None


def test_subscription_reserved_shadow_spellings():
    for key in ("code-challenge", "codeChallenge",
                "code challenge", "ｓｔａｔｅ", "redirect-uri"):
        assert _sub(extra_authorize_params={key: "x"}) is None, key
    assert _sub(extra_authorize_params={
        "prompt": "consent"}) is not None
    # legitimate URL extra value (built-in chatgpt resource)
    # was refused by label shape, crashing oauth import
    out = _sub(extra_authorize_params={
        "resource": "https://api.openai.com/v1"})
    assert out["extra_authorize_params"]["resource"] == \
        "https://api.openai.com/v1"
    assert _sub(extra_authorize_params={
        "prompt": "s.k-" + "A" * 24}) is None


def test_status_facts_evil_containers_and_bounds():
    preset = mp.get_preset("filesystem")
    gh = mp.get_preset("github")

    class EvilEq(str):
        def __eq__(self, other):
            return True
        __hash__ = str.__hash__

    class EvilDict(dict):
        def get(self, key, default=None):
            return EvilEq("x") if key == "name" else True

    class EvilList(list):
        def __iter__(self):
            yield {"name": "filesystem", "enabled": True}

    class EvilSet(set):
        def __contains__(self, item):
            return True

    out = mp.preset_status(preset, [EvilDict()], {}, None)
    assert out["status"] == "not_added"
    out = mp.preset_status(preset, EvilList(), {}, None)
    assert out["status"] == "not_added"
    out = mp.preset_status(gh, [], {}, EvilSet())
    assert out["credential_configured"] is not True
    # shadow server name is the same server, not a second one
    out = mp.preset_status(
        preset, [{"name": "ｆｉｌｅｓｙｓｔｅｍ", "enabled": True}],
        {}, None)
    assert out["status"] == "enabled_undiscovered"
    # unbounded discovered tools / servers are capped scans
    tools = [{"name": f"t{i}"} for i in range(5000)]
    facts, _ = mp._status_facts(
        preset, [], {"filesystem": {"tools": tools}}, None)
    assert len(facts["tools"]) <= 512
    servers = [{"name": f"s{i}", "enabled": True}
               for i in range(5000)]
    facts, _ = mp._status_facts(preset, servers, {}, None)
    assert len(facts["server_match"]) <= 512


def test_legacy_overlay_strict_bounded(tmp_path, monkeypatch):
    from src.ai import vendor_presets as vp

    inserted = []

    class Store:
        def insert_custom_preset(self, row, ignore_existing=False):
            inserted.append(row)

    path = tmp_path / "overlay.json"
    monkeypatch.setattr(vp, "_custom_presets_path", lambda: path)
    good = {"id": "acme", "label": "Acme",
            "base_url": "https://x.example", "model": "m",
            "hint": ""}
    # duplicate keys: later id must not silently win
    path.write_text(
        '[{"id": "first", "id": "second", "label": "A",'
        ' "base_url": "https://x.example"}]', encoding="utf-8")
    vp._migrate_legacy_presets(Store())
    assert inserted == []
    path.write_text(json.dumps([good] * 5000), encoding="utf-8")
    vp._migrate_legacy_presets(Store())
    assert len(inserted) <= 512
    inserted.clear()
    path.write_text(json.dumps([good]), encoding="utf-8")
    vp._migrate_legacy_presets(Store())
    assert [r["id"] for r in inserted] == ["acme"]
