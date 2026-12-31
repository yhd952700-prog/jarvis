"""route-check 20261228 guards: residual routing shapes.

Router a-f / routing-b judged faces not redone.  Probe-proven
residuals: non-public/in-house/regulated/local-retention marks
read non-sensitive, tag/flag containers and no-external bool /
may-be-shared permission denials fail open, header separator
shadows and case-shadow capability/model duplicates coexist,
saved-model provider/base_url ride raw, audit shadow-duplicate
keys and separator-split secrets ride the log.
"""
import math

import pytest

from src.common import router_value as r


def test_residual_marks_stay_local():
    for mark in (
        "non_public_data", "not_for_publication", "unpublished",
        "in_house_only", "in_house", "hipaa_protected",
        "hipaa_data", "pci_dss", "cardholder_data",
        "compartmented", "special_access_program",
        "controlled_access", "limited_audience", "no_copies",
        "riservato", "reservado", "取扱注意", "関係者外秘",
        "비공개", "非公開",
        "remain_on_device", "remain_local", "device_bound",
        "machine_bound", "process_locally", "processed_locally",
        "handled_locally", "locally_only", "on_this_machine",
        "confined_to_device",
    ):
        assert r.sensitivity_mark(mark) is True, mark
    for mark in ("public", "non_sensitive", "local_news",
                 "device_info", "privacy_policy",
                 "sensitivity_training", "tlp_clear",
                 "hipaa_training", "local_history"):
        assert r.sensitivity_mark(mark) is False, mark


def test_mapping_containers_bool_and_permission_denials():
    for mapping in (
        {"tags": ["confidential"]}, {"labels": ["local_only"]},
        {"flags": ["sensitive"]}, {"markers": ["confidential"]},
        {"annotations": ["confidential"]},
        {"badges": ["local_only"]},
        {"instructions": "do_not_share"},
        {"no_external_processing": True}, {"no_external": True},
        {"never_external": True}, {"external_forbidden": True},
        {"remain_local": True}, {"device_bound": True},
        {"process_locally": True},
        {"may_be_shared": False}, {"exportable": False},
        {"transferable": False},
        {"remote_processing_allowed": False},
        {"offsite_allowed": False},
        {"third_party_allowed": False}, {"vendor_allowed": False},
        {"cloud_allowed": "declined"},
        {"cloud_allowed": "vetoed"},
        {"cloud_allowed": "revoked"},
        {"cloud_allowed": "suspended"},
    ):
        assert r.sensitivity_from_mapping(mapping) is True, mapping
    for mapping in ({"share_count": 0}, {"remote_count": 0},
                    {"vendor_id": False}, {"public": True},
                    {"tags": ["public"]},
                    {"may_be_shared": True}):
        assert r.sensitivity_from_mapping(mapping) is False, mapping


def test_header_separator_shadow_and_case_dedupe():
    with pytest.raises(ValueError):
        r.headers({"X-Route": "a", "X_Route": "b"})
    with pytest.raises(ValueError):
        r.headers({"X-Route": "a", "X.Route": "b"})
    assert r.headers({"X-Route": "a", "x_route": "a"}) == {
        "X-Route": "a"}
    assert r.capability_names(["Vision", "VISION", "vision"]) == [
        "Vision"]
    assert r.model_names(["Qwen", "QWEN", "qwen"]) == ("Qwen",)
    assert r.attachment_refs(["A", "a", "A"]) == ("A", "a")


def test_saved_model_provider_base_url_judged():
    record = r.saved_model_record({
        "id": "m1", "name": "n", "model": "x",
        "provider": {"evil": 1},
        "base_url": "javascript:alert(1)"})
    assert record["provider"] == ""
    assert record["base_url"] == ""
    record = r.saved_model_record({
        "id": "m1", "provider": "deepseek",
        "base_url": "https://api.deepseek.com/v1"})
    assert record["provider"] == "deepseek"
    assert record["base_url"] == "https://api.deepseek.com/v1"
    record = r.saved_model_record({
        "id": "m1", "provider": "openai",
        "base_url": "http://127.0.0.1:11434"})
    assert record["base_url"] == "http://127.0.0.1:11434"


def test_audit_shadow_keys_split_secret_and_negative_zero():
    out = r.audit_event({
        "Route": "a", "route": "b", "x-route": "c",
        "x_route": "d", "note": "s.k-" + "a" * 30})
    assert out == {"Route": "a", "x-route": "c",
                   "note": "[redacted]"}
    assert math.copysign(1.0, r.ttl_or_none(-0.0)) == 1.0
    assert math.copysign(1.0, r.epoch(-0.0, "t")) == 1.0
