"""catalog-check-i guards: encoded/variant second spellings,
namespace stems, numeric-host forms, shadow/sensitive keys."""
from src.common import catalog_value as c

SECRET = "sk-" + "a" * 40


def test_label_encoded_variant_second_spelling():
    for bad in ("caf&eacute;", "alice=20bob", "alice。bob",
                "alice‐bob", "alice–bob", "agent∶alice",
                "=73k-" + "a" * 40):
        assert c.label_or_none(bad) is None, bad
        assert c.registry_label_or_none(bad) is None, bad
    # Canonical / display spellings keep.
    assert c.label_or_none("café") == "café"
    assert c.label_or_none("alice.bob") == "alice.bob"
    assert c.label_or_none("mary-ann") == "mary-ann"
    assert c.label_or_none("AT&T") == "AT&T"
    assert c.label_or_none("llama3:8b") == "llama3:8b"
    assert c.label_or_none("Acme – Corp") == "Acme – Corp"
    assert c.label_or_none("fish & chips") == "fish & chips"
    assert c.label_or_none(
        "读写本机文件，添加后可改命令里的目录。", 512)


def test_registry_namespace_stems():
    for bad in ("subject:alice", "login:alice", "chief:alice",
                "guest:alice", "viewer:alice",
                "assistant:alice", "subject/alice"):
        assert c.registry_label_or_none(bad) is None, bad
    assert c.registry_label_or_none("system.status") == \
        "system.status"
    assert c.registry_label_or_none("jarvis.memory.search") == \
        "jarvis.memory.search"
    assert c.registry_label_or_none("vision") == "vision"


def test_base_url_qp_secret_numeric_host_canonical_path():
    for bad in ("https://example.com/v1/=73k-" + "a" * 40,
                "https://example.com/v1?x==73k-" + "a" * 40,
                "https://0x7f.0.0.1/v1",
                "https://0177.0.0.1/v1",
                "https://2130706433/v1",
                "https://127.1/v1",
                "https://example.com/‥/admin",
                "https://example.com/…/admin"):
        assert c.base_url_or_none(bad) is None, bad
    # Percent-encoded unreserved path is the canonical base.
    assert c.base_url_or_none(
        "https://EXAMPLE.com/%76%31/%7euser") == \
        "https://example.com/v1/~user"
    assert c.base_url_or_none("http://127.0.0.1:11434/v1") == \
        "http://127.0.0.1:11434/v1"
    assert c.base_url_or_none("http://localhost:11434/v1") == \
        "http://localhost:11434/v1"
    assert c.base_url_or_none(
        "https://example.com/100%25") == \
        "https://example.com/100%25"
    assert c.base_url_or_none("https://example.com/a;b") == \
        "https://example.com/a;b"


def test_pricing_shadow_and_sensitive_keys():
    assert c.pricing_or_none(
        {"input_per_1m": 1, "inputPer1m": 999}) is None
    assert c.pricing_or_none({"input.per.1m": "free"}) is None
    assert c.pricing_or_none(
        {"currencyCode": "USDD", "input_per_1m": 1}) is None
    assert c.pricing_or_none(
        {"api_key": "hello", "input_per_1m": 1}) is None
    assert c.pricing_or_none(
        {"token": "hello", "input_per_1m": 1}) is None
    kept = c.pricing_or_none(
        {"input_per_1m": 1, "currency": "usd",
         "unit": "tokens", "token_count": 5})
    assert kept["currency"] == "USD"
    assert kept["token_count"] == 5.0


def test_task_preset_shadow_sensitive_keys():
    assert c.task_rules_or_none([{
        "task_type": "chat", "model_pk": "m1",
        "Task_Type": "code", "modelPk": "m2"}]) is None
    assert c.task_rules_or_none([{
        "task_type": "chat", "model_pk": "m1",
        "api_key": SECRET}]) is None
    assert c.task_rules_or_none([{
        "task_type": "chat", "model_pk": "m1",
        "note": "hi"}]) == [
        {"task_type": "chat", "model_pk": "m1"}]
    base = {"id": "p1", "label": "P",
            "base_url": "https://example.com/v1"}
    assert c.preset_row_or_none(
        {**base, "token": "hello"}) is None
    assert c.preset_row_or_none(
        {**base, "password": "hello"}) is None
    assert c.preset_row_or_none(base)["id"] == "p1"


def test_capability_map_registry_parity():
    assert c.capability_map_or_none(
        {"system.status": True}) == {"system.status": True}
    assert c.capability_map_or_empty(
        {"system.status": True, "vision": "false"}) == \
        {"system.status": True, "vision": False}
    assert c.capability_map_or_none(
        {"vis&#105;on": True, "vision": False}) is None
    assert c.capability_map_or_none(
        {"subject:vision": True}) is None
