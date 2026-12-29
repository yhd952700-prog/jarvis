"""Session check n: leet/wrapped/variant keys, pure-invisible
text, stored-config garbage prefix, lifecycle shadow keys."""
from src.common import session_value as sv

VS = "\ufe0f"
ZWJ = "\u200d"
COMB = "\u0301"


def test_params_shadow_sensitive_keys_refused():
    for key in ("p@ssword", "s3cret", "t0ken", "api-k3y",
                "passw0rd", "[password]", "«password»",
                "token∶", "my password"):
        assert sv.session_params_or_none({key: "hunter2"}) is None, key
    assert sv.session_params_or_none(
        {"outer": {"p@ssword": "hunter2"}}) is None
    # Exact secret-named keys stay for drop-by-name consumers;
    # innocent keys stay legitimate.
    assert sv.session_params_or_none({"api_key": "x"}) == {"api_key": "x"}
    assert sv.session_params_or_none({"token_count": 3}) == {
        "token_count": 3}
    assert sv.session_params_or_none({"author": "alice"}) == {
        "author": "alice"}
    assert sv.session_params_or_none({"sha256": "abc"}) == {"sha256": "abc"}


def test_params_wrapped_shadow_duplicate_refused():
    assert sv.session_params_or_none(
        {"name": "alice", "[name]": "bob"}) is None
    assert sv.session_params_or_none(
        {"name": "alice", "«name»": "bob"}) is None
    assert sv.session_params_or_none({"name": "alice"}) == {"name": "alice"}


def test_pure_invisible_text_refused():
    assert sv.session_preview_or_none(VS * 2) is None
    assert sv.session_preview_or_none(ZWJ * 2) is None
    assert sv.session_preview_or_none(COMB * 2) is None
    assert sv.session_header_text_or_none(VS, 128) is None
    assert sv.session_text_clean(VS, 128) == ""
    assert sv.session_params_or_none({"note": VS + ZWJ}) is None
    assert sv.session_command_or_none(["run", VS]) is None
    assert sv.session_preview_or_none("hello 👋") == "hello 👋"
    assert sv.session_preview_or_none("👋" + VS) is not None
    assert sv.session_params_or_none({"note": "café ok"}) == {
        "note": "café ok"}
    assert sv.session_params_or_none({"note": ""}) == {"note": ""}


def test_stored_config_shadow_key_and_garbage_prefix():
    assert sv.stored_config_principal(
        {"«principal»": "alice"}) == "alice"
    assert sv.stored_config_principal(
        {"princip⁄al": "alice"}) == "alice"
    assert sv.stored_config_principal(
        {"principal": "alice", "«principal»": "bob"}) is None
    settings = {f"k{i}": 1 for i in range(100001)}
    settings["principal"] = "alice"
    assert sv.stored_config_principal(settings) == "alice"
    assert sv.stored_config_principal({"principal": "alice"}) == "alice"


def test_lifecycle_encoded_and_shadow_keys():
    assert sv.lifecycle_verdict_or_none(
        "enabled", {"action": "enabled", "enabl&#101;d": True}
    ) == {"action": "enabled", "enabled": True}
    assert sv.lifecycle_verdict_or_none(
        "enabled", {"acti&#111;n": "enabled", "enabled": True}
    ) == {"action": "enabled", "enabled": True}
    # Shadow contradiction never rides beside the exact field.
    assert sv.lifecycle_verdict_or_none(
        "enabled", {"action": "enabled", "enabled": True,
                    "enabl&#101;d": False}) is None
    assert sv.lifecycle_verdict_or_none(
        "x", {"action": "raise", "source": "good",
              "sour&#99;e": "bad"}) is None
    garbage = {f"k{i}": 1 for i in range(1000)}
    garbage.update({"action": "enabled", "enabled": True})
    assert sv.lifecycle_verdict_or_none("enabled", garbage) is None


def test_leet_variant_secret_label_refused():
    assert sv.session_label_or_none(
        "p@ssword hunter2secret", 128) is None
    assert sv.session_preview_or_none(
        "p@ssword: hunter2secret") is None
    assert sv.session_command_or_none(
        ["run", "p@ssword=hunter2secret"]) is None
    assert sv.session_command_or_none(
        ["run", "token∶", "abc123secretvalue"]) is None
    assert sv.session_label_or_none("password manager", 128) is not None
    assert sv.session_label_or_none("token count is 3", 128) is not None
