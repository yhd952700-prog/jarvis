"""sensitivity-check-c 20261228 guards.

Residual fail-open shapes beyond sensitivity-check-b / redteam
batches: circulation/forwarding prohibition marks, foreign/CJK
classification compounds, overlong padded declarations burying
the mark past the judgement bound, protection/grade keys,
verb-spelling bool keys, and compound permission-denial values.
All must hold local; public/non-sensitive negatives stay cloud.
"""
from src.common.router_value import (
    sensitivity_from_mapping as F,
    sensitivity_mark as M,
)


def test_prohibition_marks_stay_local():
    for mark in ("do_not_circulate", "not_for_distribution",
                 "forbidden_to_share", "must_not_leave",
                 "never_circulate", "no_forwarding"):
        assert M(mark) is True, mark


def test_foreign_cjk_classification_stays_local():
    for mark in ("strictement_confidentiel", "streng_vertraulich",
                 "muy_confidencial", "極秘", "기밀", "不得转发",
                 "请勿外传", "禁止转发"):
        assert M(mark) is True, mark


def test_overlong_padded_declaration_fails_closed():
    assert M("x" * 5000 + " confidential") is True
    assert M("confidential " + "x" * 5000) is True
    assert F({"sensitivity": "x" * 5000 + " confidential"}) is True
    assert F({"sensitivity" + "x" * 5000: "high"}) is True


def test_protection_grade_keys_and_bool_verbs():
    assert F({"protection": "confidential"}) is True
    assert F({"data_grade": "high"}) is True
    assert F({"do_not_circulate": True}) is True
    assert F({"never_forward": True}) is True
    assert F({"stay_offline": True}) is True


def test_compound_permission_denial_stays_local():
    assert F({"cloud_allowed": "never_allowed"}) is True
    assert F({"export_allowed": "prohibited_by_policy"}) is True
    assert F({"sharing": "denied_by_admin"}) is True


def test_negatives_stay_non_sensitive():
    for mark in ("public", "non_sensitive", "insensitive",
                 "local_news", "tlp_green", "low"):
        assert M(mark) is False, mark
    assert F({"cloud_allowed": True}) is False
    assert F({"sensitivity": "low"}) is False
    assert F({"share_count": 0}) is False
    assert F({"protection": "enabled"}) is False
    assert F({"data_grade": "a"}) is False
