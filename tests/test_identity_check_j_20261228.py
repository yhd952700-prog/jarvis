"""identity-check-j guards: variant/wrapped/synonym-namespace
second identities, synonym secret, overlay marks, PII metadata
values, wrapped scope phantom."""
from src.common.identity_value import (
    display_name_or_none, fingerprint_or_none, identity_text_or_empty,
    metadata_or_none, permission_or_none, plain_identity_mapping,
    principals_or_empty, scope_name_or_none)

S = "x9Kq7mZ2pL8wR4tY6vN3bH5jF1dS0aG"


def test_variant_and_wrapped_identity_refuse():
    for v in ("alice•bob", "alice⦂bob", "agent∶alice", "alice⁄bob",
              "alice˸bob", "alice⸱bob", "alice։bob", "alice।bob",
              "alice∷bob", "alice\\bob", "[alice]", "«alice»",
              "alice•", "a̶lice"):
        assert identity_text_or_empty(v) == "", v
        assert display_name_or_none(v) is None, v
    for v in ("alice.bob", "mary-ann", "café", "AT&T"):
        assert identity_text_or_empty(v) == v, v
    assert display_name_or_none("Doe, Jane") == "Doe, Jane"
    assert principals_or_empty(["alice", "alice•bob"]) == ["alice"]


def test_synonym_namespace_identity_refuse():
    for v in ("subject:alice", "login:alice", "chief:alice",
              "human•alice", "agent:alice"):
        assert identity_text_or_empty(v) == "", v
    assert identity_text_or_empty("null corp") == "null corp"


def test_synonym_secret_refuses_everywhere():
    for v in (f"magic_link {S}", f"invite_code {S}",
              f"reset_code {S}", f"magic-link {S}",
              "verification_code 123456"):
        assert identity_text_or_empty(v) == "", v
        assert display_name_or_none(v) is None, v
        assert permission_or_none(v) is None, v
        assert metadata_or_none({"note": v}) is None, v
    assert fingerprint_or_none(f"magic_link {S}" + "x" * 20) is None
    assert identity_text_or_empty("password manager") == \
        "password manager"
    assert identity_text_or_empty("token count is 3") == \
        "token count is 3"


def test_variant_permission_and_keys_refuse():
    for v in ("read•all", "[read:all]", "«read:all»", "read∶all",
              "read⁄all", "read:all•"):
        assert permission_or_none(v) is None, v
    assert permission_or_none("read:all") == "read:all"
    assert metadata_or_none({"name": "a", "[name]": "b"}) is None
    assert metadata_or_none({"name": "a", "name•": "b"}) is None
    assert plain_identity_mapping({"name": "a", "[name]": "b"}) is None
    assert metadata_or_none({"name": "a"}) == {"name": "a"}


def test_pii_metadata_value_refuses():
    assert metadata_or_none(
        {"note": "身份证号 110101199001011234"}) is None
    assert metadata_or_none({"note": "team alpha"}) == \
        {"note": "team alpha"}


def test_wrapped_scope_reads_true_scope():
    for v in ("[L1]", "«L1»", "L1。", "L1•"):
        assert scope_name_or_none(v) == "L1", v
    assert scope_name_or_none("L9") is None
    assert scope_name_or_none("garbage") is None
