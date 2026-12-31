"""classification-check guards: residual classification stays local."""
from src.common.router_value import (
    sensitivity_from_mapping as F, sensitivity_mark as M)


def test_in_confidence_and_audience_only():
    for mark in ("commercial_in_confidence", "in_confidence",
                 "cabinet_in_confidence", "security_in_confidence",
                 "staff_only", "employees_only",
                 "authorised_personnel_only",
                 "authorized_personnel_only", "limited_access",
                 "controlled_unclassified", "special_handling",
                 "special_handling_required"):
        assert M(mark), mark
    assert F({"classification": "commercial_in_confidence"})
    assert F({"protective_marking": "staff_only"})
    assert F({"dissemination_control": "authorised_personnel_only"})
    assert F({"distribution_statement": "limited_access"})
    assert F({"handling_instructions": "special_handling"})
    assert F({"staff_only": True})
    assert F({"commercial_in_confidence": True})


def test_numeric_and_word_levels():
    for mark in ("class_2", "class2", "category_2", "grade2",
                 "rank_2", "level_two", "tier_three", "grade_two",
                 "class_ii"):
        assert M(mark), mark
    assert F({"classification": "class_2"})
    assert F({"data_class": "tier_two"})


def test_permission_denial_british_and_unapproved():
    for value in ("unauthorized", "unauthorised", "not_authorised",
                  "not_approved", "unapproved", "impermissible",
                  "ineligible", "not_eligible", "not_granted"):
        assert F({"cloud_allowed": value}), value
    assert F({"external_sharing": "impermissible"})
    assert F({"export_allowed": "ineligible"})


def test_regulated_data_nouns_and_cjk():
    for mark in ("patient_data", "patient_information",
                 "payroll_data", "compensation_data",
                 "credit_card_data", "payment_card_data",
                 "national_identifier", "employee_records",
                 "tax_records", "bank_details", "drivers_license",
                 "date_of_birth", "客户资料", "财务资料",
                 "薪酬资料", "病历资料", "身份证号", "个人资料"):
        assert M(mark), mark
    assert F({"contains_patient_data": True})
    assert F({"classification": "客户资料"})


def test_not_for_circulation_or_release():
    for mark in ("not_for_circulation", "not_for_release",
                 "no_circulation", "never_for_release"):
        assert M(mark), mark


def test_negatives_stay_non_sensitive():
    for mark in ("public", "general", "low", "unclassified",
                 "official", "tlp_clear", "tlp_green", "amber_alert",
                 "genetic_algorithms", "medium_roast",
                 "staff_directory", "employee_handbook",
                 "patient_education", "location_services",
                 "general_information", "class_0", "level_0",
                 "tier_0", "category_0", "source_code_tutorial",
                 "release_notes", "circulation_list"):
        assert not M(mark), mark
    assert not F({"classification": "public"})
    assert not F({"cloud_allowed": "authorised"})
    assert not F({"cloud_allowed": True})
    assert not F({"staff_only": False})
    assert not F({"contains_patient_data": False})
