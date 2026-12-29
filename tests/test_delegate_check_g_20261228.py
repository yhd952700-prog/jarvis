from src.common.delegate_value import (
    delegate_envelope_space, delegate_refusal_reason, judged_capabilities,
    judged_chain, judged_params, judged_principal, judged_role,
    judged_status, judged_title)


def test_qp_variant_injection_identity_refused():
    for bad in ("alice=20bob", "alice。bob", "alice‐bob",
                "agent∶alice", "alice⁄bob", "alice;bob",
                "alice|bob", "alice,bob", "alice?bob"):
        assert judged_principal(bad) == "", bad
    assert judged_chain(["alice=20bob", "alice"]) == ("alice",)
    assert delegate_envelope_space("alice。bob") == "global_legacy"
    for good in ("alice", "alice.bob", "mary-ann", "llama3:8b",
                 "read:docs", "café"):
        assert judged_principal(good) == good, good


def test_encoded_vocab_reads_true_word():
    assert judged_status("activ&#101;") == "active"
    assert judged_status("compl%65ted") == "completed"
    assert judged_status("fail=65d") == "failed"
    assert judged_role("cod&#101;r") == "coder"
    assert judged_status("garbage") is None
    assert judged_status("active") == "active"


def test_synonym_secret_text_refused():
    assert judged_title("reset_code abcdefgh") is None
    assert judged_title("magic_link abcdefgh") is None
    assert delegate_refusal_reason(
        "p@ssword hunter2value") == "refused"
    assert judged_title("password manager notes") is not None
    assert judged_title("weekly sync notes") is not None


def test_encoded_shadow_duplicate_params_refused():
    assert judged_params({"a": 1, "&#97;": 2}) is None
    assert judged_params({"a": 1, "=61": 2}) is None
    assert judged_params({"a": 1, "%61": 2}) is None
    assert judged_params({"a": 1, "b": 2}) == {"a": 1, "b": 2}


def test_capability_variant_second_identity_refused():
    assert judged_capabilities(
        ["read。docs", "read:docs"]) == ("read:docs",)
    assert judged_capabilities(["read:docs"]) == ("read:docs",)
