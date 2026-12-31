"""catalog-check-g guards: case-shadow/allow-flag/url residuals."""
from src.common import catalog_value as c

SECRET = "sk-" + "a" * 40


def test_label_allow_flags_exact_and_split_secret():
    assert c.label_or_none(SECRET, allow_secret="false") is None
    assert c.label_or_none(SECRET, allow_secret=1) is None
    assert c.label_or_none("null", allow_reserved="false") is None
    assert c.label_or_none("\u0301alice") is None
    for sep in ("@", "#", "_", "+"):
        assert c.label_or_none("sk" + sep + "-" + "a" * 40) is None
    assert c.label_or_none("s_k-" + "a" * 40) is None
    assert c.label_or_none("café model") == "café model"
    assert c.label_or_none("llama3:8b") == "llama3:8b"


def test_case_shadow_duplicates_converge():
    assert c.capabilities_or_none(["Vision", "VISION"]) == ["Vision"]
    assert c.capability_map_or_none(
        {"Vision": True, "vision": False}) is None
    assert c.capability_map_or_empty(
        {"Vision": True, "VISION": False}) == {"Vision": True}
    assert c.pricing_or_none({"Input": 1, "input": 2}) is None
    assert c.task_rules_or_none([
        {"task_type": "Chat", "model_pk": "m1"},
        {"task_type": "chat", "model_pk": "m2"}]) is None
    assert c.task_rules_or_empty([
        {"task_type": "Chat", "model_pk": "m1"},
        {"task_type": "CHAT", "model_pk": "m2"}]) == [
        {"task_type": "Chat", "model_pk": "m1"}]


def test_base_url_fragment_dotseg_host_split_secret():
    assert c.base_url_or_none("https://example.com/v1#frag") is None
    assert c.base_url_or_none(
        "https://example.com/v1?k=s.k-" + "a" * 40) is None
    assert c.base_url_or_none("https://example.com/%2e%2e/admin") is None
    assert c.base_url_or_none("https://example.com/a/../admin") is None
    assert c.base_url_or_none("https://bad_host.example.com/v1") is None
    assert c.base_url_or_none(
        "https://" + "a" * 64 + ".com/v1") is None
    assert c.base_url_or_none("https://api.example.com/v1") == \
        "https://api.example.com/v1"
    assert c.base_url_or_none("http://localhost:11434/v1") == \
        "http://localhost:11434/v1"


def test_timeout_neg_zero_and_evil_set():
    assert str(c.timeout_or_none(-0.0, 0, 10)) == "0.0"

    class Evil(str):
        def __repr__(self):
            raise RuntimeError("boom")

    assert c.capabilities_or_none({Evil("vision"), "chat"}) is None
    assert c.capabilities_or_none({"vision", "audio"}) == \
        ["audio", "vision"]


def test_preset_id_namespace_identity():
    base = {"label": "X", "base_url": "https://example.com"}
    assert c.preset_row_or_none(dict(base, id="agent:alice")) is None
    assert c.preset_row_or_none(dict(base, id="human/alice")) is None
    assert c.preset_row_or_none(dict(base, id="agent.alice")) is None
    row = c.preset_row_or_none(dict(base, id="acme"))
    assert row["id"] == "acme"
