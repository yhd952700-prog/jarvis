"""redteam-check-i: compound sensitivity marks/keys, audit value
leak, company-owner namespace second identity, prior re-attack."""
from src.common import router_value as rv
from src.common import space_value as sv


def test_compound_marks_hold_local():
    for mark in ("very_confidential", "confidential_internal",
                 "sensitive_personal_data", "top_secret_data",
                 "company_private", "restricted_access",
                 "do_not_distribute", "not_for_public_release",
                 "export_controlled", "level_high", "high_level",
                 "tier_iii", "classification_level_3"):
        assert rv.sensitivity_mark(mark) is True, mark


def test_compound_keys_judged():
    for key in ("isSensitiveData", "data_sensitivity_level",
                "classification_label", "visibility", "disclosure",
                "distribution", "sharing_level", "export_control"):
        assert rv.sensitivity_from_mapping(
            {key: "confidential"}) is True, key
        assert rv.sensitivity_from_mapping(
            {key: "public"}) is False, key


def test_negatives_stay_cloud():
    for mark in ("public", "low", "insensitive", "non_sensitive",
                 "not_sensitive", "false", "0"):
        assert rv.sensitivity_mark(mark) is False, mark


def test_audit_secret_value_not_logged_verbatim():
    secret = "sk-live-1234" + "567890abcdef"
    event = rv.audit_event({"note": secret, "plain": "hello"})
    assert secret not in str(event)
    assert event["plain"] == "hello"


def test_company_owner_namespace_second_identity_refused():
    for owner in ("agent:alice", "bot:alice",
                  "user:alice", "owner:alice", "space:alpha",
                  "principal:alice", "role:admin",
                  "ａｇｅｎｔ:alice"):
        assert sv.company_owner_or_none(owner) is None, owner
    assert sv.company_owner_or_none("alice") == "alice"
    # human: canonicalises onto the bare identity (one owner)
    assert sv.company_owner_or_none("human:alice") == "alice"
    assert sv.company_owner_or_none("café 团队") is not None


def test_prior_reattack_still_closed():
    deep = {"a": {"b": {"c": {"d": {"e": {"f": {"g": {
        "sensitivity": "confidential"}}}}}}}}
    assert rv.sensitivity_from_mapping(deep) is True
    assert rv.sensitivity_mark("eyes_only") is True
    assert rv.sensitivity_mark("do_not_share") is True
    assert sv.space_id_or_none("CON") is None
    assert sv.company_owner_or_none("null") is None
