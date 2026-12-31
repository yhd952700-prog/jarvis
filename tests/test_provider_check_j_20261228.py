"""Provider-check-j guards: namespace/windows/encoded identity,
split-secret text, case-shadow duplicates, base/db path riding."""
from src.common import provider_value as p

SPLIT = "s.k-" + "A" * 30


def test_identity_second_spellings_rejected():
    for bad in ("agent:alice", "human/alice", "agent.alice", "CON",
                "con.txt", "alice:ads", "alice::$DATA", "alice%3aads",
                "../alice", "a/../b", "alice\ue000", "́alice",
                SPLIT):
        assert p.provider_or_none(bad) is None, bad
        assert p.model_or_none(bad) is None, bad
    assert p.provider_or_none("Azure OpenAI") == "Azure OpenAI"
    assert p.provider_or_none("café") == "café"
    assert p.model_or_none("llama3:8b") == "llama3:8b"
    assert p.model_or_none("openai/gpt-4") == "openai/gpt-4"
    assert p.provider_or_none("console") == "console"


def test_split_secret_and_shadow_text_rejected():
    assert p.text_or_default(SPLIT) == ""
    assert p.reason_or_unknown(SPLIT) == "unknown"
    assert p.judged_kwargs({"note": SPLIT}) == {}
    assert p.capabilities_or_empty({"note": SPLIT}) == {}
    msgs = p.judged_chat_messages(
        [{"role": "user",
          "content": [{"type": "text", "text": SPLIT}]}],
        ["user"], allow_block_content=True)
    assert msgs == []
    assert p.text_or_default("docs/guide: intro") == "docs/guide: intro"


def test_case_shadow_duplicates_and_secret_synonyms():
    assert p.labels_or_derived(
        ["Vision", "VISION"], ["a", "b"]) == ["a", "b"]
    assert p.judged_kwargs({"PATH": "a", "path": "b"}) == {"PATH": "a"}
    assert p.capabilities_or_empty(
        {"Vision": True, "VISION": False}) == {"Vision": True}
    assert p.judged_kwargs(
        {"csrf": "x", "jwt": "x", "cookie": "x",
         "session_id": "x", "signature": "x", "author": "me"}
    ) == {"author": "me"}
    msgs = p.judged_chat_messages(
        [{"role": "user", "content": [{"Type": "a", "type": "b"}]}],
        ["user"], allow_block_content=True)
    assert msgs == [{"role": "user", "content": [{"Type": "a"}]}]


def test_base_and_db_url_riding_rejected():
    assert p.base_url_or_none("https://bad_host.example/v1") is None
    assert p.base_url_or_none(
        "https://" + "a" * 64 + ".example/v1") is None
    assert p.base_url_or_none("https://api.example/" + SPLIT) is None
    assert p.base_url_or_none(
        "https://api.example/..%2fsecret") is None
    assert p.base_url_or_none("https://api.example//v1") is None
    assert p.base_url_or_none(
        "https://api.example/v1") == "https://api.example/v1"
    assert p.database_url_for_display(
        "postgres://u:p@db.example/" + SPLIT) == "postgres://db.example"
    assert p.database_url_for_display(
        "postgres://u:p@bad_host/db") == ""
    assert p.database_url_for_display(
        "postgres://u:p@db.example:0/db") == ""


def test_credential_and_type_second_identity():
    assert p.credential_ref_or_none("vault://%2e%2e/secret") is None
    assert p.credential_ref_or_none("vault://a%2fb") is None
    assert p.credential_ref_or_none(
        "vault://connctr/github") == "vault://connctr/github"
    for bad in ("null", "con", "con.txt", "agent.alice", "agent:alice"):
        assert p.provider_type_or_none(bad) is None, bad
    assert p.provider_type_or_none("azure-openai") == "azure-openai"
