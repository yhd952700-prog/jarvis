"""router-check-f: local-retention compound marks, plural/acronym
sensitive tokens, permission-denial synonyms, governance/location
keys, case-insensitive header duplicates (probe-proven residuals).
"""
import pytest

from src.common import router_value as r


def test_local_retention_compound_marks_stay_local():
    for mark in ("stay_local", "must_stay_local", "keep_local",
                 "on_device_only", "device_only", "machine_only",
                 "local_processing_only", "offline_processing",
                 "local_retention", "never_leave_device",
                 "do_not_forward", "do_not_copy", "no_external_sharing",
                 "cloud_forbidden", "external_sharing_prohibited",
                 "limited_distribution", "distribution_limited",
                 "for your eyes only", "need-to-know basis"):
        assert r.sensitivity_mark(mark) is True, mark
        assert r.sensitivity_from_mapping(
            {"classification": mark}) is True, mark
    for mark in ("public", "unclassified", "non_sensitive",
                 "insensitive", "tlp_clear", "tlp_green",
                 "shareable", "cloud_allowed", "general",
                 "standard", "normal", "local_news", "device_info"):
        assert r.sensitivity_mark(mark) is False, mark


def test_plural_and_regime_marks_stay_local():
    for mark in ("secrets", "credentials", "passwords", "mnpi",
                 "material_nonpublic", "embargo", "itar_controlled",
                 "公司内部", "内部"):
        assert r.sensitivity_mark(mark) is True, mark
    assert r.sensitivity_from_mapping({"contains_secrets": True})
    assert r.sensitivity_from_mapping({"has_credentials": True})
    assert r.sensitivity_from_mapping({"PIIContaining": True})
    assert not r.sensitivity_from_mapping({"contains_secrets": False})
    assert r.sensitivity_mark(float("inf")) is True


def test_permission_denial_synonyms_and_share_keys():
    assert r.sensitivity_from_mapping({"cloud_allowed": 0.0})
    assert r.sensitivity_from_mapping({"can_share": False})
    assert r.sensitivity_from_mapping({"may_share": False})
    assert r.sensitivity_from_mapping(
        {"sharing_allowed": "not_permitted"})
    assert r.sensitivity_from_mapping({"export_allowed": "refused"})
    assert not r.sensitivity_from_mapping({"can_share": True})
    assert not r.sensitivity_from_mapping({"cloud_allowed": True})
    assert not r.sensitivity_from_mapping({"share_count": 0})


def test_governance_and_location_keys_judged():
    assert r.sensitivity_from_mapping({"governance": "confidential"})
    assert r.sensitivity_from_mapping({"policy": "local_only"})
    assert r.sensitivity_from_mapping(
        {"processing_location": "on_premises"})
    assert r.sensitivity_from_mapping({"storage_location": "local"})
    assert r.sensitivity_from_mapping(
        {"retention_policy": "local_only"})
    assert not r.sensitivity_from_mapping({"governance": "public"})
    assert not r.sensitivity_from_mapping({"policy": "standard"})
    assert not r.sensitivity_from_mapping({"region": "eu-west"})


def test_headers_case_insensitive_duplicate_rejected():
    with pytest.raises(ValueError):
        r.headers({"X-Route": "local", "x-route": "cloud"})
    assert r.headers({"X-Route": "local", "x-route": "local"}) == {
        "X-Route": "local"}
    assert r.headers({"X-Route": "local", "X-Other": "cloud"}) == {
        "X-Route": "local", "X-Other": "cloud"}
