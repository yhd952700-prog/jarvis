"""privacy-check-l guards: leet/QP/synonym plaintext fields,
QP/split secrets, QP/variant/injection identities, record
shadow keys and wrapped chain fields."""
from src.common.privacy_value import (has_plaintext_key_field,
                                      has_secret_text_field,
                                      judged_record, judged_space_id)

SECRET = "sk-" + "A" * 24


def test_leet_qp_synonym_plaintext_fields_refused():
    for key in ("p@ssword", "s3cret", "t0ken", "api-k3y",
                "pass=77ord", "reset_code", "magic_link",
                "invite_code", "activation_code", "license_key",
                "my_reset_code"):
        assert has_plaintext_key_field({key: "x"}), key
    for key in ("token_count", "author", "license_note",
                "country_code"):
        assert not has_plaintext_key_field({key: "x"}), key


def test_qp_split_secret_text_refused():
    for value in ("=73k-" + "A" * 24, "sk_-" + "A" * 24,
                  "s_k-" + "A" * 24, "=67hp_" + "A" * 36):
        assert has_secret_text_field({"note": value}), value
    assert not has_secret_text_field({"note": "a=20b prose"})


def test_qp_variant_injection_identity_refused():
    for value in ("alice=20bob", "alice。bob", "alice‐bob",
                  "agent∶alice", "«null»", "alice;bob",
                  "alice,bob", "alice?bob", "alice#bob"):
        assert judged_space_id(value) is None, value
    for value in ("alice.bob", "mary-ann", "café", "AT&T", "a=b"):
        assert judged_space_id(value) == value, value


def test_record_shadow_and_wrapped_chain_refused():
    assert judged_record({"space_id": "s1", "n": 1, "=6e": 2}) is None
    assert judged_record({"space_id": "s1", "[hash]": "x"}) is None
    assert judged_record({"space_id": "s1", "«hash»": "x"}) is None
    assert judged_record(
        {"space_id": "s1", "note": "=73k-" + "A" * 24}) is None
    assert judged_record({"space_id": "s1", "p@ssword": "x"}) is None
    assert judged_record({"space_id": "s1", "n": 1}) is not None
