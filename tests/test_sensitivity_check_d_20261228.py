"""sensitivity-check-d guards: residual marks/keys stay local."""
from src.common.router_value import (
    sensitivity_from_mapping as F, sensitivity_mark as M)


def test_medium_and_regulated_marks():
    for mark in ("medium", "moderate", "level_medium",
                 "sensitivity_medium", "grade_2", "amber_strict",
                 "special_category_data", "genetic_data",
                 "inside_information", "official_sensitive",
                 "protected_a", "protected_c", "sbu", "fyeo"):
        assert M(mark), mark
    assert F({"sensitivity": "medium"})
    assert F({"grade": "medium"})
    assert F({"tier": "medium"})


def test_foreign_confidential_marks():
    for mark in ("segreto", "segredo", "gizli", "rahsia",
                 "poufne", "fortrolig", "konfidentiellt",
                 "luottamuksellinen", "конфиденциально",
                 "εμπιστευτικό", "गोपनीय", "ลับ", "bí mật"):
        assert M(mark), mark


def test_caveat_dissemination_release_keys():
    assert F({"caveat": "eyes_only"})
    assert F({"dissemination": "limited"})
    assert F({"dissemination_control": "limited"})
    assert F({"release": "restricted"})
    assert F({"sharing_restriction": "no_external"})
    assert F({"data_category": "special_category"})
    assert F({"category": "genetic"})


def test_compound_prohibitions():
    for mark in ("not_to_be_disclosed", "must_not_be_disclosed",
                 "shall_not_be_shared", "never_to_be_shared",
                 "controlled_dissemination", "dissemination_limited",
                 "export_controlled_data", "ear_controlled",
                 "clean_team_only", "outside_counsel_only",
                 "under_nda", "nda_protected",
                 "burn_after_reading", "do_not_retain",
                 "confidentiality_required"):
        assert M(mark), mark
    assert F({"contains_genetic_data": True})
    assert F({"clean_team": True})
    assert F({"under_nda": True})


def test_permission_denial_spellings():
    assert F({"cloud_allowed": "only_local"})
    assert F({"external_allowed": "only_local"})
    assert F({"remote_ok": False})
    assert F({"third_party": False})


def test_negatives_stay_non_sensitive():
    for mark in ("public", "low", "none", "declassified",
                 "unclassified", "non_sensitive", "insensitive",
                 "local_news", "tlp_clear", "tlp_green",
                 "shareable", "medium_roast", "amber_alert",
                 "genetic_algorithms", "source_code_tutorial"):
        assert not M(mark), mark
    assert not F({"sensitivity": "low"})
    assert not F({"classification": "public"})
    assert not F({"level": "low"})
    assert not F({"sensitivity": "limited"})
    assert not F({"cloud_allowed": True})
    assert not F({"remote_ok": True})
    assert not F({"category": "genetic_algorithms"})
    assert not F({"label": "amber_alert"})
