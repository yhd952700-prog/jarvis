from src.common.audit_value import (
    token_or_none, text_or_none, message_or_none,
    details_copy_or_none, export_redact_or_none,
    projection_redact, stats_breakdown, db_path_or_none,
    report_dir_or_none, trail_details_or_none)

S = "sk-" + "A" * 30
SPLIT = "s.k-" + "A" * 30

def test_token_second_identities():
    for v in ["alice%2fbob", "alice:ads", "alice::$DATA",
              "agent:alice", "human/alice", "CON", "con.txt",
              ".alice", "alice.", "a..b", "-alice", "alice-",
              "a//b", "a/./b", "../etc", "alice@", "@alice"]:
        assert token_or_none(v) is None, v
    for v in ["llama3:8b", "abc@google.com", "urn:uuid:1234",
              "café", "track.1", "state_change", "auth.login",
              "/api/v1", "user:alice:api"]:
        assert token_or_none(v) == v, v

def test_text_message_shadow_split_secret():
    assert text_or_none(SPLIT) is None
    assert text_or_none("a\ue000b") is None
    assert text_or_none("\u0301hello") is None
    assert text_or_none("café ok") == "café ok"
    assert message_or_none("hi\ue000there") is None
    assert message_or_none("\u0301hi") is None
    assert message_or_none("hello\nworld") == "hello\nworld"

def test_details_split_secret_homoglyph_key():
    assert details_copy_or_none({"note": SPLIT}) is None
    assert details_copy_or_none({"аction": "y"}) is None
    assert details_copy_or_none({"note": "a\ue000b"}) is None
    assert details_copy_or_none({"note": "café"}) == {"note": "café"}

def test_export_projection_sensitive_synonyms_dup():
    out = export_redact_or_none(
        {"csrf": "y", "jwt": "z", "author": "alice"})
    assert out == {"csrf": "[redacted]", "jwt": "[redacted]",
                   "author": "alice"}
    assert export_redact_or_none(
        {"action": "x", "ａｃｔｉｏｎ": "y"}) is None
    proj = projection_redact({"csrf": "y", "a": 1, "ａ": 2})
    assert proj == {"csrf": "[redacted]", "a": 1}

def test_stats_breakdown_split_secret():
    out = stats_breakdown({SPLIT + ":ok": 3, "auth:ok": 2})
    assert out == {"auth:ok": 2}

def test_paths_secret_pua():
    assert db_path_or_none(S + ".db") is None
    assert db_path_or_none("/tmp/\ue000.db") is None
    assert db_path_or_none("/tmp/audit.db") == "/tmp/audit.db"
    assert report_dir_or_none(S) is None
    assert report_dir_or_none("/tmp/reports") == "/tmp/reports"
    assert trail_details_or_none(
        {"note": SPLIT, "ok": 1})["note"] == "[redacted]"
