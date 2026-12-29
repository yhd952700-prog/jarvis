"""Grant check o (2026-12-28): QP/variant identity, synonym
secret text, split-secret garbage prefix.

QP (``alice=20bob`` / ``role=3aadmin``) and variant-punctuation
(``alice。bob`` / ``alice‐bob`` / ``agent∶alice``) spellings rode
grant identity beside the bare name while catalog/label faces
already refused them; sensitive-synonym assignments
(connection_string/database_url/jwt/reset_code) rode grant
reason/evidence; distinct split-secret garbage rows ate the
judged-row cap and hid the real grant after them.  Legit
mary-ann/alice.bob/model/spaced-purpose/café spellings keep.
"""
from src.common.grant_value import (
    consent_evidence_or_none, consent_map_or_empty,
    grant_id_or_none, grant_reason_or_none, stored_grant_ids)


def test_qp_variant_identity_refused():
    for bad in ("alice=20bob", "role=3aadmin", "human=3aalice",
                "agent=3aalice", "alice。bob", "alice‐bob",
                "agent∶alice", "alice·bob", "alice–bob",
                "alice—bob", "alice˸bob", "alice⦂bob",
                "aliceːbob", "aliceˑbob"):
        assert grant_id_or_none(bad) is None, bad
    assert stored_grant_ids(["alice=20bob", "bob"]) == ["bob"]
    assert consent_map_or_empty(
        {"role=3aadmin": True, "bob": True}) == {"bob": True}


def test_synonym_secret_text_refused_reason_evidence():
    for bad in (
            "connection_string: Server=x;Password=y",
            "database_url: postgres://u:p@h/db",
            "jwt: abcdefghijklmnop",
            "reset_code: 12345678",
            "magic_link: https://x/y?k=abcdefgh",
            "invite_code: ABCD1234EFGH",
            "recovery_code: ABCD-1234-EFGH"):
        assert grant_reason_or_none(bad) is None, bad
        assert consent_evidence_or_none(bad, 1024) is None, bad


def test_split_secret_garbage_prefix_does_not_hide_grant():
    for shape in ("s k-", "sk -", "sk_-", "g hp_", "ghp _"):
        rows = [shape + "a" * 20 + str(i) for i in range(10001)]
        assert stored_grant_ids(rows + ["bob"]) == ["bob"], shape
        consent = consent_map_or_empty(
            {row: True for row in rows} | {"bob": True})
        assert consent == {"bob": True}, shape


def test_legit_spellings_keep():
    assert grant_id_or_none("mary-ann") == "mary-ann"
    assert grant_id_or_none("alice.bob") == "alice.bob"
    assert grant_id_or_none("llama3:8b") == "llama3:8b"
    assert grant_id_or_none("marketing emails") \
        == "marketing emails"
    assert grant_id_or_none("café") == "café"
    assert grant_id_or_none("AT&T") == "AT&T"
    assert grant_id_or_none("a=b") == "a=b"
    assert grant_id_or_none("token_count") == "token_count"
    assert grant_reason_or_none("café approved") == "café approved"
    assert grant_reason_or_none("password manager tips") \
        == "password manager tips"
    assert grant_reason_or_none("token_count: 42") \
        == "token_count: 42"
    assert grant_reason_or_none("api_key_id: abc123") \
        == "api_key_id: abc123"
    assert consent_evidence_or_none("Mozilla/5.0", 1024) \
        == "Mozilla/5.0"
