"""Device-check-f guards: snapshot-url shadow segment /
ordinary segment, online leet-reserved, wrapped connection
state, count prose refused, wrapped single-token entity."""
from src.common import device_value as dv


def test_snapshot_url_shadow_segment_refuses_ordinary_keeps():
    assert dv.snapshot_urls([
        "https://example.com/【alice】",
        "https://example.com/human密alice",
        "https://example.com/nu11",
        "https://example.com/account:alice",
        "https://example.com/docs/guide",
        "https://example.com/password-manager",
        "https://example.com/token-count",
        "http://[::1]:8080/x",
        "https://example.com/café"]) == [
        "https://example.com/docs/guide",
        "https://example.com/password-manager",
        "https://example.com/token-count",
        "http://[::1]:8080/x",
        "https://example.com/café"]


def test_online_leet_reserved_refuses():
    assert dv.online_id_set(
        ["alice", "nu11", "gl0bal_legacy", "bobby"]) == {
        "alice", "bobby"}


def test_connection_state_wrapped_leet_reads_true():
    assert dv.connection_state_or_unknown("【connected】") == "connected"
    assert dv.connection_state_or_unknown("c0nnected") == "connected"
    assert dv.connection_state_or_unknown("c.onnected") == "connected"
    assert dv.connection_state_or_unknown("CONNECTED") == "connected"
    assert dv.connection_state_or_unknown("【disconnected】") == "disconnected"
    assert dv.connection_state_or_unknown("garbage") == "unknown"
    assert dv.connection_state_or_unknown(True) == "unknown"


def test_count_prose_keeps_labelled_refuses():
    assert dv.entity_text("token count 5") == "token count 5"
    assert dv.entity_text("token count is 3") == "token count is 3"
    assert dv.audit_text("pin count is 3") == "pin count is 3"
    assert dv.entity_text("pin code 1234") == ""
    assert dv.entity_text("token_count=5") == ""


def test_wrapped_single_token_entity_refuses():
    assert dv.entity_text("【alice】") == ""
    assert dv.enum_text("《owner》") == ""
    assert dv.entity_text("alice•bob") == ""
    assert dv.entity_text("café ★") == "café ★"
    assert dv.entity_text("docs/guide") == "docs/guide"
