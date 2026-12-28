from src.common import provider_value as p

S = "sk-" + "A" * 40


def test_shadow_identity_canonical():
    assert p.name_or_default("cafe\u0301") == p.name_or_default("caf\u00e9")
    assert p.name_or_default("my\u00a0provider") == "my provider"
    assert p.name_or_default("admin\u034f") == "provider"
    assert p.name_or_default("admin\ufe0f") == "provider"
    assert p.name_or_default("admin\ufdd0") == "provider"
    assert p.name_or_default("\u0301\u0301") == "provider"
    assert p.name_or_default("\u200d") == "provider"
    assert p.health_key_or_empty("cafe\u0301") == p.health_key_or_empty("caf\u00e9")
    assert p.reason_or_unknown("ok\u034f") == "unknown"
    # legitimate ZWNJ/ZWJ names retained
    assert p.name_or_default("a\u200cb") == "a\u200cb"


def test_garbage_defaults_never_ride():
    assert p.name_or_default(None, S) == "provider"
    assert p.model_or_default(None, ["x"]) == "default"
    assert p.text_or_default(None, S) == ""
    assert p.retries_or_default("x", 999) == 10
    assert p.retries_or_default("x", "y") == 3
    assert p.max_tokens_or_default("x", 10**30) == 1000
    assert p.name_or_default(None, "?") == "?"


def test_base_url_host_shape():
    assert p.base_url_or_none("https://example..com/v1") is None
    assert p.base_url_or_none("https://-bad-.com/v1") is None
    assert p.base_url_or_none("https://999.999.999.999/v1") is None
    assert p.base_url_or_none("https://%65xample.com/v1") is None
    assert p.base_url_or_none("https://api.example.com/v1")
    assert p.base_url_or_none("http://localhost:11434/v1")
    assert p.base_url_or_none("http://127.0.0.1:11434/v1")
    assert p.base_url_or_none("https://example.com./v1")


def test_timestamp_real_past():
    assert p.timestamp_or_none("banana") is None
    assert p.timestamp_or_none("9999-01-01T00:00:00Z") is None
    assert p.timestamp_or_none("2026-08-25") is None
    assert p.timestamp_or_none("2026-08-25T00:00:00Z")


def test_kwargs_capabilities_bounded_dedup():
    assert p.judged_kwargs({"temperature": 1e308}) == {}
    assert p.judged_kwargs({"cafe\u0301": 1, "caf\u00e9": 2}) == {"caf\u00e9": 1}
    assert p.judged_kwargs({"note": "sk-\u00a0" + "A" * 40}) == {}
    assert p.capabilities_or_empty({"x": 1e308}) == {}
    assert p.labels_or_derived("x", [S, 123]) == []


def test_credential_ref_and_key_shape():
    assert p.credential_ref_or_none("../other") is None
    assert p.credential_ref_or_none("a/../b") is None
    assert p.credential_ref_or_none("/abs") is None
    assert p.credential_ref_or_none("connctr/github") == "connctr/github"
    assert p.api_key_or_empty("abc\u034fdef") == ""
    assert p.database_url_for_display(
        "postgres://u:p@example.com/db\u034f") == ""
