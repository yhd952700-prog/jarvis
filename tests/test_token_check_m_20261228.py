"""Token-check-m guards: variant/wrapped/namespace identity,
labelled PII, shadow metadata keys, wrapped/leet vocab."""
import pytest

from src.common import token_value as tv

PII = "身份证号: 110101199001011234"


def test_variant_wrapped_overlay_namespace_identity_refused():
    for bad in ("alice•bob", "alice⦂bob", "alice⸱bob",
                "alice։bob", "alice।bob", "alice∷bob",
                "alice•", "[alice]", "«alice»", "(alice)",
                "a̶lice", "subject:alice", "login:alice",
                "chief:alice", "human•alice", "agent:alice",
                "session:alice"):
        assert tv.subject_or_none(bad) is None, bad
        assert tv.claim_list_clean([bad]) == [], bad
    for good in ("AT&T", "café", "mary-ann", "Mary Jane",
                 "alice.bob", "alice@example.com", "llama3:8b",
                 "read:docs", "role:admin", "*"):
        assert tv.subject_or_none(good) == good or \
            good in ("role:admin",), good
    assert tv.claim_list_clean(
        ["read:docs", "role:admin", "*"]) == [
            "read:docs", "role:admin", "*"]
    # human:<name> is the canonical identity id on the
    # subject face only; as a claim it still refuses (ci45).
    assert tv.subject_or_none("human:alice") == "human:alice"
    assert tv.claim_list_clean(["human:alice"]) == []
    assert tv.subject_or_none("human:") is None
    assert tv.subject_or_none("human:null") is None


def test_labelled_pii_refused_everywhere():
    for bad in (PII, "手机号: 13800138000",
                "voter id: ABC123456"):
        assert tv.subject_or_none(bad) is None, bad
        assert tv.claim_list_clean([bad]) == [], bad
        assert tv.optional_label_or_none(
            bad, 256, display=True) is None, bad
        assert tv.metadata_clean({"note": bad}) == {}, bad
        assert tv.judged_token_params({"note": bad}) == {}, bad
        with pytest.raises(ValueError):
            tv.metadata_or_raise({"note": bad})
    assert tv.metadata_clean(
        {"note": "café meeting", "author": "alice"}) == {
            "note": "café meeting", "author": "alice"}
    assert tv.judged_token_params(
        {"total_tokens": 5}) == {"total_tokens": 5}


def test_shadow_metadata_keys_refused():
    for bad in ({"name": "x", "[name]": "y"},
                {"name": "x", "name•": "y"},
                {"name": "x", "«name»": "y"}):
        assert tv.metadata_clean(bad) == {"name": "x"}, bad
        assert tv.judged_token_params(bad) == {"name": "x"}, bad
        with pytest.raises(ValueError):
            tv.metadata_or_raise(bad)


def test_wrapped_leet_vocab_reads_true_word():
    assert tv.algorithm_or_raise("[HS256]") == "HS256"
    assert tv.algorithm_or_raise("HS256。") == "HS256"
    assert tv.algorithm_or_raise("H5256") == "HS256"
    assert tv.revocation_kind_or_raise("[access]") == "access"
    assert tv.revocation_kind_or_raise("acc355") == "access"
    assert tv.proof_scope_or_none("[any]") == "any"
    assert tv.proof_scope_or_none("4ny") == "any"
    with pytest.raises(ValueError):
        tv.algorithm_or_raise("[HS999]")
    with pytest.raises(ValueError):
        tv.revocation_kind_or_raise("[banana]")
    assert tv.proof_scope_or_none("[banana]") is None
