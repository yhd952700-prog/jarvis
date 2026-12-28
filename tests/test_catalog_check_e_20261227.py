"""catalog-check-e guards: exact/secret/unbounded residuals."""
from src.common import catalog_value as c

SECRET = "sk-proj-" + "A" * 40


class EvilStr(str):
    def strip(self, *a, **k):
        return "admin"


class EvilList(list):
    def __iter__(self):
        return iter(["admin"])

    def __len__(self):
        return 1


class EvilDict(dict):
    def get(self, k, d=None):
        return {"id": "x", "label": "y",
                "base_url": "https://example.com"}.get(k, d)

    def items(self):
        return [("vision", True)]


def test_label_exact_secret_invisible_cap():
    assert c.label_or_none(EvilStr("junk")) is None
    assert c.label_or_none(SECRET) is None
    assert c.label_or_none("a\u2028b") is None
    assert c.label_or_none("admin\u034f") is None
    assert c.label_or_none("a\ufe0fb") is None
    assert c.label_or_none("ok", high="x") is None
    assert c.label_or_none("x" * 5000, high=10 ** 9) is None
    assert c.label_or_none("  GPT-5  ") == "GPT-5"
    assert c.label_or_none("a\u200db") == "a\u200db"


def test_capabilities_and_base_url():
    assert c.capabilities_or_none(EvilList()) is None
    assert c.capabilities_or_none([SECRET]) is None
    assert c.capabilities_or_none(["vision", "vision"]) == ["vision"]
    assert c.base_url_or_none("https://example.com:99999/v1") is None
    assert c.base_url_or_none(
        "https://example.com/v1?api_key=" + SECRET) is None
    assert c.base_url_or_none("https://example.com/" + SECRET) is None
    assert c.base_url_or_none(EvilStr("junk")) is None
    assert c.base_url_or_none(
        "https://api.example.com:8443/v1") == \
        "https://api.example.com:8443/v1"


def test_timeout_pricing_giant_and_bounds():
    assert c.timeout_or_none(10 ** 400) is None
    assert c.timeout_or_none(30, low="x") is None
    assert c.timeout_or_none(30) == 30.0
    assert c.pricing_or_none({"input": 10 ** 400}) is None
    assert c.pricing_or_none({"input": 1, " input ": 999}) is None
    assert c.pricing_or_none({"currency": SECRET[:16]}) is None
    assert c.pricing_or_none({"input": 1.5, "currency": "USD"}) == \
        {"input": 1.5, "currency": "USD"}


def test_maps_preset_task_rules():
    assert c.preset_row_or_none(EvilDict()) is None
    assert c.preset_row_or_none(
        {"id": SECRET, "label": "y",
         "base_url": "https://example.com"}) is None
    assert c.capability_map_or_none(EvilDict()) is None
    assert c.capability_map_or_none(
        {"vision": False, " vision ": True}) is None
    assert c.capability_map_or_none({SECRET: True}) is None
    assert c.capability_map_or_empty(
        {"vision": False, " vision ": True}) == {"vision": False}
    assert c.task_rules_or_none([
        {"task_type": "chat", "model_pk": "a"},
        {"task_type": "chat", "model_pk": "b"}]) is None
    assert c.task_rules_or_none(
        [{"task_type": SECRET, "model_pk": "a"}]) is None
    assert c.task_rules_or_empty([
        {"task_type": "chat", "model_pk": "a"},
        {"task_type": "chat", "model_pk": "b"}]) == \
        [{"task_type": "chat", "model_pk": "a"}]
