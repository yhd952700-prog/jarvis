"""router-check-h: third-party/vendor/cross-border compounds,
gov-use-only + acronym/CJK marks, opt-out/do-not-sell and
training/cross-border denials, denial/truthy synonyms,
allowed-regions residency, device shadow active, capability/
model/header shadow duplicates, audit PII keys, wrapped
scope/task spellings (probe-proven residuals)."""
import pytest

from src.common import router_value as r


def test_third_party_vendor_cross_border_compounds_stay_local():
    for mark in ("no_third_party", "third_party_forbidden",
                 "vendor_forbidden", "no_cross_border_transfer",
                 "air_gapped_only", "china_data_localization",
                 "dual_use_data", "minimum_necessary_data",
                 "for_law_enforcement_use_only",
                 "government_use_only", "federal_use_only",
                 "agency_use_only", "official_use"):
        assert r.sensitivity_mark(mark) is True, mark
    # Bare nouns / news compounds never match.
    for mark in ("third_party", "vendor_id", "cross_border",
                 "government_news", "federal_reserve",
                 "agency_news", "official_statement",
                 "software_localization", "localization_news",
                 "dual_use_research", "board_game",
                 "executive_summary", "public"):
        assert r.sensitivity_mark(mark) is False, mark


def test_acronym_and_cjk_marks_stay_local():
    for mark in ("ephi", "spii", "ouo", "les", "ssi", "ucni",
                 "nur_fuer_den_dienstgebrauch", "uso_oficial",
                 "商密", "マル秘", "厳秘", "극비", "비밀",
                 "仅限授权人员", "授权人员专用", "指定人员可见",
                 "不得拍照", "严禁拍照", "禁止录音",
                 "不得截屏", "禁止截屏"):
        assert r.sensitivity_mark(mark) is True, mark
    assert r.sensitivity_mark("tlp_clear") is False
    assert r.sensitivity_mark("training_data") is False


def test_opt_out_and_permission_denials_stay_local():
    for mapping in ({"data_training": False},
                    {"cross_border": False},
                    {"opt_out": True}, {"opted_out": True},
                    {"do_not_sell": True},
                    {"cloud_allowed": "nope"},
                    {"cloud_allowed": "forbid"},
                    {"cloud_allowed": "prohibit"},
                    {"cloud_allowed": "disallow"},
                    {"confidential": "yep"},
                    {"confidential": "2"},
                    {"local_only": "enabled"},
                    {"sensitive": "enabled"},
                    {"allowed_regions": ["eu_only"]}):
        assert r.sensitivity_from_mapping(mapping) is True, mapping
    for mapping in ({"cross_border_count": 0},
                    {"opt_out": False}, {"do_not_sell": False},
                    {"confidential": False},
                    {"confidential": "no"},
                    {"cloud_allowed": "yes"},
                    {"allowed_regions": ["eu", "us"]},
                    {"region": "eu-west"},
                    {"share_count": 0}):
        assert r.sensitivity_from_mapping(mapping) is False, mapping


def test_device_shadow_active_never_rings():
    for record in (
            {"device_id": "d", "last_seen": "t", "active": True,
             "[active]": False},
            {"device_id": "d", "last_seen": "t", "active": True,
             "act1ve": False}):
        assert r.device_record(record)["active"] is False, record
    assert r.device_record(
        {"device_id": "d", "last_seen": "t",
         "active": True})["active"] is True


def test_shadow_duplicates_are_one_identity():
    assert r.capability_names(
        ["Vision", "v1sion", "【vision】", "vision•",
         "VISION", "audio"]) == ["Vision", "audio"]
    assert r.model_names(
        ["Qwen", "qw3n", "【qwen】", "QWEN",
         "llama3"]) == ("Qwen", "llama3")
    with pytest.raises(ValueError):
        r.headers({"X-Route": "a", "X-R0ute": "b"})
    assert r.headers({"X-Route": "a", "X-Other": "b"}) == {
        "X-Route": "a", "X-Other": "b"}
    assert r.attachment_refs(
        ["a.txt", "【a.txt】", "a.txt•", "b.txt"]) == (
        "a.txt", "b.txt")


def test_audit_pii_keys_dropped():
    out = r.audit_event({
        "cvc": "123", "card_number": "4111", "iban": "DE00",
        "ssn": "123-45-6789",
        "social_security_number": "123-45-6789",
        "drivers_license": "D123", "routing_number": "0210",
        "tax_id": "12-345", "ein": "12-345",
        "date_of_birth": "1990-01-01",
        "mother_maiden_name": "smith",
        "security_answer": "fluffy",
        "author": "alice", "country_code": "DE"})
    assert out == {"author": "alice", "country_code": "DE"}


def test_wrapped_scope_and_task_spellings():
    assert r.scope_or_none("【L3】") == "L3"
    assert r.scope_or_none("《L3》") == "L3"
    assert r.scope_or_none("L9") is None
    assert r.task_key_or_empty("【chat】") == "chat"
    assert r.task_key_or_empty("chat。") == "chat"
    assert r.task_key_or_empty("data3") == "data3"
