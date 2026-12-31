"""sensitivity-check-e guards: residual marks/keys stay local."""
from src.common.router_value import (
    sensitivity_from_mapping as F, sensitivity_mark as M)


def test_wrapped_leet_variant_marks():
    for mark in ("c0nfidential", "confidential。", "«confidential»",
                 "confidential•", "top•secret", "do•not•share",
                 "do密not密share", "[confidential]"):
        assert M(mark), mark
    assert F({"sensitivity": "c0nfidential"})
    assert F({"c0nfidential": True})


def test_special_category_and_regulated_data():
    for mark in ("precise_location", "location_data", "minors_data",
                 "children_data", "union_membership",
                 "political_opinions", "religious_beliefs",
                 "sexual_orientation", "racial_ethnic_origin",
                 "criminal_records", "bank_statements", "tax_returns",
                 "controlled_data", "regulated_data",
                 "juvenile_record"):
        assert M(mark), mark
    assert F({"data_type": "customer"})
    assert F({"record_type": "medical"})
    assert F({"contains_customer_data": True})


def test_audience_only_and_legal_marks():
    for mark in ("executives_only", "board_only", "management_only",
                 "leadership_only", "named_individuals_only",
                 "recipient_only", "off_the_record", "chatham_house",
                 "legal_privilege", "litigation_hold", "expunged",
                 "background_only", "unreleased_product"):
        assert M(mark), mark
    assert F({"audience": "executives_only"})
    assert F({"handling": "board_only"})


def test_no_training_declarations():
    for mark in ("no_ai_training", "do_not_train",
                 "not_for_training", "training_prohibited"):
        assert M(mark), mark
    assert F({"do_not_train": True})
    assert F({"no_training": True})
    assert F({"opt_out_of_training": True})
    assert F({"exclude_from_training": True})


def test_cjk_prohibition_marks():
    for mark in ("私密", "涉密", "禁止分享", "禁止复制",
                 "禁止下载", "仅限本人", "仅供本人", "部外秘"):
        assert M(mark), mark


def test_permission_denial_keys():
    for key in ("ai_training_allowed", "model_training",
                "training_allowed", "use_for_training",
                "download_allowed", "copy_allowed", "print_allowed",
                "forwarding_allowed", "subprocessor_allowed",
                "cross_border_allowed"):
        assert F({key: False}), key


def test_negatives_stay_non_sensitive():
    for mark in ("public", "low", "training_data",
                 "model_training_tutorial", "customer_service",
                 "location_based_game", "board_game",
                 "executive_summary", "offline_map", "air_quality",
                 "children_book", "union_station",
                 "political_science", "religious_studies",
                 "criminal_law_course", "bank_holiday", "tax_tips",
                 "pre_release_notes", "legal_advice_column",
                 "grade_a", "class_a"):
        assert not M(mark), mark
    assert not F({"training_allowed": True})
    assert not F({"download_allowed": True})
    assert not F({"download_count": 0})
    assert not F({"training_count": 0})
    assert not F({"category": "training_data"})
    assert not F({"label": "board_game"})
    assert not F({"audience": "public"})
    assert not F({"data_type": "public"})
