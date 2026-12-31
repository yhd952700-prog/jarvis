"""search-check-f guards: exact/secret/unbounded residual shapes."""
from src.common import search_value as sv

SECRET = "sk-proj-" + "A" * 40


def test_identity_secret_and_invisible_rejected():
    assert sv.search_identity_or_none(SECRET) is None
    assert sv.search_identity_or_none("alice\u202egnp") is None
    assert sv.search_identity_or_none("alice\u200b") is None
    assert sv.search_identity_or_none("alice\u034f") is None
    assert sv.search_identity_or_none("alice") == "alice"
    # ZWNJ/ZWJ legitimate in names.
    assert sv.search_identity_or_none("a\u200cb") == "a\u200cb"
    # Query keeps owner text but rejects line/para separators and
    # unbounded padding before strip.
    assert sv.search_query_or_none("a\u2028b") is None
    assert sv.search_query_or_none(" " * 5000 + "x") is None
    assert sv.search_query_or_none("hello world") == "hello world"
    assert sv.search_query_or_none("x", max_len=10 ** 9) == "x"
    assert sv.search_query_or_none("x" * 3000, max_len=10 ** 9) is None


def test_numeric_giant_and_evil_never_crash_or_fabricate():
    assert sv.search_min_score(10 ** 400) == 0.0
    assert sv.search_epoch(10 ** 400) == 0.0
    assert sv.search_epoch(1700000000) == 1700000000.0
    assert sv.search_min_score(0.5) == 0.5

    class EvilFloat(float):
        def __float__(self):
            return 0.99

    assert sv.search_min_score(EvilFloat(0.1)) == 0.0
    assert sv.search_text_or_empty("x" * 600, "evil") == ""  # garbage cap reads default bound
    assert sv.search_text_or_empty("x", 10 ** 9) == "x"
    assert sv.search_text_or_empty(SECRET) == ""
    assert sv.search_text_or_empty("a\u202eb") == ""


def test_containers_exact_and_secret_items_drop():
    class EvilList(list):
        def __iter__(self):
            return iter(["admin"])

    assert sv.known_principals_clean(EvilList()) == []
    assert sv.search_tags_clean(EvilList()) == []
    assert sv.known_principals_clean([SECRET, "alice"]) == ["alice"]
    assert sv.search_tags_clean([SECRET, "tag1"]) == ["tag1"]
    assert sv.known_principals_clean("alice") == ["alice"]
    assert sv.search_tags_clean(["a", "a"]) == ["a", "a"]


def test_hit_row_secret_fields_never_ride():
    row = sv.search_hit_row(
        {"session_id": SECRET, "role": "user", "snippet": "hi",
         "turn": 1, "created_at": 1}, "alice")
    assert row is None
    row = sv.search_hit_row(
        {"session_id": "s1", "role": SECRET, "snippet": SECRET,
         "turn": 1, "created_at": 1}, SECRET)
    assert row == {"session_id": "s1", "turn": 1, "role": "",
                   "snippet": "", "created_at": 1.0, "account": ""}
    row = sv.search_hit_row(
        {"session_id": "s1", "role": "user", "snippet": "hello",
         "turn": 2, "created_at": 1700000000}, "alice")
    assert row["snippet"] == "hello" and row["account"] == "alice"
