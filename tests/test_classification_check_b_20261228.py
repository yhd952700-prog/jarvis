"""classification-check-b guards: residual classification stays local."""
from src.common.router_value import (
    sensitivity_from_mapping as F, sensitivity_mark as M)


def test_gov_caveats_and_distribution_statements():
    for mark in ("noforn", "orcon", "originator_controlled",
                 "not_releasable_to_foreign_nationals",
                 "strictly_need_to_know", "minimum_necessary",
                 "distribution_statement_b",
                 "distribution_statement_c",
                 "distribution_statement_f", "pap_red",
                 "pap_amber", "dual_use"):
        assert M(mark), mark
    assert F({"handling_caveat": "orcon"})
    assert F({"protective_marking": "distribution_statement_c"})


def test_biometric_health_credit_court_data():
    for mark in ("genomic_data", "dna_data", "fingerprint_data",
                 "facial_recognition_data", "voiceprint_data",
                 "prescription_data", "diagnosis_data",
                 "insurance_claims", "credit_report",
                 "credit_history", "criminal_history",
                 "arrest_record", "court_records",
                 "personally_identifiable_information",
                 "personally_identifiable", "protected_class_data",
                 "merger_plans", "acquisition_plans",
                 "layoff_plans", "unreleased_financials",
                 "earnings_before_release"):
        assert M(mark), mark


def test_foreign_and_cjk_marks():
    for mark in ("tajne", "duverne", "salainen", "hemmeligt",
                 "hemlig", "gradert", "begrenset", "vertrouwelijk",
                 "bizalmas", "zaupno", "povjerljivo", "секретно",
                 "таємно", "для_служебного_пользования",
                 "不得复制", "严禁复制", "禁止打印", "不得打印",
                 "禁止拍照", "人事档案", "工资表", "客户名单"):
        assert M(mark), mark


def test_approval_and_consent_denial_values():
    for value in ("requires_approval", "pending_approval",
                  "approval_required", "manual_review",
                  "not_yet_approved", "awaiting_approval",
                  "subject_to_approval", "approval_only",
                  "restricted_access", "no_consent",
                  "without_consent", "not_consented"):
        assert F({"cloud_allowed": value}), value


def test_ai_and_consent_permission_keys():
    assert F({"no_third_party_processing": True})
    assert F({"third_party_prohibited": True})
    for key in ("ai_processing_allowed", "llm_allowed",
                "model_access", "inference_allowed",
                "consent_given", "user_consent", "opted_in",
                "opt_in", "data_subject_consent"):
        assert F({key: False}), key


def test_container_keys_carry_declaration():
    assert F({"contains": ["confidential"]})
    assert F({"data_types": ["patient_data"]})
    assert F({"categories": ["confidential"]})
    assert F({"classifications": ["confidential"]})
    assert F({"markings": ["confidential"]})


def test_negatives_stay_non_sensitive():
    for mark in ("public", "distribution_statement_a",
                 "genomic_research", "court_tv", "merger_news",
                 "layoff_news", "approval_workflow",
                 "consent_form", "opt_in_form",
                 "model_access_tutorial", "llm_tutorial",
                 "categories", "markings", "contains_water",
                 "data_types_tutorial", "pap_smear", "taj_mahal"):
        assert not M(mark), mark
    assert not F({"cloud_allowed": "approved"})
    assert not F({"consent_given": True})
    assert not F({"categories": ["public"]})
    assert not F({"data_types": ["public"]})
    assert not F({"contains": ["water"]})
    assert not F({"ai_processing_allowed": True})
    assert not F({"opt_in": True})
