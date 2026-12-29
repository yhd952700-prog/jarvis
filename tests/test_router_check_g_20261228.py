"""router-check-g: sovereignty/residency, foreign no-distribution,
JP/KR/CJK no-removal marks, SCI/HIPAA, no-copy/download compounds,
share_data denial, audit pin_code, header shadow duplicates,
saved-model shadow enabled, wrapped grade/delivery/scope spellings
(probe-proven residuals)."""
import pytest

from src.common import router_value as r


def test_sovereignty_and_residency_marks_stay_local():
    for mark in ("sovereign_data", "data_sovereignty",
                 "sovereign_cloud_only", "in_country_only",
                 "domestic_only", "data_localization",
                 "localization_required"):
        assert r.sensitivity_mark(mark) is True, mark
    for mapping in ({"data_residency": "eu_only"},
                    {"residency": "china_only"},
                    {"location": "in_country_only"},
                    {"jurisdiction": "domestic_only"},
                    {"storage_location": "us_only"}):
        assert r.sensitivity_from_mapping(mapping) is True, mapping
    # Bare region / public values never match.
    assert not r.sensitivity_from_mapping({"region": "eu-west"})
    assert not r.sensitivity_from_mapping(
        {"data_residency": "eu-west"})
    assert r.sensitivity_mark("public") is False


def test_foreign_and_cjk_no_distribution_marks_stay_local():
    for mark in ("diffusion_restreinte", "ne_pas_diffuser",
                 "nicht_weitergeben", "no_distribuir",
                 "non_divulgare", "niet_verspreiden",
                 "厳重注意", "持出禁止", "複写禁止", "転送禁止",
                 "閲覧注意", "반출금지", "복사금지", "전달금지",
                 "사외비", "禁止带出", "不得带出", "禁止外带",
                 "禁止截图", "不得截图", "禁止录屏",
                 "未公开", "未发布", "内幕信息", "内幕消息",
                 "员工名单", "工资单"):
        assert r.sensitivity_mark(mark) is True, mark
    for mark in ("public", "non_sensitive", "tlp_clear",
                 "local_news", "board_game", "training_data",
                 "distribution_statement_a", "amber_alert",
                 "genetic_algorithms", "customer_service"):
        assert r.sensitivity_mark(mark) is False, mark


def test_sci_hipaa_and_no_copy_download_compounds():
    for mark in ("sci", "ts_sci", "codeword_protected",
                 "protectively_marked", "hipaa", "gdpr_data",
                 "ccpa_data", "no_copying", "no_printing",
                 "no_downloads", "no_download",
                 "downloads_forbidden", "copying_prohibited",
                 "printing_forbidden", "download_forbidden",
                 "process_on_device", "on_device_process"):
        assert r.sensitivity_mark(mark) is True, mark
    assert r.sensitivity_from_mapping({"no_copying": True})
    assert r.sensitivity_from_mapping({"download_forbidden": True})
    assert r.sensitivity_from_mapping({"process_on_device": True})
    assert not r.sensitivity_from_mapping({"no_copying": False})


def test_share_data_denial_stays_local():
    assert r.sensitivity_from_mapping({"share_data": False})
    assert r.sensitivity_from_mapping({"share_data": "forbidden"})
    assert not r.sensitivity_from_mapping({"share_data": True})
    assert not r.sensitivity_from_mapping({"share_count": 0})


def test_audit_pin_code_dropped_and_header_shadow_duplicates():
    out = r.audit_event({"pin_code": "1111", "author": "alice"})
    assert out == {"author": "alice"}
    for dup in ({"X-Route": "a", "[X-Route]": "b"},
                {"X-Route": "a", "X/Route": "b"},
                {"X-Route": "a", "«X-Route»": "b"}):
        with pytest.raises(ValueError):
            r.headers(dup)
    assert r.headers({"X-Route": "a", "X-Other": "b"}) == {
        "X-Route": "a", "X-Other": "b"}


def test_saved_model_shadow_enabled_and_wrapped_words():
    for record in ({"id": "m", "[enabled]": False},
                   {"id": "m", "en4bled": False},
                   {"id": "m", "enabled•": False},
                   {"id": "m", "enabled": False}):
        assert r.saved_model_record(record) is None, record
    assert r.saved_model_record({"id": "m"})["id"] == "m"
    assert r.grade("[pinned]") == "pinned"
    assert r.grade("p1nned") == "pinned"
    assert r.grade("pinned。") == "pinned"
    assert r.delivery_status_or_none("[failed]") == "failed"
    assert r.delivery_status_or_none("f41led") == "failed"
    assert r.scope_or_none("[L3]") == "L3"
    assert r.scope_or_none("l3") == "L3"
    assert r.scope_or_none("L3。") == "L3"
    with pytest.raises(ValueError):
        r.grade("garbage")
    assert r.delivery_status_or_none("garbage") is None
    assert r.scope_or_none("L9") is None
