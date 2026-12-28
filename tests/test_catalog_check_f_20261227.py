"""catalog-check-f guards: shadow/invisible/host/bounds residuals."""
from src.common import catalog_value as c

SECRET = "sk-" + "a" * 40


def test_label_shadow_nonchar_substance_split_secret():
    assert c.label_or_none("my\u00a0model") == "my model"
    assert c.label_or_none("my\u3000model") == "my model"
    assert c.label_or_none("my  model") == "my model"
    assert c.label_or_none("admin\ufdd0") is None
    assert c.label_or_none("admin\ufffe") is None
    assert c.label_or_none("\u0301\u0302") is None
    assert c.label_or_none("\u200d") is None
    assert c.label_or_none("sk- " + "a" * 40) is None
    assert c.label_or_none("sk-\u00a0" + "a" * 40) is None
    assert c.label_or_none("name\u200cpart") == "name\u200cpart"
    assert c.capabilities_or_none(["my cap", "my\u00a0cap"]) == ["my cap"]
    assert c.capabilities_or_none({"vision", "audio"}) == ["audio", "vision"]


def test_base_url_host_shape():
    assert c.base_url_or_none("https://example..com/v1") is None
    assert c.base_url_or_none("https://-bad-.com/v1") is None
    assert c.base_url_or_none("https://999.999.999.999/v1") is None
    assert c.base_url_or_none("https://%65xample.com/v1") is None
    assert c.base_url_or_none("https://example.com:0/v1") is None
    assert c.base_url_or_none("https://api.example.com/v1") == \
        "https://api.example.com/v1"
    assert c.base_url_or_none("http://localhost:11434/v1") == \
        "http://localhost:11434/v1"
    assert c.base_url_or_none("http://127.0.0.1:11434/v1") == \
        "http://127.0.0.1:11434/v1"


def test_timeout_pricing_bounds():
    assert c.timeout_or_none(1e308, low=0, high=float("inf")) is None
    assert c.timeout_or_none(-5, low=-10, high=600) is None
    assert c.timeout_or_none(30) == 30.0
    assert c.pricing_or_none({"input": 1e308}) is None
    assert c.pricing_or_none({"input": -0.0}) == {"input": 0.0}
    assert str(c.pricing_or_none({"input": -0.0})["input"]) == "0.0"
    assert c.pricing_or_none({"input": 1.5}) == {"input": 1.5}


def test_shadow_duplicates_converge():
    assert c.capability_map_or_none(
        {"my cap": False, "my\u00a0cap": True}) is None
    assert c.task_rules_or_none([
        {"task_type": "my task", "model_pk": "a"},
        {"task_type": "my\u00a0task", "model_pk": "b"}]) is None
    row = c.preset_row_or_none(
        {"id": "my\u00a0preset", "label": "y",
         "base_url": "https://example.com"})
    assert row["id"] == "my preset"
