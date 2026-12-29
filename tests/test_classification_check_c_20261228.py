"""classification-check-c guards: residual classification stays local."""
from src.common.router_value import (
    sensitivity_from_mapping as F, sensitivity_mark as M)


def test_gov_compartment_and_cui_marks():
    for mark in ("atomal", "cui_basic", "cui_specified",
                 "cui_sp_privacy", "cui_controlled",
                 "special_access_program", "codeword",
                 "codeword_only", "controlled",
                 "regulated", "strictly_limited", "limited_use",
                 "commercial_confidence"):
        assert M(mark), mark
    assert not F({"sensitivity": "limited"})
    assert F({"classification": "controlled"})


def test_regulated_person_data_nouns():
    for mark in ("ferpa", "ferpa_data", "student_records",
                 "education_records", "school_records",
                 "student_data", "child_data", "child_records",
                 "kids_data", "pupil_data", "youth_data",
                 "substance_use_records", "hiv_status",
                 "lab_results", "social_security_number",
                 "account_number", "routing_number", "iban",
                 "swift_code", "email_address", "phone_number",
                 "home_address", "residential_address",
                 "gps_coordinates", "geolocation_data",
                 "contact_details", "tax_id_number",
                 "national_insurance_number", "therapist_notes",
                 "counselling_records", "whistleblower_identity",
                 "source_identity", "informant_identity",
                 "witness_protection", "legal_advice",
                 "solicitor_client", "doctor_patient"):
        assert M(mark), mark


def test_credential_and_biometric_compounds():
    for mark in ("api_key", "access_token", "auth_token",
                 "session_token", "bearer_token",
                 "encryption_key", "signing_key", "key_material",
                 "seed_phrase", "recovery_phrase",
                 "mnemonic_phrase", "retina_scan", "iris_scan",
                 "face_template", "gait_data"):
        assert M(mark), mark


def test_prohibition_audience_and_destroy_marks():
    for mark in ("photography_prohibited",
                 "recording_prohibited",
                 "downloading_prohibited",
                 "screenshots_prohibited",
                 "publication_prohibited", "publish_prohibited",
                 "addressee_only", "addressees_only",
                 "originator_only", "owner_only", "admin_only",
                 "administrators_only", "supervisors_only",
                 "managers_only", "organization_only",
                 "company_only", "firm_only",
                 "destroy_after_reading", "shred_after_reading"):
        assert M(mark), mark


def test_foreign_and_cjk_marks():
    for mark in ("sigiloso", "secreto",
                 "nur_fur_den_dienstgebrauch", "riservatissimo",
                 "staatsgeheim", "hemligstamplad", "fortroligt",
                 "salassa_pidettava", "απόρρητο", "rahasia",
                 "kumpidensyal", "请勿转发", "切勿外传",
                 "严禁转发", "不得泄露", "禁止泄露", "严禁泄露",
                 "防泄密", "阅后即焚", "阅后销毁", "不得带离",
                 "禁止带离", "不得复印", "禁止复印", "不得翻拍",
                 "禁止翻拍", "不得录像", "禁止录像", "不得录屏"):
        assert M(mark), mark


def test_gate_permission_values_and_keys():
    for value in ("ask_first", "permission_required",
                  "consent_required", "opt_in_required",
                  "human_review_required", "review_required",
                  "case_by_case", "conditional",
                  "restricted_use", "limited_use",
                  "internal_use", "prior_approval",
                  "approval_needed", "consent_needed",
                  "authorisation_required",
                  "authorization_required",
                  "written_consent_required",
                  "explicit_consent_required"):
        assert F({"cloud_allowed": value}), value
    for key in ("publication_allowed", "publish_allowed",
                "release_allowed", "disclose_allowed",
                "circulation_allowed", "screenshot_allowed",
                "record_allowed", "photograph_allowed",
                "subcontractor_access", "processor_access",
                "offshore_processing", "offshore_access",
                "overseas_processing", "foreign_access"):
        assert F({key: False}), key
    for key in ("consent_required", "approval_required",
                "permission_required", "manual_review_required",
                "human_approval_required", "requires_consent",
                "requires_approval"):
        assert F({key: True}), key


def test_container_keys_carry_declaration():
    assert F({"fields": ["confidential"]})
    assert F({"contents": ["confidential"]})
    assert F({"data_elements": ["patient_data"]})
    assert F({"attributes": ["confidential"]})
    assert F({"payload_types": ["confidential"]})
    assert F({"record_fields": ["confidential"]})
    assert F({"elements": ["confidential"]})
    assert F({"components": ["confidential"]})


def test_negatives_stay_non_sensitive():
    for mark in ("public", "general", "official",
                 "unclassified", "sapling", "student_life",
                 "education_news", "school_news",
                 "childrens_book", "kids_menu", "lab_coat",
                 "account_manager", "routing_guide",
                 "email_tutorial", "phone_shop", "home_decor",
                 "contact_form", "api_tutorial", "access_guide",
                 "session_notes", "encryption_tutorial",
                 "retina_display", "iris_flower", "face_mask",
                 "gait_analysis", "photography_club",
                 "recording_studio", "download_manager",
                 "screenshot_tool", "address_book",
                 "owner_manual", "admin_guide",
                 "manager_training", "organization_chart",
                 "company_news", "firm_offer", "limited_edition",
                 "controlled_experiment", "regulated_industry",
                 "secreto_tutorial", "rahasia_news",
                 "publication_schedule", "publish_button",
                 "destroy_theory", "limited_time",
                 "student_union", "youth_club", "tax_guide",
                 "national_news", "commercial_news",
                 "legal_news", "doctor_who", "source_code",
                 "witness_news", "key_features", "seed_funding",
                 "recovery_plan", "mnemonic_device",
                 "ferpa_tutorial", "cui_tutorial"):
        assert not M(mark), mark
    assert not F({"cloud_allowed": "approved"})
    assert not F({"cloud_allowed": "ask_me_anything"})
    assert not F({"approval_required": False})
    assert not F({"publication_count": 0})
    assert not F({"screenshot_count": 0})
    assert not F({"offshore_count": 0})
    assert not F({"processor_count": 0})
    assert not F({"fields": ["public"]})
    assert not F({"contents": ["water"]})
    assert not F({"classification": "public"})
