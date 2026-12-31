"""network-check-h guards: entity/injection identity, encoded
secret, blank glyphs, garbage-prefix scans, shadow scope,
payload encoded-duplicate/synonym keys and unsafe ints."""
from src.common import network_value as nv

TOK = "A" * 24


def test_entity_injection_edge_identity_refused():
    for bad in ("alice&ampbob", "alice&copybob", "alice;bob",
                "alice|bob", "alice?bob", "alice,bob",
                "alice#bob", ".alice", "-alice", "[alice]",
                "(alice)", "alice..bob"):
        assert nv.judged_identity(bad) is None, bad
    for good in ("AT&T", "café", "llama3:8b", "svc.*", "*",
                 "alice@example.com", "svc/alice"):
        assert nv.judged_identity(good) is not None, good
    assert nv.judged_history_path("a/alice&ampbob.json") is None
    assert nv.judged_history_path("a/café.json") is not None


def test_encoded_secret_and_blank_glyph_refused():
    for bad in (f"%73k-{TOK}", f"sk&#45;{TOK}",
                f"\\u0073k-{TOK}", f"fail %73k-{TOK}"):
        assert nv.clean_errors([bad]) == [], bad
        ok, cleaned = nv.judged_payload({"x": bad})
        assert ok and cleaned == {"x": None}, bad
    for bad in ("a\u2800b", "a\u3164b", "a\ufffcb"):
        assert nv.clean_errors([bad]) == [], repr(bad)
        ok, cleaned = nv.judged_payload({"x": bad})
        assert ok and cleaned == {"x": None}, repr(bad)
    assert nv.clean_errors(["100% coverage ok"]) == [
        "100% coverage ok"]
    ok, cleaned = nv.judged_payload({"x": "fish & chips"})
    assert ok and cleaned == {"x": "fish & chips"}


def test_garbage_prefix_does_not_hide_real_rows():
    handler = lambda m: None  # noqa: E731
    handlers = {f"bad;{i}": handler for i in range(1000)}
    handlers["alice"] = handler
    assert list(nv.clean_handlers(handlers)) == ["alice"]
    errors = ["real error"] + ["x" * 100001] * 100
    assert nv.clean_errors(errors) == ["real error"]


def test_shadow_scope_reads_true_scope():
    assert nv.judged_scope_or_none("L7") == "L7"
    assert nv.judged_scope_or_none("\uff4c7") == "L7"
    assert nv.judged_scope_or_none("l7") == "L7"
    assert nv.judged_scope_or_none("L\uff17") == "L7"
    assert nv.judged_scope_or_none("L8") is None
    assert nv.judged_scope_or_none("alice") is None


def test_payload_keys_and_unsafe_int():
    ok, cleaned = nv.judged_payload(
        {"a": 1, "%61": 2, "jwt": "abc", "signature": "x",
         "csrf": "y", "token_count": 3})
    assert ok and cleaned == {"a": 1, "token_count": 3}
    ok, cleaned = nv.judged_payload({"x": 9007199254740993})
    assert ok and cleaned == {"x": None}
    ok, cleaned = nv.judged_payload({"x": 9007199254740991})
    assert ok and cleaned == {"x": 9007199254740991}
