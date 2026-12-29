"""Pipeline-check-f residual shapes (2026-12-28).

Legacy named-entity / injection-separator identities, encoded
duplicate keys, unknown config top keys, garbage-prefix hiding
validation errors and generic-error fake validity.
"""
from src.common.pipeline_value import (
    pipeline_config_or_none, pipeline_context_map,
    pipeline_mapping_or_none, pipeline_node_id_or_none,
    pipeline_records_or_none, pipeline_validation_counts,
    pipeline_validation_list, sink_records_or_none,
    source_json_loads, source_params_or_none)
import pytest


def test_legacy_entity_and_injection_identity_refused():
    for bad in ("alice&ampbob", "alice&copybob", "alice?bob",
                "alice#bob", "alice,bob"):
        assert pipeline_node_id_or_none(bad) is None, bad
    # Legit spellings keep.
    assert pipeline_node_id_or_none("alice@example.com")
    assert pipeline_node_id_or_none("llama3:8b")
    assert pipeline_node_id_or_none("café")


def test_encoded_duplicate_keys_refused():
    assert pipeline_mapping_or_none({"a": 1, "&#97;": 2}) is None
    assert pipeline_mapping_or_none({"a": 1, "%61": 2}) is None
    assert source_params_or_none({"a": 1, "&#97;": 2}) is None
    assert pipeline_records_or_none([{"a": 1, "&#97;": 2}]) is None
    assert sink_records_or_none([{"a": 1, "&#97;": 2}]) is None
    assert pipeline_context_map({"a": 1, "&#97;": 2}) == {"a": 1}
    # Plain case-distinct data keys keep; lone encoded key keeps.
    assert pipeline_mapping_or_none({"a": 1, "A": 2}) == {
        "a": 1, "A": 2}
    assert pipeline_mapping_or_none({"&#97;": 2}) == {"&#97;": 2}
    with pytest.raises(ValueError):
        source_json_loads('{"a":1,"ａ":2}')
    with pytest.raises(ValueError):
        source_json_loads('{"a":1,"&#97;":2}')
    assert source_json_loads('{"a":1,"A":2}') == {"a": 1, "A": 2}


def test_config_unknown_top_and_encoded_type_refused():
    assert pipeline_config_or_none(
        {"stages": [], "evil": "x"}) is None
    assert pipeline_config_or_none({"stages": [
        {"type": "x", "ty&#112;e": "y"}]}) is None
    assert pipeline_config_or_none({"stages": [
        {"type": "x", "data": {"a": 1, "&#97;": 2}}]}) is None
    assert pipeline_config_or_none(
        {"name": "p", "stages": []}) == ("p", [])


def test_validation_garbage_prefix_and_generic_counts():
    raw = ["garbage"] * 10000 + [
        {"field": "real", "message": "boom", "record_index": 3}]
    out = pipeline_validation_list(raw, "error")
    assert any(item["field"] == "real" for item in out)
    assert len(out) <= 10001
    # A generic (unknown-index) error means at least one bad
    # record: valid can never read total.
    assert pipeline_validation_counts(
        10, 10, [{"severity": "error", "record_index": -1}]
    ) == (10, 9)
    assert pipeline_validation_counts(10, 10, []) == (10, 10)
