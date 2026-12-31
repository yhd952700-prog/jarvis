"""redteam-check-p: local-retention declarations, TLP marks,
synonym ownership keys, ~user path, audit seed key."""
from src.common.router_value import (
    audit_event, sensitivity_from_mapping, sensitivity_mark)
from src.common.space_value import (
    manifest_or_none, ownership_meta_view, rel_path_or_none)


def test_local_retention_bool_keys_stay_local():
    for key in ("must_stay_local", "keep_local", "do_not_send",
                "never_share", "local_processing_only",
                "stay_on_device", "keep_on_premises"):
        assert sensitivity_from_mapping({key: True}) is True, key
        assert sensitivity_from_mapping({key: "true"}) is True, key
        assert sensitivity_from_mapping({key: False}) is False, key


def test_leaves_device_denials_stay_local():
    for key in ("data_leaves_device", "off_device",
                "leaves_machine", "sent_externally"):
        assert sensitivity_from_mapping({key: False}) is True, key
    assert sensitivity_from_mapping({"cloud": "local"}) is True
    assert sensitivity_from_mapping({"cloud": "allowed"}) is False
    assert sensitivity_from_mapping(
        {"data_leaves_device": True}) is False


def test_tlp_and_protected_marks_stay_local():
    for mark in ("TLP:RED", "tlp_amber", "TLP:AMBER+STRICT",
                 "PROTECTED", "protected_b",
                 "attorney_work_product", "work_product"):
        assert sensitivity_from_mapping(
            {"classification": mark}) is True, mark
        assert sensitivity_mark(mark) is True, mark
    # TLP:CLEAR/GREEN are shareable, public stays non-sensitive.
    assert sensitivity_mark("TLP:CLEAR") is False
    assert sensitivity_mark("TLP:GREEN") is False
    assert sensitivity_from_mapping(
        {"classification": "public"}) is False


def test_synonym_ownership_keys_refuse_meta():
    for key in ("org_id", "team_id", "project_id", "namespace",
                "scope_id", "organisation_id", "organization_id",
                "group_id", "account_id"):
        assert ownership_meta_view({key: "x"}) is None, key
    assert ownership_meta_view({"note": "hi"}) == {"note": "hi"}
    assert ownership_meta_view(
        {"space_id": "s1"}) == {"space_id": "s1"}


def test_tilde_user_path_refused():
    assert rel_path_or_none("~root/x") is None
    assert rel_path_or_none("~alice/docs/a.txt") is None
    assert manifest_or_none(["~root/x"]) is None
    assert rel_path_or_none("docs/~draft.txt") == "docs/~draft.txt"
    assert rel_path_or_none("café/笔记.txt") == "café/笔记.txt"


def test_audit_seed_key_dropped():
    out = audit_event({"seed": "word word word", "note": "ok"})
    assert "seed" not in out and out["note"] == "ok"
    out = audit_event({"seedling": "green", "note": "ok"})
    assert out["seedling"] == "green"


def test_prior_rounds_still_closed():
    # 前科复打: deep burial, eyes_only, do_not_share, CON space,
    # bool-key confidential, human:/null approval shapes.
    assert sensitivity_from_mapping(
        {"a": {"b": {"classification": "eyes_only"}}}) is True
    assert sensitivity_from_mapping(
        {"classification": "do_not_share"}) is True
    assert sensitivity_from_mapping({"confidential": True}) is True
    assert sensitivity_from_mapping(
        {"cloud_allowed": False}) is True
    assert rel_path_or_none("CON/x") is None
    assert rel_path_or_none("../x") is None
