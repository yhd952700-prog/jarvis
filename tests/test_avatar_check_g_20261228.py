"""avatar-check-g: entity/injection identity, encoded secret,
secret-synonym payload keys, garbage-prefix masking."""
from src.common.mascot_value import (
    activity_or_none, collaborators_or_empty, detail_or_empty,
    detail_text, mascot_event_type_or_none, mascot_id_or_none,
    payload_or_none, persist_path_or_none, seen_ids_or_empty)

TOK = "A" * 24


def test_entity_injection_edge_identities_refused():
    for bad in ("alice&ampbob", "alice&copybob", "alice&#97;",
                "alice&sol;bob", "alice;bob", "alice|bob",
                "alice?bob", "alice,bob", "alice#bob",
                "alice<bob", "alice>bob", ".alice", "-alice",
                "[alice]", "(alice)", "alice..bob"):
        assert mascot_id_or_none(bad) is None, bad
    for good in ("alice", "AT&T", "100%", "café", "中文名",
                 "mary-ann", "llama3:8b", "★", "bot-1"):
        assert mascot_id_or_none(good) == good, good
    # Event types are not identities: dotted types keep.
    assert mascot_event_type_or_none("session.open") == "session.open"
    assert payload_or_none({"a": 1, "&#97;": 2}) is None
    assert payload_or_none({"&#116;oken": "abc"}) is None
    assert collaborators_or_empty(["alice&ampbob", "alice"]) == ["alice"]
    activity = activity_or_none({
        "type": "collaborating",
        "collaborators": ["alice;bob", "alice"],
        "task_id": "alice&ampbob", "step": "ok"})
    assert activity["collaborators"] == ["alice"]
    assert activity["task_id"] is None


def test_encoded_and_dash_secret_refused():
    for bad in (f"%73k-{TOK}", f"sk&#45;{TOK}",
                f"sk&hyphen;{TOK}", f"sk\u2010{TOK}",
                f"sk\u2212{TOK}", f"&#115;k-{TOK}",
                f"s%6b-{TOK}"):
        assert detail_text(bad) == "", bad
        assert mascot_id_or_none(bad) is None, bad
        assert payload_or_none({"note": bad}) is None, bad
    assert detail_text("100% coverage") == "100% coverage"
    assert detail_text("fish & chips") == "fish & chips"


def test_secret_synonym_payload_keys_dropped():
    for key in ("jwt", "signature", "csrf", "dsn",
                "database_url", "connection_string",
                "backup_code", "access_key", "master_key",
                "auth_code", "verification_code",
                "one_time_code", "apikey2"):
        assert payload_or_none({key: "abc123"}) == {}, key
        assert payload_or_none({"note": {key: "abc123"}}) == {
            "note": {}}, key
    assert payload_or_none({"country_code": "CN"}) == {
        "country_code": "CN"}
    assert payload_or_none({"token_count": 5}) == {"token_count": 5}
    assert detail_or_empty({"jwt": "abc", "prompt": "hi"}) == {
        "prompt": "hi"}


def test_garbage_prefix_does_not_hide_real_rows():
    assert collaborators_or_empty([""] * 10000 + ["alice"]) == ["alice"]
    assert collaborators_or_empty([None] * 50000 + ["alice"]) == ["alice"]
    assert seen_ids_or_empty([""] * 200000 + ["alice"]) == ["alice"]
    stored = {f"k{i}": i for i in range(100000)}
    stored["prompt"] = "hi"
    assert detail_or_empty(stored)["prompt"] == "hi"


def test_persist_entity_segment_refused():
    assert persist_path_or_none("/tmp/alice&ampbob.db") is None
    assert persist_path_or_none("/tmp/alice&#97;.db") is None
    assert persist_path_or_none("/tmp/avatar.db") == "/tmp/avatar.db"
    assert persist_path_or_none("/tmp/my avatar.db") == \
        "/tmp/my avatar.db"
