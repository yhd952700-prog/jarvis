"""score-check-c 20261228 guard: encoded/filler secret text,
entity identity second ledger, metadata shadow/secret keys."""
from src.common.score_value import (
    critique_fields_judged,
    critique_text_or_none,
    delta_fields_judged,
    entry_fields_judged,
    feedback_fields_judged,
    feedback_id_or_none,
)

SECRET = "sk-abcdefgh12345678"


def test_encoded_secret_refused():
    for text in ("%73k-abcdefgh12345678", "sk&#45;abcdefgh12345678",
                 "sk\u2010abcdefgh12345678",
                 "&#115;k-abcdefgh12345678",
                 "\\u0073k-abcdefgh12345678", SECRET):
        assert critique_text_or_none(text) is None, text
    assert delta_fields_judged(
        0, 1, 0.1, {}, "%73k-abcdefgh12345678",
        {"quality"}) is None
    # Bare prose keeps.
    assert critique_text_or_none("fish & chips, 100% coverage")
    assert critique_text_or_none("café 好")


def test_filler_text_refused():
    for text in ("\u3164\u3164", "\u2800\u2800", "\ufffc",
                 "good\u3164", "\u115f", "\uffa0"):
        assert critique_text_or_none(text) is None, repr(text)
    assert entry_fields_judged(
        "e1", 1, "critique", "\u3164\u3164", {}, 1700000000,
        {"critique"}) is None


def test_entity_identity_refused():
    for ident in ("alice&ampbob", "alice&copybob", "alice;bob",
                  "alice|bob", ".alice", "alice..bob", "[alice]",
                  "alice,bob", "alice?bob", "alice#bob"):
        assert feedback_id_or_none(ident) is None, ident
    assert feedback_fields_judged(
        "f1", "alice&ampbob", None, None, "in", "out", "good",
        0.5, None) is None
    assert entry_fields_judged(
        "alice&ampbob", 1, "critique", "ok", {}, 1700000000,
        {"critique"}) is None
    # Legit ids keep.
    assert feedback_id_or_none("task-1.2_a")
    assert feedback_id_or_none("AT&T")


def test_metadata_shadow_and_secret_keys_refused():
    base = ("e1", 1, "critique", "ok")
    assert entry_fields_judged(
        *base, {"Name": "a", "name": "b"}, 1700000000,
        {"critique"}) is None
    assert entry_fields_judged(
        *base, {"a": "1", "%61": "2"}, 1700000000, {"critique"}) is None
    for key in ("jwt", "database_url", "apikey2", "password2"):
        assert entry_fields_judged(
            *base, {key: "x"}, 1700000000, {"critique"}) is None, key
    ok = entry_fields_judged(
        *base, {"score": 0.5, "token_count": 3}, 1700000000, {"critique"})
    assert ok is not None and ok["metadata"]["token_count"] == 3


def test_critique_encoded_secret_summary_refused():
    assert critique_fields_judged(
        0.5, [("quality", 0.5, "ok")],
        "%73k-abcdefgh12345678", [], [], [], {"quality"}) is None
    assert critique_fields_judged(
        0.5, [("quality", 0.5, "ok")], "fine", [], [], [],
        {"quality"}) is not None
