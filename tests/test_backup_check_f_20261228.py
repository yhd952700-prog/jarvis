"""backup-check-f: shadow/reserved identity, secret metadata,
evil subclass, future timestamp, unbounded shapes fail-closed."""
import time

from src.common.backup_value import (
    clean_backup_metadata, judged_backup_id, judged_backup_manifest,
    judged_checksum, judged_exclude_names, judged_text_or_empty,
    judged_timestamp,
)

SECRET = "sk-" + "A" * 40
SPLIT = "s.k-" + "A" * 40


class EvilStr(str):
    def strip(self):
        raise RuntimeError("boom")


def test_backup_id_second_identity_refused():
    for bad in ("agent:alice", "agent.alice", "null", "global_legacy",
                "CON", "con.txt", "alice.", "alice:ads",
                "alice::$DATA", "alice%3aads", "alice\u200b",
                "alice\ue000", "\u0301alice", SECRET, SPLIT):
        assert judged_backup_id(bad) is None, bad
    assert judged_backup_id("ＡＬＩＣＥ") == "ALICE"
    assert judged_backup_id("backup-2026") == "backup-2026"
    assert judged_backup_id("café") == "café"
    assert judged_backup_id("中文备份") == "中文备份"
    assert judged_backup_id(EvilStr("b1")) is None


def test_timestamp_future_giant_negative_zero():
    assert judged_timestamp(time.time() + 10 * 365 * 86400) is None
    assert judged_timestamp(10**400) is None
    out = judged_timestamp(-0.0)
    assert out == 0.0 and str(out) == "0.0"
    assert judged_timestamp(1700000000) == 1700000000.0


def test_checksum_and_text_secret_evil():
    assert judged_checksum(SECRET) is None
    assert judged_checksum(SPLIT) is None
    assert judged_checksum(EvilStr("abc")) is None
    assert judged_checksum("a" * 64) == "a" * 64
    assert judged_text_or_empty(SECRET) == ""
    assert judged_text_or_empty(SPLIT) == ""
    assert judged_text_or_empty("正常说明") == "正常说明"


def test_metadata_sensitive_synonyms_secret_shadow_bounded():
    out = clean_backup_metadata({
        "apiKey": SECRET, "accessToken": SECRET, "pwd": SECRET,
        "note": SECRET, "split": SPLIT, "ＡＰＩ＿ＫＥＹ": SECRET,
        "x": "a\ue000b", "big": "x" * 100000, "author": "alice",
        "encryption_format": "ＡＧＥ",
    })
    assert out == {"author": "alice", "encryption_format": "age"}
    dup = clean_backup_metadata(
        {"Note": "a", "note": "b", "Ｎｏｔｅ": "c"})
    assert list(dup.values()) == ["a"]
    assert len(clean_backup_metadata(
        {f"k{i}": i for i in range(50000)})) <= 256


def test_exclude_and_manifest_shadow_duplicates_bounded():
    assert judged_exclude_names(["CON"]) is None
    assert judged_exclude_names(["agent:alice"]) is None
    assert judged_exclude_names([SECRET]) is None
    out = judged_exclude_names(["alice", "ALICE", "ＡＬＩＣＥ"])
    assert out is not None and len(out) == 1
    assert judged_backup_manifest(
        {"a/b": "a" * 64, "a\\b": "b" * 64}) is None
    assert judged_backup_manifest(
        {"a": "a" * 64, "Ａ": "b" * 64}) is None
    assert judged_backup_manifest(
        {f"f{i}": "a" * 64 for i in range(50000)}) is None
    assert judged_backup_manifest({"a/b": "a" * 64}) == {
        "a/b": "a" * 64}
