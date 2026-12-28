"""Red-team: sensitivity mark must never fail open to cloud routing.

Attacker/legacy shapes that buried a real sensitive declaration past
depth/truncation caps, in set containers, under non-metadata nesting,
or in classification vocabulary the table did not know.
"""
from src.ai.sensitive_routing import is_sensitive
from src.common.router_value import sensitivity_from_mapping, sensitivity_mark


def test_deep_buried_mark_stays_local():
    v = "high"
    for _ in range(12):
        v = [v]
    assert sensitivity_mark(v) is True
    m = {"sensitivity": "high"}
    for _ in range(12):
        m = {"metadata": m}
    assert sensitivity_from_mapping(m) is True
    assert is_sensitive(metadata=m) is True


def test_padding_past_caps_stays_local():
    m = {f"k{i}": 0 for i in range(600)}
    m["sensitivity"] = "high"
    assert sensitivity_from_mapping(m) is True
    assert sensitivity_mark([0] * 300 + ["high"]) is True
    # scan budget exhausted without proof of non-sensitive: hold local
    huge = {f"k{i}": {"x": i} for i in range(5000)}
    assert sensitivity_from_mapping(huge) is True


def test_classification_vocabulary_stays_local():
    for w in ("highly_confidential", "strictly_confidential", "internal",
              "do_not_share", "non_public", "proprietary", "trade_secret",
              "phi", "biometric", "legal_privileged"):
        assert sensitivity_mark(w) is True, w
    assert sensitivity_mark("public") is False
    assert sensitivity_mark("low") is False


def test_set_and_nested_containers_stay_local():
    assert sensitivity_mark({"high"}) is True
    assert sensitivity_from_mapping({"sensitivity": {"high"}}) is True
    assert sensitivity_from_mapping({"task": {"sensitivity": "high"}}) is True
    assert sensitivity_from_mapping({"a": [{"classification": "机密"}]}) is True
    assert sensitivity_from_mapping({"task": {"sensitivity": "low"}}) is False
