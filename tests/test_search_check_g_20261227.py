"""search-check-g guards: shadow identity, noncharacters, split
secret, future epoch, evil keys, garbage limit bounds."""
import time
import unicodedata

from src.common import search_value as sv

SECRET_TAIL = "A" * 40


def test_shadow_identity_canonical():
    nfd = unicodedata.normalize("NFD", "café-user")
    nfc = unicodedata.normalize("NFC", "café-user")
    assert sv.search_identity_or_none(nfd) == nfc
    assert sv.search_identity_or_none("alice smith") == "alice smith"
    assert sv.search_identity_or_none("alice　smith") == "alice smith"
    assert sv.search_identity_or_none("alice  smith") == "alice smith"
    assert sv.known_principals_clean([nfd, nfc]) == [nfc]
    assert sv.search_query_or_none(nfd) == nfc
    # legitimate ZWNJ/ZWJ names and emoji query survive
    assert sv.search_identity_or_none("می‌خواهم")
    assert sv.search_query_or_none("👨‍👩‍👧 family")


def test_noncharacter_and_no_substance():
    for bad in ("alice\ufdd0", "alice\ufffe", "alice\uffff",
                "alice\U0001fffe", "́̂", "‍", "‌"):
        assert sv.search_identity_or_none(bad) is None, repr(bad)
    assert sv.search_query_or_none("hello\ufdd0") is None
    assert sv.search_text_or_empty("role\uffff") == ""
    assert sv.search_text_or_empty("́̂") == ""


def test_split_secret_never_rides():
    for bad in ("sk- " + SECRET_TAIL, "sk- " + SECRET_TAIL,
                "sk-　" + SECRET_TAIL):
        assert sv.search_identity_or_none(bad) is None
        assert sv.search_text_or_empty(bad) == ""
        assert sv.search_tags_clean([bad, "ok"]) == ["ok"]
    # owner's own query text stays searchable
    assert sv.search_query_or_none("sk- " + SECRET_TAIL)


def test_epoch_future_and_negative_zero():
    assert sv.search_epoch(time.time() + 86400) == 0.0
    assert sv.search_epoch(4102444800) == 0.0
    assert repr(sv.search_epoch(-0.0)) == "0.0"
    assert sv.search_epoch(1700000000) == 1700000000.0
    row = sv.search_hit_row(
        {"session_id": "s1", "created_at": 4102444800}, "alice")
    assert row["created_at"] == 0.0


def test_hit_row_evil_keys_and_limit_bounds():
    class Evil(str):
        def __hash__(self):
            return str.__hash__(self)

        def __eq__(self, other):
            raise RuntimeError("hook")

    assert sv.search_hit_row({Evil("session_id"): "evil"},
                             "alice") is None
    row = sv.search_hit_row(
        {"session_id": "s1", "turn": 2,
         "created_at": 1700000000}, "alice")
    assert row["session_id"] == "s1" and row["turn"] == 2
    assert sv.search_limit("x", default="y", high=200) == 20
    assert sv.search_limit("x", default=10**18, high=200) == 200
    assert sv.search_limit(10**9, default=10, high=10**18) == 10000
    assert sv.search_limit(5, default=10, high="x") == 5
    assert sv.search_limit(50, default=10, high=200) == 50
