"""principal-check-m: edge/entity/ADS/wrapped identity shapes.

Probe-proven 2026-12-28: the base principal authority accepted
edge-punctuation, entity/percent-encoded, ADS, $-device and
punctuation-wrapped reserved spellings beside the bare identity
while label/model/binding/report faces already refused them.
"""
from src.common.principal_names import (
    principal_or_none, principals_list_or_none, principals_or_empty)


def test_edge_punctuation_second_identity_refused():
    for bad in (".alice", "-alice", "(alice)", "_alice", "alice-",
                "alice_", "!alice", "alice!", "alice,", "'alice'",
                '"alice"', ":alice", "alice:", "::alice", "a..b",
                "alice::bob", "..;alice", "alice$"):
        assert principal_or_none(bad) is None, bad


def test_entity_percent_encoded_shadow_refused():
    for bad in ("&#97;lice", "alice&amp;bob", "%61lice",
                "alice%2fbob", "alice%3abob"):
        assert principal_or_none(bad) is None, bad


def test_ads_and_dollar_device_refused():
    for bad in ("alice:ads.txt", "alice:$data.txt", "conin$",
                "conout$", "clock$", "conin$.txt"):
        assert principal_or_none(bad) is None, bad


def test_wrapped_reserved_refused():
    for bad in ("(null)", "[agent:alice]", "(con)", "[null]",
                "(role:admin)", "{agent:alice}", "null!"):
        assert principal_or_none(bad) is None, bad


def test_collections_fail_closed_on_new_shapes():
    assert principals_or_empty([".alice", "bob"]) == frozenset({"bob"})
    assert principals_list_or_none(["alice", "(null)"]) is None
    assert principals_list_or_none(["alice", "bob"]) == ["alice", "bob"]


def test_legitimate_names_keep():
    for good in ("alice", "alice smith", "café", "叶宏达",
                 "alice@example.com", "llama3:8b", "humanity:alice",
                 "CON corp", "console", "alice-bob", "alice_bob",
                 "alice.bob", "o'brien", "café ★", "★", "null corp",
                 "jarvis.local.heartbeat", "system.status",
                 "space.acme", "agent@alice.example", "rock & roll",
                 "100% coverage", "50%off", "анна", "human:alice"):
        assert principal_or_none(good) is not None, good
    assert principal_or_none("human:alice") == "alice"
