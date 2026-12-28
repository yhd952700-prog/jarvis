"""Provider-check-i guards: shadow identity / secret-key compounds."""
import math

from src.common import provider_value as p


def test_fullwidth_and_homoglyph_identity_canonical():
    assert p.name_or_default("ｏｐｅｎａｉ") == "openai"
    assert p.model_or_none("ｇｐｔ-４") == "gpt-4"
    assert p.provider_or_none("оpenai") is None  # cyrillic o
    assert p.provider_type_or_none("ｏｐｅｎａｉ") == "openai"
    assert p.timestamp_or_none("２０２６-01-01T00:00:00Z") \
        == "2026-01-01T00:00:00Z"
    assert p.name_or_default("café") == "café"
    assert p.model_or_none("llama3:8b") == "llama3:8b"
    assert p.model_or_none("openai/gpt-4") == "openai/gpt-4"


def test_reserved_and_pure_punctuation_identity_rejected():
    for bad in ("null", "none", "undefined", "n/a",
                "__unassigned__", "global_legacy", "role:admin",
                "ｎｕｌｌ", "!!!", "---"):
        assert p.provider_or_none(bad) is None, bad
        assert p.model_or_none(bad) is None, bad
    # Free text keeps ordinary words.
    assert p.text_or_default("null") == "null"


def test_secret_key_compounds_never_ride():
    kwargs = p.judged_kwargs({
        "apikey": "hunter2value", "accesstoken": "abc123value",
        "clientsecret": "xyzvalue", "privatekey": "pemvalue",
        "api.key": "hunter2value", "author": "king",
        "temperature": -0.0})
    assert kwargs == {"author": "king", "temperature": 0.0}
    assert math.copysign(1.0, kwargs["temperature"]) == 1.0
    caps = p.capabilities_or_empty(
        {"api_key": "hunter2value", "vision": True})
    assert caps == {"vision": True}
    msgs = p.judged_chat_messages(
        [{"role": "user", "content": [
            {"type": "text", "apikey": "hunter2value",
             "text": "hi"}]}],
        {"user"}, allow_block_content=True)
    assert msgs == [{"role": "user", "content": [
        {"type": "text", "text": "hi"}]}]


def test_negative_zero_normalized():
    for value in (p.price_or_none(-0.0), p.latency_ms_or_none(-0.0)):
        assert value == 0.0 and math.copysign(1.0, value) == 1.0


def test_credential_ref_windows_alias_segments():
    assert p.credential_ref_or_none("vault://space/CON") is None
    assert p.credential_ref_or_none("vault://space/ref:stream") is None
    assert p.credential_ref_or_none("vault://space/ref.") is None
    assert p.credential_ref_or_none("vault://space/ref") \
        == "vault://space/ref"
    assert p.api_key_or_empty("ｓｋ-abc123") == ""


def test_base_url_canonical_and_traversal():
    assert p.base_url_or_none("HTTPS://EXAMPLE.COM:443/v1") \
        == "https://example.com/v1"
    assert p.base_url_or_none("https://ｅｘａｍｐｌｅ.com/v1") \
        == "https://example.com/v1"
    assert p.base_url_or_none("https://example.com/../admin") is None
    assert p.base_url_or_none(
        "https://example.com/%2e%2e/admin") is None
    assert p.database_url_for_display(
        "postgres://u:p@-bad-.example..com/db") == ""


def test_evil_allowed_roles_never_runs_hook():
    class EvilSet(set):
        def __iter__(self):
            raise RuntimeError("hook ran")

    assert p.judged_chat_messages(
        [{"role": "user", "content": "hi"}], EvilSet({"user"})) == []
