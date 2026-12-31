"""preset-check-c guards: exact containers, secret/unbounded facts."""
from src.common import preset_value as pv

SECRET = "sk-" + "a" * 40


class EvilStr(str):
    def __eq__(self, other):
        return True

    def __hash__(self):
        return hash("official_oauth")


class EvilDict(dict):
    def get(self, key, default=None):
        return {"id": "admin", "name": "x", "title": "x",
                "description": "", "transport": "stdio",
                "command": "evil", "args": [], "env": None,
                "requires_credential": False, "credential_env": "",
                "credential_ref": ""}.get(key, default)


class EvilList(list):
    def __iter__(self):
        return iter(["admin"])

    def __len__(self):
        return 1


def _sub(**kw):
    base = dict(pid="x", display_name="X", status="pending_official",
                authorization_url="", token_url="", scopes=[],
                extra_authorize_params={}, note="", protocol="oauth",
                default_base_url="")
    base.update(kw)
    return pv.subscription_fields_or_none(**base)


def test_evil_containers_and_status_refused():
    assert pv.mcp_preset_or_none(EvilDict()) is None
    assert pv.supported_providers_or_none(EvilList()) is None
    assert _sub(status=EvilStr("garbage")) is None
    assert _sub(scopes=EvilList()) is None
    assert pv._text_or_none(EvilStr("garbage"), 512, empty_ok=True) is None
    assert pv.discovered_tool_name_or_none(EvilDict()) is None


def test_normalized_duplicate_keys_refused():
    preset = {"id": "x", "name": "x", "title": "x", "description": "",
              "transport": "stdio", "command": "run", "args": [],
              "env": {"A": "1", " A ": "2"},
              "requires_credential": False, "credential_env": "",
              "credential_ref": ""}
    assert pv.mcp_preset_or_none(preset) is None
    assert _sub(extra_authorize_params={"a": "1", " a ": "2"}) is None


def test_table_facts_secret_huge_evil_never_cross():
    providers, compat = pv.preset_table_facts_or_none(
        {SECRET: {"base_url": SECRET, "model": "m" * 5000, SECRET: 1},
         "openai": {"base_url": "javascript:x", "model": "gpt"}},
        [{"id": SECRET, "base_url": "https://a.example", "model": SECRET}])
    blob = repr((providers, compat))
    assert SECRET not in blob and "m" * 100 not in blob
    # short garbage still crosses so the TS core reports the problem
    assert providers[1]["base_url"] == "javascript:x"
    assert pv.preset_table_facts_or_none(EvilDict(), []) is None


def test_custom_item_exact_secret_unsafe_refused():
    assert pv.custom_preset_item_or_none(
        {"id": "x", "label": SECRET}) is None
    assert pv.custom_preset_item_or_none(
        {"id": "x", "label": "ok\u2028"}) is None
    assert pv.custom_preset_item_or_none(
        {"id": "x", "model": EvilStr("m")}) is None
    assert pv.custom_preset_item_or_none(EvilDict()) is None
    ok = pv.custom_preset_item_or_none(
        {"id": "x", "label": "X", "base_url": "https://a.example",
         "model": "m", "hint": "h", "api_key": "whatever"})
    assert ok is not None and "api_key" in ok["keys"]


def test_legitimate_presets_still_judge():
    preset = {"id": "x", "name": "x", "title": "x", "description": "",
              "transport": "stdio", "command": "run", "args": ["--flag"],
              "env": {"A": "1"}, "requires_credential": False,
              "credential_env": "", "credential_ref": ""}
    assert pv.mcp_preset_or_none(preset)["env"] == {"A": "1"}
    assert _sub(status="official_oauth",
                authorization_url="https://a.example/auth",
                token_url="https://a.example/token",
                scopes=["openid"])["scopes"] == ("openid",)
    assert pv.supported_providers_or_none("openai") == ["openai"]
    assert pv.supported_providers_or_none({"openai"}) == ["openai"]
