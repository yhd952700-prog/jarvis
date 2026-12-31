"""sensitivity-check-b: fail-open residual shapes."""
from src.common import router_value as r


def test_mark_vocabulary_fail_closed():
    for v in ("critical", "top_secret", "top-secret", "classified",
              "敏感", "机密", "绝密", "pii", "personal_data",
              "restricted-data", "confidential_data", "internal_only"):
        assert r.sensitivity_mark(v) is True, v
    for v in ("public", "low", "normal", "false", "0", "none"):
        assert r.sensitivity_mark(v) is False, v


def test_mark_numeric_and_containers():
    assert r.sensitivity_mark(2) is True
    assert r.sensitivity_mark(1.0) is True
    assert r.sensitivity_mark(0) is False
    assert r.sensitivity_mark(0.0) is False
    assert r.sensitivity_mark(["low", "high"]) is True
    assert r.sensitivity_mark(("public",)) is False
    assert r.sensitivity_mark({"level": "high"}) is True
    assert r.sensitivity_mark({"value": "public"}) is False


def test_mapping_duplicate_shadow_any_sensitive_wins():
    assert r.sensitivity_from_mapping(
        {"sensitivity": "low", "ｓensitivity": "high"}) is True
    assert r.sensitivity_from_mapping(
        {"sensitivity": "low", "sensitive": "false"}) is False


def test_mapping_classification_keys_and_nested_list():
    assert r.sensitivity_from_mapping({"classification": "confidential"})
    assert r.sensitivity_from_mapping({"data_classification": "restricted"})
    assert r.sensitivity_from_mapping({"privacy": "private"})
    assert r.sensitivity_from_mapping({"confidentiality": "high"})
    assert r.sensitivity_from_mapping(
        {"metadata": [{"sensitivity": "high"}]}) is True
    assert r.sensitivity_from_mapping({"sensitivity": ["high"]}) is True


def test_mapping_dict_subclass_not_fail_open():
    class Sub(dict):
        pass
    assert r.sensitivity_from_mapping(Sub(sensitivity="high")) is True
    assert r.sensitivity_from_mapping(Sub(sensitivity="low")) is False
