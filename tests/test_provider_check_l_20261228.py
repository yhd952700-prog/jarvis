"""provider-check-l: variant/wrapped/overlay identity, bare-email
keep, synonym/leet sensitive keys, shadow duplicate keys,
garbage-prefix, wrapped vocabulary, labelled PII, variant host."""
from src.common import provider_value as p


def test_variant_wrapped_overlay_identity_refused():
    for bad in ("alice•bob", "alice⁄bob", "alice⧵bob", "alice⦂bob",
                "alice⸱bob", "alice։bob", "alice।bob", "alice∷bob",
                "[alice]", "«alice»", "(alice)", "alice•", "alice。",
                "a\u0336lice", "ɑlice", "Ꭺlice"):
        assert p.provider_or_none(bad) is None, bad
        assert p.model_or_none(bad) is None, bad
    for good in ("alice", "alice.bob", "mary-ann", "café",
                 "llama3:8b", "AT&T", "alice smith"):
        assert p.provider_or_none(good) == good, good
    # Bare email is a legitimate identity, not a credential.
    assert p.provider_or_none("alice@example.com") == \
        "alice@example.com"
    assert p.credential_ref_or_none("[connctr]/github") is None
    assert p.credential_ref_or_none("alice•bob/github") is None
    assert p.credential_ref_or_none("connctr/github") == \
        "connctr/github"
    assert p.labels_or_derived(["alice•bob", "alice.bob"],
                               ["x", "y"]) == ["x", "y"]


def test_synonym_leet_sensitive_keys_dropped():
    out = p.judged_kwargs({
        "magic_link": "x", "invite_code": "x", "reset_code": "x",
        "verification_code": "x", "p@ssword": "x", "passw0rd": "x",
        "s3cret": "x", "api-k3y": "x", "t0ken": "x",
        "author": "alice", "token_count": 5, "country_code": "CN"})
    assert out == {"author": "alice", "token_count": 5,
                   "country_code": "CN"}
    caps = p.capabilities_or_empty(
        {"magic_link": "x", "p@ssword": "x", "vision": True})
    assert caps == {"vision": True}
    msgs = p.judged_chat_messages(
        [{"role": "user", "content": [
            {"type": "text", "magic_link": "x", "p@ssword": "y",
             "text": "hi"}]}],
        ["user"], allow_block_content=True)
    assert msgs == [{"role": "user", "content": [
        {"type": "text", "text": "hi"}]}]


def test_shadow_duplicate_keys_one_identity():
    assert p.judged_kwargs(
        {"author": "alice", "[author]": "bob"}) == {"author": "alice"}
    assert p.judged_kwargs(
        {"author": "alice", "4uthor": "bob"}) == {"author": "alice"}
    assert p.capabilities_or_empty(
        {"vision": True, "[vision]": False}) == {"vision": True}


def test_garbage_prefix_hides_nothing():
    flood = {f"api_key_{i}": "x" for i in range(1001)}
    flood["region"] = "eu"
    assert p.judged_kwargs(flood) == {"region": "eu"}
    caps = {f"api_key{i}": "x" for i in range(300)}
    caps["vision"] = True
    assert p.capabilities_or_empty(caps) == {"vision": True}


def test_wrapped_vocabulary_reads_true_word():
    hints = p.hints_or_empty({"[retryable]": True,
                              "should_fallback": True})
    assert hints["retryable"] is True
    assert hints["should_fallback"] is True
    assert hints["should_compress"] is False
    msgs = p.judged_chat_messages(
        [{"role": "[user]", "content": "hi"},
         {"role": "us3r", "content": "yo"}], ["user", "assistant"])
    assert [m["role"] for m in msgs] == ["user", "user"]


def test_labelled_pii_and_variant_host_refused():
    for bad in ("voter id: ABC123456", "取件码：123456",
                "身份证号 110101199001011234"):
        assert p.text_or_default(bad) == "", bad
    assert p.text_or_default("password manager notes") == \
        "password manager notes"
    assert p.text_or_default("token count 5") == "token count 5"
    assert p.base_url_or_none(
        "https://api。example。com/v1") is None
    assert p.base_url_or_none(
        "https://api•example.com/v1") is None
    assert p.base_url_or_none(
        "https://api.example.com/[v1]") is None
    assert p.base_url_or_none(
        "https://api.example.com/v1") == \
        "https://api.example.com/v1"
