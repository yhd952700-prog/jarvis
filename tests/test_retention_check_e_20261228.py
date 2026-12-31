"""Retention-check-e guards: shadow/second identities, split-secret
text, encoded/Windows archive segments, secret hash/extra, evil hooks.
"""
from src.common import retention_value as r
from src.kernels.retention.legal_hold import LegalHoldRegistry

SECRET = "sk-" + "a" * 24
SPLIT = "s.k-" + "a" * 24


def test_global_hold_shadow_spelling_protects_everything():
    # Fullwidth global previously stored as a record scope: the
    # global legal hold silently protected nothing else.
    assert r.hold_scope_or_none("ｇｌｏｂａｌ") == "global"
    assert r.hold_scope_or_none("ｇlobal") == "global"
    reg = LegalHoldRegistry()
    reg.place("litigation", "legal", scope="ｇｌｏｂａｌ")
    assert reg.is_held("rec-1")


def test_record_identity_second_spellings_refused():
    for bad in ("agent:alice", "human/alice", "alice:ads",
                "alice::$DATA", "%61lice", "CON", "con.txt",
                ".alice", "-alice", "alice.", "a..b", "*",
                "́alice", SPLIT, SECRET):
        assert r.record_id_or_none(bad) is None, bad
    # Fullwidth folds to the one identity, never a second record.
    assert r.record_id_or_none("ａｌｉｃｅ") == "alice"
    assert r.hold_ids_or_none(["alice", "ａｌｉｃｅ"]) == ["alice"]
    for good in ("alice", "rec-1", "café", "中文",
                 "alice@example.com", "llama3:8b"):
        assert r.record_id_or_none(good) == good, good


def test_text_split_secret_and_shadow_refused_not_stripped():
    for bad in (SPLIT, SECRET, "note", "́note",
                "alice", "alice͏", "alice‮"):
        assert r.text_or_none(bad) is None, repr(bad)
        assert r.warnings_or_none([bad]) is None, repr(bad)
    assert r.text_or_none("café note") == "café note"
    anchor = {"pruned_through_seq": 1, "tail_seq": 2, "kind": SPLIT}
    assert r.anchor_record_or_none(anchor) is None


def test_archive_segment_encoded_windows_ads_refused():
    for bad in ("%2e%2e", "alice%2fbob", "CON", "con.txt",
                "alice:ads", SPLIT, "2026-12-28.", "a:b"):
        assert r.archive_segment_or_none(bad) is None, bad
    assert r.archive_segment_or_none("2026-12-28") == "2026-12-28"
    assert r.archive_segment_or_none("café.jsonl") == "café.jsonl"


def test_hash_and_extra_secret_faces_refused():
    assert r.hash_text_or_none(SECRET) is None
    assert r.hash_text_or_none(SPLIT) is None
    assert r.hash_text_or_none("ａｂｃ123") == "abc123"
    anchor = {"pruned_through_seq": 1, "tail_seq": 2,
              "tail_hash": SECRET}
    assert r.anchor_record_or_none(anchor) is None
    assert r.extra_copy_or_none({"csrf": "x"}) is None
    assert r.extra_copy_or_none({"a": {"jwt": "x"}}) is None
    assert r.extra_copy_or_none({"note": SPLIT}) is None
    assert r.extra_copy_or_none(
        {"Ａuthor": "x", "author": "y"}) is None
    assert r.extra_copy_or_none({"author": "café"}) == {"author": "café"}


def test_evil_hooks_never_run():
    class EvilStr(str):
        def strip(self, *a):
            raise RuntimeError(SECRET)

    class EvilList(list):
        def __iter__(self):
            raise RuntimeError(SECRET)

    class EvilDict(dict):
        def get(self, k, d=None):
            raise RuntimeError(SECRET)

    assert r.record_id_or_none(EvilStr("alice")) is None
    assert r.archive_segment_or_none(EvilStr("2026-01-01")) is None
    assert r.hash_text_or_none(EvilStr("abc")) is None
    assert r.index_list_or_none(EvilList([0]), 3) is None
    assert r.hold_ids_or_none(EvilList(["alice"])) is None
    assert r.warnings_or_none(EvilList(["x"])) is None
    assert r.anchor_record_or_none(
        EvilDict(pruned_through_seq=1, tail_seq=2)) is None
    assert r.extra_copy_or_none(EvilDict(a=1)) is None
    verdict = {"expired_file_indexes": EvilList([99]),
               "expired_run_indexes": []}
    assert r.judged_briefs_verdict(
        verdict, ["2027-01-01"], [], "2026-01-01") is None
