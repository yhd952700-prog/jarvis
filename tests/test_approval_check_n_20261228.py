"""approval-check-n guard (2026-12-28).

QP/variant/wrapped identity second ledger, encoded shadow
keys beside exact fields, synonym/split/variant secret text
and leet/synonym decision keys, encoded vocabulary reading
unknown (encoded rejected resurrecting as pending).
"""
import time

from src.common import approval_value as a

SHADOW_IDENTITIES = [
    "alice=20bob", "role=3aadmin", "alice\u2010bob",
    "agent\u2236alice", "alice\u00b7bob", "alice\u2013bob",
    "alice\u02f8bob", "alice\u29c2bob", "\u00abnull\u00bb",
    "\u00abalice\u00bb",
]
KEPT_IDENTITIES = ["alice", "mary-ann", "alice.bob",
                   "caf\u00e9", "AT&T", "a=b"]


def test_qp_variant_identity_refused_every_face():
    for value in SHADOW_IDENTITIES:
        assert a.identity_or_invalid(value) == a.INVALID_IDENTITY
        assert a.space_id_or_none(value) is None
        assert a.approval_id_or_none(value) is None
        assert a.exact_token_or_empty(value) == ""
        assert a.targets_or_none([value]) is None
    assert a.targets_or_none(["alice\u2044bob"]) is None
    for value in KEPT_IDENTITIES:
        assert a.identity_or_invalid(value) == value
    assert a.targets_or_none(["Fish & Chips"]) == ["Fish & Chips"]
    assert a.targets_or_none(["/tmp/file"]) == ["/tmp/file"]


def test_encoded_shadow_keys_refused():
    rule = {"rule_id": "r1", "fingerprint": "fp1",
            "amount_cap": 10}
    for key in ("amount&#95;cap", "%61mount_cap",
                "=61mount_cap"):
        assert a.rule_record_or_none({**rule, key: 999999}) is None
    binding = {"session_id": "s1", "space_id": "sp1",
               "bot_key": "b1", "kind": "desktop",
               "fingerprint": "fp1",
               "expires_at": time.time() + 3600,
               "consumed": False}
    for key in ("consum&#101;d", "%63onsumed", "=63onsumed"):
        assert a.binding_record_or_none(
            {**binding, key: True}) is None
    assert a.binding_record_or_none(binding) is not None
    scope = {"space_id": "sp1", "agent_id": "alice",
             "targets": ["t1"], "kind": "k",
             "operation": "read"}
    assert a.scope_is_valid(scope)
    assert not a.scope_is_valid({**scope, "oper&#97;tion": "delete"})


def test_synonym_split_secret_and_decision_keys():
    for text in ("reset_code=123456",
                 "magic_link=https://x/?t=abcdef",
                 "s k-1234567890abcdefghij",
                 "sk -1234567890abcdefghij",
                 "token\u2236abcdefghijklmnop"):
        assert a.subject_or_none(text) is None
        assert a.action_or_none(text) is None
    assert a.subject_or_none("password manager review")
    assert a.subject_or_none("token_count=5")
    for payload in ({"s3cret": "x"}, {"t0ken": "x"},
                    {"reset_code": "123456"},
                    {"magic_link": "https://x/?t=abcdef"}):
        assert a.decision_extra_or_none(payload) is None
    assert a.decision_extra_or_none({"token_count": 5}) == {
        "token_count": 5}
    assert a.decision_extra_or_none({"note": "hello"}) == {
        "note": "hello"}


def test_encoded_vocabulary_reads_true_word():
    assert a.status_or_none("reject&#101;d") == "rejected"
    assert a.status_or_none("%61pproved") == "approved"
    assert a.status_or_none("=70ending") == "pending"
    assert a.workflow_status_or_empty("expir&#101;d") == "expired"
    assert a.workflow_status_or_empty("execut&#101;d") == "executed"
    assert a.risk_level_or_none("L&#79;W") == "LOW"
    assert a.risk_level_or_none("%48IGH") == "HIGH"
    assert a.status_or_none("garbage") is None
    assert a.workflow_status_or_empty("garbage") == ""
    assert a.stored_risk_level("garbage") == "HIGH"
