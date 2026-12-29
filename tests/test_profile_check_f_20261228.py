"""Profile-check-f: entity/encoded/injection identity and
encoded secret spellings beside the bare profile (2026-12-28)."""
from src.common import profile_value as pv

TOK = "a" * 24


def test_entity_encoded_injection_identity_refused():
    for bad in ("alice&ampbob", "alice&copybob", "alice&#97;",
                "%61lice", "alice&sol;bob", "alice;bob",
                "alice|bob", "alice?bob", "alice,bob",
                "alice<bob", ".alice", "-alice", "[alice]",
                "alice..bob", "alice::bob"):
        assert pv.profile_or_none("name", bad) is None, bad
        assert pv.registry_or_none("space_id", bad) is None, bad
    assert pv.registry_or_none("model_id", "gpt&amp4") is None
    assert pv.registry_or_none("space_id", "alice:ads.txt") is None
    assert pv.registry_or_none("department", "sales&ampops") is None
    assert pv.profile_or_none("name", "AT&T") == "AT&T"
    assert pv.profile_or_none("name", "café") == "café"
    assert pv.profile_or_none("name", "沉稳 😀") == "沉稳 😀"
    assert pv.registry_or_none("model_id", "llama3:8b") == "llama3:8b"
    assert pv.registry_or_none("model_id", "gpt-5.1") == "gpt-5.1"
    assert pv.registry_or_none("department", "财务") == "财务"


def test_encoded_secret_refused_everywhere():
    for bad in (f"%73k-{TOK}", f"sk&#45;{TOK}",
                f"sk&hyphen;{TOK}", f"sk&hyphen{TOK}",
                f"sk\u2010{TOK}", f"%2573k-{TOK}",
                f"\\u0073k-{TOK}"):
        assert pv.profile_or_none("job", bad) is None, bad
        assert pv.profile_for_prompt("job", bad) == "", bad
        assert pv.registry_or_none("model_id", bad) is None, bad
    assert pv.profile_or_none("job", "fish & chips") == "fish & chips"
    assert pv.profile_or_none("job", "100% coverage") == "100% coverage"


def test_encoded_vocabulary_reads_true_word():
    assert pv.profile_or_empty("%6eame", "alice") == "alice"
    assert pv.profile_or_empty("n&#97;me", "alice") == "alice"
    assert pv.registry_or_none("shape", "bl%6fb") == "blob"
    assert pv.registry_or_none("shape", "bl&#111;b") == "blob"
    assert pv.registry_or_none("shape", "not-a-shape") is None


def test_avatar_entity_injection_segment_reads_empty():
    for seg in ("alice&ampbob", "alice;bob", "alice,bob",
                ".alice", "alice|bob"):
        assert pv.avatar_url_or_empty(
            f"/v1/workbench/bots/{seg}/avatar") == "", seg
    assert pv.avatar_url_or_empty(
        "/v1/workbench/bots/alice/avatar") == \
        "/v1/workbench/bots/alice/avatar"
