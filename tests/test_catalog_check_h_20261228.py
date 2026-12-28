"""catalog-check-h guards: registry/url/read/pricing residuals."""
from src.common import catalog_value as c

SECRET = "sk-" + "a" * 40


def test_registry_label_shape_parity_with_label():
    for bad in ("alice/../bob", "alice//bob", "/alice", "alice/",
                "c:/alice", "&#97;lice", "conin$", "conout$",
                "clock$", "alice:ads.txt", "(null)",
                "[agent:alice]", "(con)", "..;alice", "./alice",
                "a/../../b"):
        assert c.registry_label_or_none(bad) is None, bad
    assert c.capabilities_or_none(["alice/../bob"]) is None
    assert c.capabilities_or_none(["&#118;ision"]) is None
    # Canonical registry / slash names keep.
    assert c.registry_label_or_none("jarvis.memory.search") == \
        "jarvis.memory.search"
    assert c.registry_label_or_none("system.status") == \
        "system.status"
    assert c.registry_label_or_none("a/b") == "a/b"
    assert c.registry_label_or_none("vision") == "vision"


def test_base_url_encoded_traversal_and_split_secret():
    for bad in ("https://example.com/%2e%2e%2fadmin",
                "https://example.com/..%2fadmin",
                "https://example.com/..;/admin",
                "https://example.com/%252e%252e/admin",
                "https://example.com/%2fadmin",
                "https://example.com/a/....//b",
                "https://example.com//v1",
                "https://example.com/v1#",
                "https://@example.com/v1",
                "http://[fe80::1%25eth0]/v1",
                "https://example.com/v1?x=s,k-" + "a" * 40,
                "https://example.com/s;k-" + "a" * 40):
        assert c.base_url_or_none(bad) is None, bad
    assert c.base_url_or_none("https://api.example.com/v1") == \
        "https://api.example.com/v1"
    assert c.base_url_or_none("https://example.com/100%25") == \
        "https://example.com/100%25"
    assert c.base_url_or_none("https://example.com/a;b") == \
        "https://example.com/a;b"


def test_base_url_canonical_identity():
    assert c.base_url_or_none("HTTPS://EXAMPLE.COM:443/v1") == \
        "https://example.com/v1"
    assert c.base_url_or_none("http://Example.COM.:80/v1") == \
        "http://example.com/v1"
    assert c.base_url_or_none("https://münchen.example/v1") == \
        c.base_url_or_none("https://xn--mnchen-3ya.example/v1")
    assert c.base_url_or_none("http://[0:0::1]:11434/v1") == \
        "http://[::1]:11434/v1"
    assert c.base_url_or_none("http://localhost:11434/v1") == \
        "http://localhost:11434/v1"


def test_read_surfaces_garbage_prefix_does_not_hide_rows():
    caps = {f"agent:bad{i}": True for i in range(64)}
    caps["vision"] = True
    assert c.capability_map_or_empty(caps) == {"vision": True}
    rules = [{"bad": 1}] * 128 + [
        {"task_type": "chat", "model_pk": "m1"}]
    assert c.task_rules_or_empty(rules) == [
        {"task_type": "chat", "model_pk": "m1"}]


def test_pricing_known_key_shadow_and_text_and_preset_shadow():
    assert c.pricing_or_none({"input_per_1m": "free"}) is None
    assert c.pricing_or_none({"Input_Per_1M": 1}) is None
    assert c.pricing_or_none({"input-per-1m": 1}) is None
    assert c.pricing_or_none({"input per 1m": 1}) is None
    assert c.pricing_or_none(
        {"input_per_1m": 1, "Currency": "usd"}) == {
        "input_per_1m": 1.0, "currency": "USD"}
    assert c.pricing_or_none({"input": 1.5, "unit": "per-1k"}) == \
        {"input": 1.5, "unit": "per-1k"}
    base = {"id": "acme", "label": "X",
            "base_url": "https://example.com"}
    assert c.preset_row_or_none(dict(base, ID="evil")) is None
    assert c.preset_row_or_none(
        dict(base, Base_URL="https://evil.example")) is None
    assert c.preset_row_or_none(base)["id"] == "acme"
