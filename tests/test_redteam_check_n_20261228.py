"""Redteam-check-n: bool-key confidential declarations, egress
denials, audit secret synonyms, Space alias residuals.

A declaration spelled as a boolean key ({"confidential": true}),
an egress denial ({"internet_access": false}), an air-gapped /
foreign-language mark, a totp/session audit key, a Unicode-slash
or 8.3-alias Space path, a Windows-alias company owner, and a
synonym ownership key ({"space": ...}) all read non-sensitive /
global / clean beside the faces that already refuse them.
"""
from src.common import router_value as r
from src.common import space_value as s

sfm = r.sensitivity_from_mapping


def test_bool_key_confidential_declarations_stay_local():
    for key in ("confidential", "private", "restricted", "internal",
                "secret", "classified", "pii", "phi",
                "is_confidential", "is_private", "contains_pii",
                "has_phi", "do_not_share"):
        assert sfm({key: True}) is True, key
        assert sfm({"nested": {key: True}}) is True, key
    assert sfm({"confidential": "yes"}) is True
    assert sfm({"is_confidential": 1}) is True
    # Negative declarations stay non-sensitive.
    assert sfm({"confidential": False}) is False
    assert sfm({"private": False}) is False
    assert sfm({"public": True}) is False
    assert sfm({"internal_notes": "hello"}) is False


def test_egress_denials_and_local_marks_stay_local():
    for meta in ({"internet_access": False},
                 {"network_access": False},
                 {"egress": "denied"},
                 {"egress_allowed": False},
                 {"upload_allowed": False},
                 {"transfer_allowed": False},
                 {"allow_upload": False},
                 {"send_externally": False},
                 {"cloud": "blocked"},
                 {"external": "blocked"},
                 {"deployment": "on_premises"},
                 {"hosting": "self_hosted"},
                 {"connectivity": "offline"}):
        assert sfm(meta) is True, meta
    for mark in ("air_gapped", "airgap", "on_premises", "on_prem",
                 "self_hosted", "offline", "ssn", "bank_account",
                 "medical_record", "salary", "社外秘", "대외비",
                 "vertraulich", "confidentiel", "个人信息",
                 "禁止外传", "仅供内部使用"):
        assert sfm({"classification": mark}) is True, mark
    assert sfm({"classification": "public"}) is False
    assert sfm({"egress_allowed": True}) is False


def test_audit_secret_synonyms_drop():
    for key in ("session_id", "totp", "otp_code", "cvv", "mnemonic",
                "seed_phrase", "signing_key", "authkey", "sessionkey"):
        assert r.audit_event({key: "x", "name": "a"}) == {"name": "a"}, key
    out = r.audit_event({"count": float("nan"), "ratio": float("inf"),
                         "big": 10 ** 40, "name": "a"})
    assert out["name"] == "a"
    assert out["count"] != out["count"] or out["count"] is None \
        or isinstance(out["count"], str)
    assert out["ratio"] is None or isinstance(out["ratio"], str)
    assert out["big"] is None or isinstance(out["big"], str)


def test_space_alias_residuals_refused():
    for path in ("a∕b.txt", "a⁄b.txt", "a⧵b.txt", "a⧸b.txt",
                 "PROGRA~1/file.txt", "LONGFI~1.TXT",
                 "CON .txt", "a/CON .txt", "a/aux .log"):
        assert s.rel_path_or_none(path) is None, path
    assert s.rel_path_or_none("café/报告.txt") == "café/报告.txt"
    assert s.rel_path_or_none("backup~draft.txt") == "backup~draft.txt"
    for owner in ("CON", "con.txt", "nul", "alice.", "a/b"):
        assert s.company_owner_or_none(owner) is None, owner
    assert s.company_owner_or_none("alice") == "alice"
    assert s.company_owner_or_none("café 团队") is not None
    for meta in ({"space": "sp1"}, {"company": "c1"},
                 {"tenant_id": "t1"}, {"workspace_id": "w1"},
                 {"bot_id": "b1"}, {"owner_id": "alice"}):
        assert s.ownership_meta_view(meta) is None, meta
    assert s.ownership_meta_view({"space_id": "sp1"}) == {"space_id": "sp1"}
    assert s.ownership_meta_view({"note": "x"}) == {"note": "x"}


def test_prior_rounds_still_closed():
    assert sfm({"classification": "eyes_only"}) is True
    assert sfm({"classification": "do_not_share"}) is True
    assert sfm({"cloud_allowed": False}) is True
    assert sfm({"classification": "non_sensitive"}) is False
    assert sfm({"classification": "insensitive"}) is False
    assert s.rel_path_or_none("%2e%2e/etc") is None
    assert s.rel_path_or_none("../etc") is None
    assert s.space_id_or_none("CON") is None
    assert s.space_id_or_none("café-space") == "café-space"
