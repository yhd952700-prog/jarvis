"""event-check-i: entity/injection identity, garbage-prefix,
synonym/encoded secret, unsafe int, encoded vocabulary."""
from src.common.event_value import (
    attribution_id, bounded_event_payload, cursor_seq, event_label,
    frame_event_name, judged_signal_envelope, metadata_or_empty,
    pin_key, priority_or_normal, scope_or_closed,
    summary_text_or_empty,
)

SECRET = "sk-" + "A" * 24


def test_entity_injection_edge_identity_refused():
    for raw in ("alice&ampbob", "alice&copybob", "alice&sol;bob",
                "alice;bob", "alice|bob", "alice?bob", "alice,bob",
                "alice&#97;", "%61lice", ".alice", "[alice]",
                "alice..bob", "alice<admin>"):
        assert event_label(raw) is None, raw
        assert attribution_id(raw) is None, raw
    assert frame_event_name("task;done") == "event"
    assert pin_key("alice&ampbob\x00x") is None
    # Legit spellings keep.
    assert event_label("session.open") == "session.open"
    assert event_label("café") == "café"
    assert event_label("AT&T") == "AT&T"
    assert event_label("100% coverage") == "100% coverage"
    assert event_label("llama3:8b") == "llama3:8b"
    assert attribution_id("alice") == "alice"
    # Descriptive metadata text is not an identity.
    out = metadata_or_empty({"note": "hello; world, ok"})
    assert out == {"note": "hello; world, ok"}


def test_metadata_garbage_prefix_and_synonyms():
    raw = {f"bad;{i}": 1 for i in range(200)}
    raw.update({f"api_key_{i}": "x" for i in range(200)})
    raw["real"] = "x"
    assert metadata_or_empty(raw) == {"real": "x"}
    out = metadata_or_empty({
        "jwt": "x", "dsn": "x", "database_url": "x",
        "connection_string": "x", "access_key": "x",
        "auth_code": "x", "verification_code": "x",
        "one_time_code": "x", "apikey2": "x", "password2": "x",
        "token2": "x", "%61pi_key": "x", "api&lowbar;key": "x",
        "country_code": "HK", "token_count": 3, "keep": "yes",
    })
    assert out == {"country_code": "HK", "token_count": 3,
                   "keep": "yes"}


def test_payload_garbage_dup_synonym_encoded_unsafe():
    raw = {f"bad;{i}": 1 for i in range(200)}
    raw["real"] = "x"
    assert bounded_event_payload(raw) == {"real": "x"}
    out = bounded_event_payload({
        "Name": "a", "name": "b", "ｎａｍｅ": "c",
        "jwt": "x", "dsn": "x", "apikey2": "x",
        "%61pi_key": "x", "note": "%73k-" + "A" * 24,
        "n": 9007199254740993, "filler": "⠀ㅤ",
        "ok": "hello; world, ok",
    })
    assert out == {"Name": "a", "note": "[redacted]",
                   "n": "[truncated]", "filler": "[unsupported]",
                   "ok": "hello; world, ok"}


def test_summary_encoded_and_unicode_hyphen_secret_masked():
    for raw in ("key %73k-" + "A" * 24 + " end",
                "key sk&#45;" + "A" * 24 + " end",
                "key sk‐" + "A" * 24 + " end"):
        out = summary_text_or_empty(raw)
        assert "A" * 24 not in out, raw
        assert "key" in out and "end" in out, raw


def test_encoded_vocabulary_reads_true_word():
    assert priority_or_normal("h&#105;gh") == "high"
    assert priority_or_normal("%68igh") == "high"
    assert scope_or_closed("&#76;0") == "L0"
    env, reason = judged_signal_envelope({
        "topic": "task.done", "payload": {}, "source": "x",
        "priority": "h&#105;gh"})
    assert reason is None and env["priority"] == "high"


def test_envelope_identity_and_unsafe_int_and_cursor():
    for raw in (
            {"topic": "task.done", "payload": {},
             "source": "alice&ampbob"},
            {"topic": "task.done", "payload": {}, "source": "x",
             "correlation_id": "alice;bob"},
            {"topic": "task.done", "source": "x",
             "payload": {"n": 9007199254740993}}):
        env, reason = judged_signal_envelope(raw)
        assert env is None and reason, raw
    env, reason = judged_signal_envelope({
        "topic": "task.done", "payload": {"n": 42},
        "source": "worker-1", "correlation_id": "alice"})
    assert reason is None and env["payload"] == {"n": 42}
    # Leading-zero seq is a second cursor spelling.
    assert cursor_seq("stream", "stream:0005") is None
    assert cursor_seq("stream", "stream:0") == 0
    assert cursor_seq("stream", "stream:5") == 5
